"""Read the late-report comparison without a provider, solver or executable model text."""
import argparse
from dataclasses import asdict
from functools import partial
from hashlib import sha256
import json
from pathlib import Path

import audit_questions as q
from audit_review import account
from audit_provider import check_supply, load, require, transcript
from dialogue import action_body, parse
from journal_tree import History
from reactive_control import ARMS, DELAY, QUESTION, SOURCE, participants, program, task
from task_owner import reconcile


def select(get,info,issued,jumps,expected):
    """Distinguish a real prior decision from a reply that never controlled a grant."""
    orders = get("order")
    reports = [r for r in get("signal","left") if r["name"]=="full"]
    require(len(reports)<=1 and (not reports or info["delivered"] is not None
            and info["delivered"]<=reports[0]["seconds"]),"Unbacked full report")
    info["report"] = reports[0]["seconds"] if reports else None
    if reports:
        note, = [e for e in get("evidence","left") if e["category"]=="peer" and e["ref"]=="turn-4"]
        require(note["readers"]==["left","architect"] and note["seconds"]<=info["report"],
                "Missing addressed report")
    admitted = [o for o in get("order","architect")[1:] if o["decision"]["status"]=="scheduled"]
    require(len(admitted)<=1 and (not admitted or info["action"]=="revise"),"Unexplained revision")
    info["adopted"] = bool(admitted)
    info["revisionTime"] = admitted[0]["seconds"] if admitted else None
    info["candidates"] = len({r["role"] for r in issued})
    info["candidateGrants"] = len(issued)
    info["initial"] = []
    info["trigger"] = "none"
    info["whilePending"] = False
    info["answerUsed"] = False
    info["correctSet"] = False
    if not issued:
        require(not get("checked"),"Check without a candidate")
        return
    first, = [e for e in orders if any(x["request"]==issued[0]["lease"]
              for x in e["decision"].get("issued",[]))]
    dec = first["decision"]
    batch = [x["role"] for x in dec["issued"] if x["role"] in q.CANDIDATES]
    b = dec["observations"]
    tags = {(x["source"],x["kind"]) for x in b["timeline"]}
    pending = "architect" in b["roster"]["running"]
    info.update(initial=batch,correctSet=expected in batch,whilePending=pending,
                firstOrder=first["seconds"],freeSlots=b["capacity"]-b["busy"])
    require(first["seconds"]<=issued[0]["seconds"] and len(batch)==len(set(batch))
            and len(batch)<=info["freeSlots"] and set(batch)<=set(b["roster"]["ready"])
            and info["context"]<=first["seconds"],"Invalid first candidate grant")
    if info["adopted"] and info["revisionTime"]<=first["seconds"]:
        info.update(trigger="revision",answerUsed=True)
    elif pending:
        require(info["arm"]=="progress" and info["report"] is not None
                and info["report"]<=first["seconds"] and ("left","signal-full") in tags
                and (info["decision"] is None or info["decision"]>first["seconds"])
                and batch==list(q.CANDIDATES),"Missing opportunity or premature handoff")
        info["trigger"] = "report"
    else:
        require(info["decision"] is not None and info["decision"]<=first["seconds"],
                "Work started without a trigger")
        if info["choice"]:
            role = info["choice"]
            require(batch==[role] and ("architect","signal-"+q.NAMES[q.CANDIDATES.index(role)]) in tags,
                    "Changed planner preference")
            info.update(trigger="single",answerUsed=True)
        elif info["action"]=="all":
            require(("architect","signal-all") in tags and batch==list(q.CANDIDATES),"Changed parallel choice")
            info.update(trigger="all",answerUsed=True)
        else:
            require(batch==list(q.CANDIDATES) and (("architect","cut-action") in tags
                    or ("architect","invalid-action") in tags or ("left","signal-full") in tags),
                    "Unexpected fallback")
            info["trigger"] = "fallback"
    for j in jumps:
        later = next((e for e in orders if e["seconds"]>j["seconds"]
                      and e["decision"].get("issued")),None)
        if later:
            require(any(r["source"]==j["role"] and r["kind"]=="refutation"
                        for r in later["decision"]["observations"]["timeline"]),
                    "No visible conflict before recovery")


def review(get,req,reply):
    lost = [e for e in get("ignored","architect")+get("retired","architect")
            if e["request"]==req["id"]]
    if lost:
        event, = lost
        require(not get("intent","architect") and not get("signal","architect")
                and event["lease"]==req["lease"] and event["seconds"]>=req["seconds"],
                "Discarded response acted")
        return dict(action=event["kind"],choice=None,reply=None,decision=None)
    info = q.decision(get,req,reply)
    if info["action"]=="unknown" and get("signal","architect")[0]["name"]=="all":
        info["action"]="all"
    return info


def provider_choice(wire):
    """Decode only known labels from the settled stream, independently of delivery."""
    raw,_ = action_body(dict(text=wire["text"],**{"truncated?":wire["finish"]=="length"}),True)
    record = parse(raw,["signal","yield","revise","invalid"])
    if record["action"]=="signal" and record["name"] in q.NAMES:
        return q.CANDIDATES[q.NAMES.index(record["name"])]
    return None


def session(path,i,arm,result,owners,charges,*,source=SOURCE):
    a,wire = account(path,True,owners,charges,limits=q.LIMIT)
    h = History(path)
    def get(kind,role=None):
        return [r for r in h.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    orders = get("order")
    require(result==load(path/"result.json") and result["case"]==i+1 and result["arm"]==arm
            and result["delay"]==DELAY and result["grants"]==len(get("model_request"))
            and result["wall"]<=a["total"] and load(path/"replies.json")==participants(i,arm,source=source)
            and orders[1]["source"]==program(arm,source) and orders[1]["decision"]["status"]=="scheduled",
            "Changed conditions or terminal result")
    req = q.grants(path,h,get,result["wall"])
    reply = q.trace(path,req,wire)
    info = q.inputs(path,h,get,i,arm,req,wire,DELAY,goal=task,source=partial(program,source=source),
                    question=QUESTION,partial=True)
    info.update(arm=arm,providerChoice=provider_choice(wire),**review(get,req,reply))
    info.update(q.outcomes(path,h,get,i,info,result,verify_selection=select))
    if info["report"] is not None:
        record = json.loads(h.memory.recall("architect","turn-4"))
        require(record==dict(worker="left",ref="turn-4",label="full",
                             unverified_message=q.note(q.CASES[i][1])),"Late report body mismatch")
    if info["verified"]:
        require(result["revisions"]==1+int(info["adopted"]),"Unaccounted plan adoption")
    waits = [e["decision"]["preparation"]["restore-wait-ns"]/1e9 for e in orders
             if "restore-wait-ns" in e["decision"].get("preparation",{})]
    proof,dispatch = info["proof"],info["dispatch"]
    first = get("checked")[0]["seconds"] if get("checked") else None
    decision = info["decision"]
    info.update(wall=result["wall"],allocation=sum(e["elapsed"] for e in orders),orders=len(orders),
                consumes=sum(e["decision"]["status"]=="consume" for e in orders),
                projection=sum(e["elapsed"] for e in get("context")),firstCheck=first,
                toGrant=dispatch-info["note"] if dispatch else None,
                toCheck=first-dispatch if first else None,afterCheck=proof-first if proof else None,
                afterProof=a["total"]-proof if proof else None,
                restores=len(waits),restoreWait=sum(waits),retired=len(get("retired")),
                ignored=len(get("ignored")),withdrawals=len(get("withdraw")),
                reasoning=wire["usage"]["completion_tokens_details"]["reasoning_tokens"],
                answerBeforeWork=bool(decision and dispatch and decision<=dispatch))
    require(all(t is None or t>=0 for t in (info[k] for k in
            ("toGrant","toCheck","afterCheck","afterProof"))),"Out-of-order feedback")
    return dict(a,**info)


def audit(root):
    q.check_cases()
    terminal = load(root/"terminal.json")
    require(len(terminal)==len(q.CASES),"Incomplete pairs")
    owners,charges,pairs = set(),{},[]
    for i,rec in enumerate(terminal):
        require(list(rec)==list(ARMS if i%2==0 else ARMS[::-1]),"Incorrect arm order")
        arms = {arm:session(root/str(i+1)/arm,i,arm,r,owners,charges) for arm,r in rec.items()}
        pairs.append(dict(case=i+1,**arms))
    check_supply(root,charges,owners=2*len(q.CASES),limits=q.LIMIT)
    matched = [p for p in pairs if all(p[arm]["verified"] for arm in ARMS)]
    groups = {}
    for arm in ARMS:
        sample = [p[arm] for p in pairs]
        groups[arm] = dict(counts={k:sum(r[k] for r in sample) for k in
            ("verified","adopted","whilePending","answerUsed","correctSet","candidates","candidateGrants",
             "grants","checked","backjumps","calls","prompt","completion","reasoning","tokens","orders",
             "consumes","restores","ignored","retired","withdrawals","cancelled")},
            timings={k:q.describe([r[k] for r in sample if r[k] is not None]) for k in
            ("request","dispatch","firstCheck","total","allocation","projection","restoreWait","inference")},
            matched={k:q.describe([p[arm][k] for p in matched]) for k in
            ("note","toGrant","toCheck","afterCheck","afterProof","proof","total")})
    return dict(pairs=pairs,groups=groups,calls=len(charges),matched=len(matched),
                total=sum(p[a]["total"] for p in pairs for a in ARMS),
                differences={k:q.describe([p["answer"][k]-p["progress"][k] for p in matched])
                             for k in ("proof","total","dispatch","firstCheck")})


def original(root):
    """Read only the frozen fixture. Never evaluate authority from an archive."""
    import tarfile
    with tarfile.open(root.parent/"flash.tar.gz","r:gz") as archive:
        f = archive.getmember("deepswe/reactive.lain")
        require(f.isfile() and f.size<32768,"Unexpected fixture")
        source = archive.extractfile(f).read()
    require(sha256(source).hexdigest()=="ab238743ceb3e91a58290b11b11ea2b6e0eb807e9b4bac8dff046e21e28b5211",
            "Changed launch fixture")
    return source.decode()


def interruption(root):
    source = original(root)
    path = root/"1/answer"
    success = root/"1/progress"
    require(not (root/"terminal.json").exists() and not (path/"model.patch").exists()
            and list(root.glob("*/*/result.json"))==[success/"result.json"]
            and set(root.glob("*/*/events.jsonl"))=={p/"events.jsonl" for p in (path,success)},
            "Not the recorded interruption")
    log = (root.parent/"flash.log").read_text()
    require("Wake 2 is pending" in log and "status=1" in log and "result: exit-code" in log,
            "Failure receipt missing")
    owners,charges = set(),{}
    progress = session(success,0,"progress",load(success/"result.json"),owners,charges,source=source)
    owner = load(path/"owner.json")
    total = load(path/"balance.json")
    meter = q.rows(path,"meter.jsonl")
    reconcile(total["balance"],total["charges"],path/"meter.jsonl")
    require(owner["owner"] not in owners and owner["route"]=="http" and
            [e["event"] for e in meter]==["open","request","count","reserve","cancel","close","settle","trace"]
            and [e["seq"] for e in meter]==list(range(len(meter))) and meter[0]["limits"]==asdict(q.LIMIT),
            "Other owner or unexpected meter history")
    _,req,cnt,res,cancel,close,paid,trace = meter
    uid = req["id"]
    require(all(e["id"]==uid for e in (cnt,res,cancel,paid,trace)) and paid["cancelled"]
            and close["closed"] and close["active"]==1 and paid["active"]==paid["held"]==0 and
            close["held"]==res["held"]==res["prompt"]+q.LIMIT.output and
            paid["used"]==total["charges"]["used"]==res["prompt"]+paid["completion"] and
            all(a["seconds"]<=b["seconds"] for a,b in zip(meter,meter[1:]))
            and trace["seconds"]<=total["elapsed"],"Lost reservation or time")
    archive = path/"meter.streams"
    require({p.name for p in archive.iterdir()}=={uid+".stream.gz"} and
            archive.stat().st_mode & 0o077==0,"Unexpected private stream")
    wire = transcript(archive,uid,cnt,res,paid,trace,False,limits=q.LIMIT)
    charges[uid] = (owner["owner"],res["prompt"],q.LIMIT.output,paid["completion"],paid["finish"])
    check_supply(root,charges,owners=2,limits=q.LIMIT)
    h = History(path)
    records = list(h.events.values())
    def get(kind,role=None):
        return [r for r in records if r["kind"]==kind and (role is None or r["role"]==role)]
    orders = get("order")
    requests = get("model_request")
    opening,consult = get("model_request","architect")
    require([e["role"] for e in requests]==["architect","left","left","architect","left"]
            and h.owners[opening["id"]]==h.owners[consult["id"]]
            and [x for e in orders for x in e["decision"].get("issued",[])]==
            [dict(request=e["lease"],role=e["role"]) for e in requests] and
            load(path/"replies.json")==participants(0,"answer",source=source) and
            orders[1]["source"]==program("answer",source),"Changed controller or grants")
    sent, = (path/"traces").glob("*/*.request.json.gz")
    failed, = (path/"traces").glob("*/*.failure.json.gz")
    client,server = q.read(sent),q.read(failed)
    require(client["requestId"]==server["requestId"]==consult["id"] and client["call"]==server["call"]
            and q.packet(client["request"],q.LIMIT)==wire["body"] and server["error"]=="java.io.IOException"
            and not list((path/"traces").glob("*/*.response.json.gz")),"Wrong trace disposition")
    info = q.inputs(path,h,get,0,"answer",consult,wire,DELAY,goal=task,
                    source=partial(program,source=source),question=QUESTION,partial=True)
    error = orders[-1]
    d = error["decision"]
    signals = get("signal","left")
    ledger = q.rows(path,"leases.jsonl")
    pending, = ledger[-1]["busy"]
    require(ledger[-1]["action"]=="invalid" and pending[0]==consult["lease"][0]
            and records[-1]==error and d["status"]=="invalid" and d["error"].startswith("Wake 2 is pending")
            and not d.get("issued") and d["observations"]["roster"]["running"]==["architect"]
            and d["observations"]["timeline"][-1]["kind"]=="signal-full"
            and [e["name"] for e in signals]==["early","full"]
            and json.loads(h.memory.recall("architect","turn-4"))==dict(worker="left",ref="turn-4",
                label="full",unverified_message=q.note(q.CASES[0][1]))
            and info["delivered"]<=signals[1]["seconds"]<=error["seconds"]<cancel["seconds"]
            and not any(get(k) for k in ("verified","checked","promoted","backjump"))
            and not get("intent","architect") and not any(r["request"]==consult["id"]
                for r in get("model_reply","architect")),"Unexpected decision or outcome")
    info.update(arm="answer",report=signals[1]["seconds"],error=error["seconds"],action="interrupted",
                providerChoice=provider_choice(wire),
                dispatch=None,proof=None,verified=False,grants=len(requests),backjumps=0,choice=None,
                allocation=sum(e["elapsed"] for e in orders),orders=len(orders),calls=1,
                projection=sum(e["elapsed"] for e in get("context")),pendingAtStop=1,
                cancel=cancel["seconds"],settled=paid["seconds"],total=total["elapsed"],
                inference=paid["seconds"]-res["seconds"],prompt=res["prompt"],completion=paid["completion"],
                reasoning=wire["usage"]["completion_tokens_details"]["reasoning_tokens"],tokens=paid["used"])
    require(progress["verified"] and progress["trigger"]=="report" and not progress["answerUsed"]
            and progress["action"]=="ignored" and progress["winner"]=="tool" and
            progress["providerChoice"]==info["providerChoice"]=="tool","Missing observed handoff")
    events = q.rows(success,"events.jsonl")
    responses = [e for e in events if e["role"]=="tool" and e["kind"]=="model_reply"]
    submit, = [e for e in events if e["role"]=="tool" and e.get("action")=="submit"]
    between, = [e for e in events if e["kind"]=="order" and
                responses[-1]["seconds"]<e["seconds"]<submit["seconds"]]
    require(not between["decision"]["issued"] and between["decision"]["status"]=="scheduled"
            and between["decision"]["preparation"]["restore-wait-ns"]>0,
            "Expected an empty scheduling decision before submission")
    settled, = [e for e in q.rows(success,"meter.jsonl") if e["event"]=="settle"]
    progress.update(settled=settled["seconds"],ready=responses[-1]["seconds"],
                    orderBeforeSubmit=between["elapsed"],submit=submit["seconds"])
    return dict(status="interrupted",pairs=0,calls=len(charges),progress=progress,answer=info)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--interrupted",action="store_true")
    args = parser.parse_args()
    print(json.dumps((interruption if args.interrupted else audit)(args.folder.resolve()),indent=2))
