"""Audit only synthetic dialogue controls. Project approved labels and policy text."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

from audit_race import audit, budget, seconds
from audit_meter import rows, require, trace_packets, reconcile_meter
from dialogue_sample import policy, DISCOVER, PRIVATE, COMMIT, HERE
from dialogue import FORMAT
from fixture import PROMPT

ROLES = ["left","right","tool","late"]


def check_receipts(events):
    active, issued = {}, set()
    receipts, steps = [], []
    for e in events:
        role = e["role"]
        if e["kind"]=="opening":
            active = dict(e["pending"])
        elif e["kind"]=="effect":
            t = e["ticket"]
            require(active.get(role)==t and t not in issued, "Stale effect")
            issued.add(t)
        elif e["kind"]=="receipt":
            require(active.pop(role)==e["ticket"] and e["ticket"] in issued,"Unknown receipt")
            pending = dict(e["pending"])
            require(all(pending.get(r)==t for r,t in active.items()), "Lost parked sibling")
            active = pending
            receipts.append(e)
            steps.extend(e["steps"])
    require(not active and len(issued)==len(receipts) and steps[-1]["op"]=="verify" and
            [r["step"] for r in steps]==list(range(steps[0]["step"],steps[-1]["step"]+1)),
            "Incomplete continuation trace")
    return receipts


def check_flow(events, peer, scout, patch, *, pages=None):
    receipts = check_receipts(events)
    status = lambda op: [r["value"] for r in receipts if r["op"]==op]
    arrivals = ["architect","left","right"]
    if pages is None:
        arrivals += [scout,peer,peer]
        exits = [0,7,0] if peer=="left" else [7,0,0]
        orders = [1,2,-2,0,1,1,1] if peer=="left" else [1,2,-2,1,-2,0,1,1]
    else:
        arrivals += [peer]*(2+pages)
        exits = [7,0]+[0]*pages+[0]
        orders = [1,2,-2,0]+[1]*(2+pages)
    require(status("arrival")==arrivals and
            status("snapshot")==[patch] and status("check")==[True] and
            status("publish")==[True] and status("retain")==[True] and
            status("shell")==exits and status("order")==orders,
            "Unexpected grants, result or proof")
    for i,e in enumerate(receipts):
        if e["op"]=="order" and e["value"]==-2:
            arrival, restored = receipts[i+1:i+3]
            require(arrival["op"]=="arrival" and restored["op"]=="order" and
                    dict(e["pending"])=={"inference":arrival["ticket"]} and
                    dict(arrival["pending"])=={"order":restored["ticket"]}, "Deferred order lost")


def check_actions(root, events, wire, peer, scout):
    packets, contexts, requests = trace_packets(root,wire,events)
    first,second = policy(scout,peer)
    turns = [packets[r["id"]] for r in requests]
    def get(kind):
        return [r for r in events if r["kind"]==kind]
    orders = get("order")
    offers = [o for o in orders if o["source"] is not None]
    require([o["source"] for o in offers]==[(HERE/"dialogue_initial.lain").read_text(),first,second]
            and [o["role"] for o in offers]==["goal","architect",scout]
            and [r["role"] for r in requests]==["architect","left","right",scout,peer,peer]
            and [q["request"] for o in orders for q in o["decision"].get("issued",[])]==
                [r["lease"] for r in requests] and
            all(o["decision"].get("reused") for o in orders if o["source"] is None
                and o["decision"]["status"]=="scheduled"),"Wrong strategy or grant")
    require(turns[0][1]==first and turns[0][0][1]["content"].strip()==PROMPT and
            "replaces the active policy" in turns[0][0][0]["content"], "Missing author evidence")
    shared = dict(worker=scout,command=DISCOVER,exit=7,stdout=" 00 2a ff\n",stderr="shared-diagnostic\n")
    private = dict(worker=peer,command=PRIVATE,exit=0,stdout="private-marker\n",stderr="")
    commit = dict(worker=peer,command=COMMIT,exit=0,stdout=" 00 2a ff\n",stderr="")
    evidence = [private,shared,commit] if peer=="left" else [shared,private,commit]
    commands = {scout:dict(action="share",command=DISCOVER),peer:dict(action="inspect",command=PRIVATE)}
    actions = [commands["left"],commands["right"],dict(action="revise",source=second),
               dict(action="inspect",command=COMMIT),dict(action="submit")]
    refs = ["turn-1","turn-2","turn-3"]
    expected = [[],[],[refs[evidence.index(shared)]],refs[:2],refs]
    require([r["receipt"]["id"] for r in get("archive")]==refs and
            [r["action"] for r in get("intent")]==[a["action"] for a in actions],
            "Unarchived observation or action drift")
    for i,(r,(ms,text),action,ids) in enumerate(zip(requests[1:],turns[1:],actions,expected,strict=True)):
        header = json.loads(ms[2]["content"])
        require(ms[0]["content"]==FORMAT and ms[1]["content"].strip()==PROMPT
                and header["worker"]==r["role"] and header["revisions"]==(1 if i<3 else 2)
                and header["policy"]==(first if i<3 else second) and header["purpose"]==r["purpose"]
                and header["remaining"]==[3,3,2,1,0][i] and json.loads(text)==action
                and contexts[r["id"]]["ids"]==ids and
                [json.loads(m["content"]) for m in ms[3:]]==[evidence[refs.index(ref)] for ref in ids],
                "Incorrect reader, command, evidence or revision")
    for ref,expected,out,seen in zip(refs,evidence,get("output"),get("evidence"),strict=True):
        require(out["exit"]==expected["exit"] and out["role"]==seen["role"]==expected["worker"]
                and seen["ref"]==ref and seen["readers"]==(ROLES if expected==shared else [peer])
                and all(out[k]==len(expected[k].encode()) and
                        out[k+"_hash"]==sha256(expected[k].encode()).hexdigest() for k in ("stdout","stderr")),
                "Observation escaped its scope or changed")
    if peer=="left":
        require(get("evidence")[0]["seconds"]<requests[3]["seconds"],"Private evidence never tested")
    return turns


def inspect(root,peer):
    scout = "left" if peer=="right" else "right"
    trial = root/(root.name+"-race")
    info = audit(trial)
    stored = json.loads((root/"race.json").read_bytes())
    result = json.loads((trial/"result.json").read_bytes())
    require(info==dict(stored,wall=None) and info["passed"] and info["selection"]==peer
            and info["calls"]==6 and info["remaining"]==0 and info["revisions"]==2
            and stored["wall"]>=seconds(result)>0,"Unconfirmed trial")
    private = root/"combined"
    row,balance,wire = reconcile_meter(private,"ddb",6,stored["wall"])
    events = rows(private,"events.jsonl")
    def get(kind):
        return [e for e in events if e["kind"]==kind]
    check_flow(events,peer,scout,info["digest"])
    check_actions(private,events,wire,peer,scout)
    leases = rows(private,"leases.jsonl")
    queued = [r for r in leases if r.get("consume")]
    plans = [e for e in leases if e["action"]=="scheduled"]
    orders = get("order")
    requests = get("model_request")
    outputs = get("output")
    require([e["seq"] for e in leases]==list(range(len(leases))) and
            len(queued)==sum(o["decision"]["status"]=="consume" for o in orders)==(2 if peer=="right" else 1)
            and all(r["queued-count"]==1 for r in queued) and
            all(all(o["observations"][k]==v for k,v in p["signals"].items())
                for p,o in zip(plans,(o for o in orders if o["decision"]["status"]=="scheduled"),strict=True))
            and leases[-1]["action"]=="verified" and leases[-1]["sealed"] and not leases[-1]["busy"]
            and leases[-1]["remaining"]==0 and leases[-1]["premise-count"]==3
            and events[-1]["balance"]==dict(balance,closed=False), "Missing ledger or provider evidence")
    proved, = get("verified")
    checked, = get("checked")
    published, = get("promoted")
    snapshot, = get("snapshot")
    require(checked["passed"] and published["role"]==checked["role"]==snapshot["role"]==peer
            and published["digest"]==checked["digest"]==snapshot["digest"]==info["digest"]
            and published["submitted"]==info["receipt"]["head"] and
            proved["proof"]=={"status":"verified","premise-count":3,"cancel":[]},
            "Mismatched candidate, verifier or promotion")
    grants = [budget(e) for e in events if "grants" in e]
    require(grants[0]==grants[-1]=={"collector":8} and grants[5]==dict(collector=4,**dict.fromkeys(ROLES,1))
            and grants[-3]=={"collector":4,peer:4} and all(a["seconds"]<=b["seconds"]
                    for a,b in zip(events,events[1:])), "Grant or clock drift")
    when = lambda phase,point:datetime.fromisoformat(result[phase][point+"_at"])
    shared, = [e for e in outputs if e["role"]==scout]
    row.update(agent=seconds(result["agent_execution"]),verifier=seconds(result["verifier"]),
               handoff=(when("verifier","started")-when("agent_execution","finished")).total_seconds(),
               selection=peer,queued=len(queued),receipts=len(get("receipt")),
               first=requests[0]["seconds"],shared=shared["seconds"],scout=requests[3]["seconds"],
               delegation=requests[4]["seconds"],commit=outputs[2]["seconds"],submit=requests[5]["seconds"],
               checked=checked["seconds"],proof=proved["seconds"],
               orders=sum(e["elapsed"] for e in orders),resumes=sum(e["elapsed"] for e in get("receipt")),
               contexts=sum(e["elapsed"] for e in get("context")))
    return result["task_checksum"],info["digest"],row


def summarize(right,left):
    task,patch,original = inspect(right,"right")
    other,digest,reverse = inspect(left,"left")
    require(task==other and patch==digest,"Fixture or patch mismatch")
    return dict(task=task,patch=patch,cases=dict(right=original,left=reverse))


def project(root, clock, output, *, streams=False, programs=None):
    """Redacted, deterministic trace for the workspace lens."""
    return project_events(rows(root/"combined","events.jsonl"),clock,output,
                          streams=streams,programs=programs)


def project_events(events, clock, output, *, streams=False, programs=None):
    peer = clock["selection"]
    scout = "left" if peer=="right" else "right"
    first,second = policy(scout,peer)
    sources = {"architect":first,scout:second}
    if streams:
        sources = {"architect":policy(peer,peer)[0]}
    if programs:
        sources = {"architect":programs["allocation"]}
    ids = {f"turn-{i}":f"E{i}" for i in range(1,1+sum(e["kind"]=="evidence" for e in events))}
    data = []
    for event in events:
        role,kind = event["role"],event["kind"]
        review = programs and kind=="model_reply" and event.get("author")
        if not review and not (streams and kind in ("output","page")) and kind not in {
                        "resize","runtime","opened","order","context","intent","evidence",
                        "launched","arrived","checked","release-requested","released",
                        "promoted","verified","settled"}:
            continue
        require(role in ROLES+["goal","architect","collector"], "Unexpected role")
        row = dict(seq=len(data),ms=round(event["seconds"]*1000),type="workspace",role=role,action=kind)
        if not data:
            row.update(title="Private first" if peer=="left" else "Shared first",
                       mode="Scripted",roles=ROLES,dialogue=True)
            if streams:
                row["title"] = "Long output" if clock["pages"] else "Short output"
        if "grants" in event:
            row["units"] = budget(event)
            require(set(row["units"])<=set(ROLES+["collector"]), "Unexpected workspace")
        if kind=="order":
            decision = event["decision"]
            require(decision["status"] in ("scheduled","consume"), "Unexpected order")
            row.update(granted=len(decision.get("issued",[])),cost=round(event["elapsed"]*1000),
                       held=int(event["observations"]["tokens-held"]),queued=decision["status"]=="consume")
            if role in sources:
                row["source"] = sources[role]
        if kind=="context":
            row.update(ids=[ids[key] for key in event["projection"]["ids"]],
                       tokens=int(event["projection"]["tokens"]))
            if programs and "observed" in event["projection"]:
                p = event["projection"]
                row.update(observed=[ids[k] for k in p["observed"]],author=p["author"],
                           version=p["version"],review=p["review"])
        if review:
            row.update(action="ranking",ranking=programs["ranking"])
        if kind=="intent":
            require(event["action"] in ("share","inspect","revise","submit"), "Unknown action")
            row["intent"] = event["action"]
        if kind=="evidence":
            require(event["readers"] in ([role],ROLES), "Unexpected readers")
            row.update(ref=ids[event["ref"]],readers=event["readers"])
        if kind=="output":
            row.update(ref=ids[event["ref"]],size=int(event["stdout"]+event["stderr"]),
                       kept=int(event["stdout_kept"]+event["stderr_kept"]))
            if "storage" in event:
                row["stored"] = int(event["stdout_stored"]+event["stderr_stored"])
                row["kept"] += row["stored"]
                row["free"] = int(event["storage"]["remaining"])
        if kind=="page":
            require(event["available"] and event["stream"] in ("stdout","stderr"), "Bad page")
            row.update(ref=ids[event["ref"]],parent=ids[event["source"]],stream=event["stream"],
                       offset=int(event["offset"]),size=int(event["size"]),cost=round(event["elapsed"]*1000))
        if kind=="arrived":
            row["exit"] = int(event["exit"])
        if kind=="checked":
            row.update({"pass":True,"selected":peer})
        if kind=="release-requested":
            row["busy"] = bool(event["busy"])
        if kind=="verified":
            row.update(premises=3,held=0)
        if kind=="settled":
            row.update(grade=1,wall=round(clock["wall"]*1000),verifier=round(clock["verifier"]*1000))
        data.append(row)
    with output.open("x") as sink:
        for item in data:
            sink.write(json.dumps(item)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("right","left"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--replay",type=Path)
    opt = parser.parse_args()
    result = summarize(opt.right,opt.left)
    if opt.replay:
        opt.replay.mkdir(mode=0o700)
        project(opt.right,result["cases"]["right"],opt.replay/"2-workspace.jsonl")
        project(opt.left,result["cases"]["left"],opt.replay/"1-workspace.jsonl")
    print(json.dumps(result,indent=2))
