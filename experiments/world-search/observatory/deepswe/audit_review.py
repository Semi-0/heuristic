"""Read completed paired sessions or audit a stopped first review explicitly. No inference, grading or solver runs."""
import argparse
from contextlib import closing
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from statistics import mean, median

from audit_meter import rows
from audit_provider import check_supply, load, transcript
from dialogue import parse
from journal_tree import History
from meter import MODEL, require
from review_live import DELAYS, LIMIT, TASK, script
from task_owner import reconcile

PATCH = b"""diff --git a/result.txt b/result.txt
new file mode 100644
index 0000000..d81cc07
--- /dev/null
+++ b/result.txt
@@ -0,0 +1 @@
+42
"""


def account(path,enabled,owners,charges,*,limits=LIMIT,allow_withdrawal=False):
    owner = load(path/"owner.json")
    totals = load(path/"balance.json")
    balance = totals["balance"]
    reconcile(balance,totals["charges"],path/"meter.jsonl")
    require(owner["owner"] not in owners and owner["route"]=="http","Duplicate account")
    owners.add(owner["owner"])
    meter = rows(path,"meter.jsonl")
    stop=[]
    if enabled and allow_withdrawal and any(e["event"]=="withdraw" for e in meter):
        stop=["withdraw","abort-request","abort-reply"]
    kinds = ["request","count","reserve",*stop,"settle","trace"] if enabled else []
    require([e["event"] for e in meter]==["open",*kinds,"close"] and
            meter[0]["limits"]==asdict(limits) and balance["calls"]==int(enabled) and
            all(meter[-1][k]==v for k,v in balance.items()),"Meter state mismatch")
    prior = 0
    for i,e in enumerate(meter):
        require(e["seq"]==i and prior<=e["seconds"]<=totals["elapsed"] and
                e["used"]+e["free"]+e["held"]==limits.tokens and
                e["active"]==int(e["event"] in ["reserve",*stop]) and not e["unresolved"],
                "Unexpected charge or ordering")
        prior = e["seconds"]
    summary = dict(tokens=balance["used"],calls=balance["calls"],total=totals["elapsed"])
    archive = path/"meter.streams"
    if not enabled:
        require(not balance["used"] and not any(archive.glob("*")),"Model used by fixed plan")
        return summary,None
    _,req,cnt,res,*control,paid,trace,_ = meter
    if control:
        mark,post,ack=control
        require(all(e["held"]==res["held"] and not e["used"] for e in control)
                and "status" in ack,"Premature settlement")
        summary.update(abortStatus=ack["status"],afterAck=paid["seconds"]-ack["seconds"],
                       withdrawal=paid["seconds"]-mark["seconds"])
    uid = req["id"]
    require(uid not in charges and all(e["id"]==uid for e in meter[1:-1]) and
            res["held"]==res["prompt"]+limits.output<=limits.context and
            balance["used"]==res["prompt"]+paid["completion"] and
            archive.stat().st_mode & 0o077==0 and
            {p.name for p in archive.iterdir()}=={uid+".stream.gz"},"Changed reservation")
    wire = transcript(archive,uid,cnt,res,paid,trace,False,limits=limits,withdrawn=bool(control))
    require(not wire["tool"] and not wire["body"].get("tools"),"Unexpected tools")
    charges[uid] = (owner["owner"],res["prompt"],limits.output,paid["completion"],paid["finish"])
    return dict(summary,prompt=res["prompt"],completion=paid["completion"],
                inference=paid["seconds"]-res["seconds"],cancelled=paid["cancelled"]),wire


def session(path,delay,enabled,result,wire):
    h = History(path)
    journal = list(h.events.values())
    def events(kind,role=None):
        return [r for r in journal if r["kind"]==kind and (role is None or r["role"]==role)]
    require(result==load(path/"result.json") and result["delay"]==delay and result["review"]==enabled,
            "Terminal mismatch")
    require(all(a["seconds"]<=b["seconds"] for a,b in zip(journal,journal[1:]))
            and journal[-1]["seconds"]<=result["wall"],"Journal clock mismatch")
    planned = script(delay,enabled,False)
    require(load(path/"replies.json")==planned,"Changed fixed participants")
    orders = events("order")
    source = planned["architect"][0]["text"]
    require(orders[1]["role"]=="architect" and orders[1]["source"]==source and
            orders[1]["decision"]["status"]=="scheduled","Opening plan mismatch")
    requests = events("model_request")
    grants = [x for e in orders for x in e["decision"].get("issued",[])]
    require(grants==[dict(role=r["role"],request=r["lease"]) for r in requests],
            "Unaccounted model grant")
    ledger = rows(path,"leases.jsonl")
    issued = [k for e in ledger for k in e["issued"]]
    settled = [e["receipt"] for e in ledger if e["action"] in ("accepted","retired")]
    require([e["seq"] for e in ledger]==list(range(len(ledger))) and
            len(issued)==len(grants) and sorted(issued)==sorted(settled) and
            [k[0] for k in issued]==[r["lease"][0] for r in requests] and
            ledger[-1]["remaining"]==LIMIT.calls-len(issued) and not ledger[-1]["busy"]
            and ledger[-1]["idle"]==LIMIT.slots and not ledger[-1]["draining"],"Unsettled grants")
    for req in requests:
        require(req["role"]==h.nodes[h.owners[req["id"]]].role,"Request missing from history")
    note, = [e for e in events("evidence") if e["category"]=="peer"]
    launch, = events("launched","left")
    require(note["readers"]==["left","architect"] and note["seconds"]<=launch["seconds"],
            "Addressed note not present at tool start")
    reviews = [r for r in requests if r.get("purpose")=="consult"]
    require(len(reviews)==int(enabled) and len(events("model_request","architect"))==1+int(enabled)
            and not events("launched","architect"),"Unexpected planner activity")
    info = dict(verified=result["verified"],wall=result["wall"],started=launch["seconds"],
                note=note["seconds"],grants=len(requests),orders=sum(r["elapsed"] for r in orders),
                action="fixed",adopted=False)
    if enabled:
        request, = reviews
        uid = request["id"]
        messages = load(path/(uid+".json"))
        ctx, = [e for e in events("context","architect") if e["request"]==uid]
        header = json.loads(messages[2]["content"])
        reported = json.loads(planned["left"][0]["text"])["signal"]["message"]
        grant, = [e["decision"] for e in orders if any(
            x["request"]==request["lease"] for x in e["decision"].get("issued",[]))]
        require(launch["seconds"]<=request["seconds"]<=ctx["seconds"] and
                all(e["seconds"]>request["seconds"] for e in events("arrived","left")) and
                grant["alarm"] and 0<grant["wake-ms"]<=60000 and
                h.owners[uid]==h.owners[requests[0]["id"]] and ctx["projection"]["ids"]==[note["ref"]]
                and header["purpose"]=="consult" and header["worker"]=="architect" and
                header["policy"]==source and header["revisions"]==1 and
                messages==wire["body"]["messages"] and messages[1]["content"]==TASK and
                len(messages)==4 and json.loads(messages[-1]["content"])==dict(
                    worker="left",label="violet",unverified_message=reported,ref=note["ref"]),
                "Review lost the running policy or partial evidence")
        answers = [r for r in events("model_reply","architect") if r["request"]==uid]
        intents = events("intent","architect")
        info.update(request=request["seconds"],projection=ctx["seconds"],action="retired")
        if answers:
            answer, = answers
            require(answer["usage"]==wire["usage"],"Review usage mismatch")
            info["reply"] = answer["seconds"]
            if intents:
                intent, = intents
                a = parse(dict(text=wire["text"],**{"truncated?":wire["finish"]=="length"}),
                          ("yield","revise","invalid"))
                require(intent["action"]==a["action"],"Review action mismatch")
                info.update(action=intent["action"],decision=intent["seconds"])
                if a["action"]=="revise":
                    revision, = [e for e in orders[2:] if e["role"]=="architect"]
                    require(revision["source"]==a["source"],"Changed model source")
                    info.update(adopted=revision["decision"]["status"]=="scheduled",
                                admission=revision["seconds"],
                                issued=[x["role"] for x in revision["decision"].get("issued",[])])
        else:
            require(any(e["request"]==uid for e in events("retired","architect")) and not intents,
                    "No receipt for missing review")
    if result["verified"]:
        proof, = events("verified")
        winner, = events("promoted")
        require(proof["proof"]["premise-count"]==3 and proof["proof"]["status"]=="verified"
                and winner["seconds"]<=proof["seconds"] and result["grants"]==len(requests)
                and result["revisions"]==1+int(info["adopted"]) and
                (path/"model.patch").read_bytes()==PATCH and
                winner["digest"]==result["patch"]==sha256(PATCH).hexdigest(),"Wrong solution")
        info.update(winner=winner["role"],proof=proof["seconds"],cleanup=result["wall"]-proof["seconds"])
    else:
        require(not events("verified") and events("unverified"),"No failure receipt")
    return info


def interruption(root):
    """Validate the partial journal and independent provider receipt separately."""
    path = root/"1/review"
    require(not (root/"terminal.json").exists() and not (path/"result.json").exists()
            and not (path/"model.patch").exists()
            and list(root.glob("*/*/events.jsonl"))==[path/"events.jsonl"],"Unexpected completion")
    record = (root.parent/"flash.log").read_text()
    require("Missing model retirement" in record and "status=1" in record,"Missing failure receipt")
    meter = rows(path,"meter.jsonl")
    require([e["event"] for e in meter]==["open","request","count","reserve","cancel","close","settle","trace"]
            and [e["seq"] for e in meter]==list(range(len(meter)))
            and meter[0]["limits"]==asdict(LIMIT),"Unexpected meter history")
    _,req,cnt,res,cancel,close,paid,trace = meter
    uid = req["id"]
    totals = load(path/"balance.json")
    owner = load(path/"owner.json")
    reconcile(totals["balance"],totals["charges"],path/"meter.jsonl")
    require(all(e["id"]==uid for e in (cnt,res,cancel,paid,trace)) and paid["cancelled"]
            and close["closed"] and close["active"]==1 and paid["active"]==0 and
            close["held"]==res["held"]==res["prompt"]+LIMIT.output and
            paid["used"]==totals["charges"]["used"]==res["prompt"]+paid["completion"] and
            all(a["seconds"]<=b["seconds"] for a,b in zip(meter,meter[1:]))
            and trace["seconds"]<=totals["elapsed"],"Lost reservation or time")
    archive = path/"meter.streams"
    require({p.name for p in archive.iterdir()}=={uid+".stream.gz"} and
            archive.stat().st_mode & 0o077==0,"Unexpected private stream")
    wire = transcript(archive,uid,cnt,res,paid,trace,False,limits=LIMIT)
    check_supply(root,{uid:(owner["owner"],res["prompt"],LIMIT.output,paid["completion"],paid["finish"])},
                 owners=1,limits=LIMIT)
    h = History(path)
    journal = list(h.events.values())
    def events(kind):
        return [r for r in journal if r["kind"]==kind]
    opening,worker,review,finish = events("model_request")
    orders = events("order")
    planned = script(DELAYS[0],True,False)
    require(planned==load(path/"replies.json") and
            [x for e in orders for x in e["decision"].get("issued",[])]==
            [dict(request=e["lease"],role=e["role"]) for e in events("model_request")] and
            [r["role"] for r in events("model_request")]==["architect","left","architect","left"]
            and h.owners[review["id"]]==h.owners[opening["id"]]
            and review["purpose"]=="consult" and orders[2]["decision"]["alarm"]
            and orders[2]["decision"]["wake-ms"]==60000 and orders[3]["decision"]["alarm"]
            and 0<orders[3]["decision"]["wake-ms"]<60000,"Review unaccounted for")
    note, = [e for e in events("evidence") if e["category"]=="peer"]
    ctx, = [e for e in events("context") if e["request"]==review["id"]]
    messages = wire["body"]["messages"]
    header = json.loads(messages[2]["content"])
    require(messages==load(path/(review["id"]+".json")) and messages[1]["content"]==TASK and
            header["policy"]==orders[1]["source"]==planned["architect"][0]["text"] and
            header["worker"]=="architect" and header["purpose"]=="consult" and
            ctx["projection"]["ids"]==[note["ref"]] and note["readers"]==["left","architect"]
            and len(messages)==4 and json.loads(messages[3]["content"])==dict(
                worker="left",label="violet",ref=note["ref"],unverified_message=json.loads(
                    planned["left"][0]["text"])["signal"]["message"]),"Changed review evidence")
    launch, = events("launched")
    arrived, = events("arrived")
    promoted, = events("promoted")
    proof, = events("verified")
    ledger = rows(path,"leases.jsonl")
    active = ledger[-1]["draining"]
    require(proof==journal[-1] and proof["proof"]==dict(status="verified",cancel=[review["lease"]],
            **{"premise-count":3}) and promoted["role"]=="left" and
            promoted["digest"]==sha256(PATCH).hexdigest() and
            ledger[-1]["action"]=="verified" and len(active)==1 and
            active==ledger[-1]["busy"]==ledger[-1]["cancel"] and active[0][0]==review["lease"][0]
            and not events("retired") and
            not any(e["request"]==review["id"] for e in events("model_reply")) and
            not any(e["role"]=="architect" for e in events("intent")),"Unexpected disposition")
    require(note["seconds"]<=launch["seconds"]<=review["seconds"]<=ctx["seconds"]<=arrived["seconds"]
            <=finish["seconds"]<=promoted["seconds"]<=proof["seconds"]<cancel["seconds"]<paid["seconds"]
            and arrived["seconds"]-launch["seconds"]>=DELAYS[0],"Bad timing")
    proposal = parse(dict(text=wire["text"],**{"truncated?":wire["finish"]=="length"}),
                     ["revise","yield","invalid"])
    return dict(status="interrupted",pairs=0,reviewApplied=False,lateAction=proposal["action"],
                started=launch["seconds"],note=note["seconds"],request=review["seconds"],
                context=ctx["seconds"],workerResult=arrived["seconds"],promoted=promoted["seconds"],
                internalProof=proof["seconds"],cancel=cancel["seconds"],settlement=paid["seconds"],
                total=totals["elapsed"],orders=sum(e["elapsed"] for e in orders),usage=wire["usage"],
                draining=len(active),provider=totals["charges"])


def audit(root):
    terminal = load(root/"terminal.json")
    require(len(terminal)==2*len(DELAYS),"Incomplete diagnostic")
    owners,charges,pairs = set(),{},[]
    for i,delay in enumerate(DELAYS):
        pair = dict(case=i+1,delay=delay)
        for n,enabled in enumerate((i%2==0,i%2!=0)):
            arm = "review" if enabled else "fixed"
            path = root/str(i+1)/arm
            cost,wire = account(path,enabled,owners,charges)
            info = session(path,delay,enabled,terminal[2*i+n],wire)
            require(info["wall"]<=cost["total"],"Truncated arm time")
            pair[arm] = dict(info,**cost)
        if all(pair[a]["verified"] for a in ("fixed","review")):
            pair["saved"] = pair["fixed"]["proof"]-pair["review"]["proof"]
        pairs.append(pair)
    with closing(sqlite3.connect((root/"supply/supply.db").resolve().as_uri()+"?mode=ro",uri=True)) as db:
        require(list(db.execute("select slots from provider"))==[(LIMIT.slots,)] and
                set(db.execute("select id, detached from owners"))=={(k,1) for k in owners} and
                set(db.execute("select id,owner,prompt,cap,completion,finish from calls"))
                =={(uid,*c) for uid,c in charges.items()},"Provider ledger mismatch")
    before, after = load(root/"before.json"),load(root/"after.json")
    require(before==dict(model=MODEL,context=LIMIT.context,busy=0,finished=before["finished"])
            and after==dict(before,finished=before["finished"]+len(charges)),"Other inference traffic")
    matched = [p for p in pairs if "saved" in p]
    summary = dict(matched=len(matched),calls=len(charges))
    for arm in ("review","fixed"):
        records = [p[arm] for p in pairs]
        values = [p[arm]["proof"] for p in matched]
        summary[arm] = dict(passed=sum(e["verified"] for e in records),
                            mean=mean(values) if values else None,median=median(values) if values else None,
                            total=mean(e["total"] for e in records),tokens=sum(e["tokens"] for e in records))
    return dict(summary=summary,pairs=pairs)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--interrupted",action="store_true")
    args = parser.parse_args()
    print(json.dumps((interruption if args.interrupted else audit)(args.folder),indent=2))
