"""Audit only the offline two-input control, including its cancelled peer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from agenda_control import GOAL, revision
from audit_finished import journal
from check_grader import require
from pilot_metrics import activity, read

ROLES = ["left","right","tool","late"]


def check_continuations(events):
    live, issued, withdrawn = {}, set(), []
    steps = []
    for e in events:
        role = e["role"]
        if e["kind"]=="opening":
            live = dict(e["pending"])
        if e["kind"]=="effect":
            require(live.get(role)==e["ticket"] and e["ticket"] not in issued,"Reused effect")
            issued.add(e["ticket"])
        if e["kind"]=="receipt":
            require(live.pop(role)==e["ticket"] and e["ticket"] in issued,"Stale receipt")
            resumed = dict(e["pending"])
            missing = [(k,t) for k,t in live.items() if resumed.get(k)!=t]
            if missing:
                require(e["op"]=="check" and e["value"] is True and
                        [k for k,_ in missing]==["inference"],"Lost independent work")
                withdrawn.extend(missing)
            live = resumed
            steps.extend(r["step"] for r in e["steps"])
        if e["kind"]=="withdraw":
            require(withdrawn==[(role,e["ticket"])] and e["op"]=="arrival","Unmatched withdrawal")
            withdrawn.clear()
    require(not live and not withdrawn and steps==list(range(steps[0],steps[-1]+1)),
            "Incomplete continuation")


def verify(folder, *, prior=False):
    events = journal(folder/"events.jsonl")
    check_continuations(events)
    result = read(folder/"result.json")
    patch = (folder/"model.patch").read_bytes()
    require(sha256(patch).hexdigest()==result["patch"] and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and result["product"]==42 and result["revisions"]==4,"Different committed answer")
    def select(kind):
        return [r for r in events if r["kind"]==kind]
    orders = select("order")
    calls = select("model_request")
    packets = {r["request"]:r["projection"] for r in select("context")}
    require([r["role"] for r in calls]==["architect","architect","left","right","late","right",
            "left","tool","tool","left","left","tool","tool","tool"] and
            len(packets)==len(calls)==result["calls"]==14,"Unexpected grant sequence")
    require([r["role"] for r in orders if r["role"]!="goal"]==
            ["architect","architect","right","left","left"] and
            [r["decision"]["status"] for r in orders]==["scheduled","invalid"]+["scheduled"]*12
            and orders[1]["source"]=="","Wrong proposals")
    issued = [item["request"] for e in orders for item in e["decision"].get("issued",[])]
    require(issued==[r["lease"] for r in calls] and len(issued)==len(set(map(tuple,issued))),
            "Grant reused or skipped")
    sources = []
    count = 0
    for event in events:
        if event["kind"]=="order":
            order = event["decision"]
            if order["status"]=="scheduled" and event["source"] is not None:
                sources.append(event["source"])
        if event["kind"]!="model_request":
            continue
        msgs = read(folder/(event["id"]+".json"))
        message = json.loads(msgs[2]["content"])
        header = message.get("board",message)
        require(msgs[1]["content"]==GOAL and header["revisions"]==len(sources)-1 and
                message.get("active",message.get("policy"))==sources[-1],"Wrong policy or task")
        if not prior:
            facts = order["observations"]
            require(header["allocation"]==dict(capacity=4,busy_before=facts["busy"],
                    running_before=facts["roster"]["running"],draining_before=facts["draining"],
                    issued=[g["role"] for g in order["issued"]],idle_after=order["idle"]),
                    "Misreported capacity or grant")
        if count==1:
            require(header["rejected"]==1 and "budget ran out" in message["diagnostic"],
                    "No correction feedback")
        ids = packets[event["id"]]["ids"]
        if count==7:
            require(ids==["turn-1","turn-2"] and "unit=7" in str(msgs[3:]) and
                    "value=6" in str(msgs[3:]),"No joint evidence")
        if count==9:
            require(event["purpose"]=="repair" and "turn-3" not in ids and
                    "committed=41" not in str(msgs[3:]) and select("backjump")[0]["digest"] in ids,
                    "Missing failure or private output escaped")
        if count==11:
            require("turn-4" in ids and "turn-1" in ids and "turn-2" in ids,
                    "Lost original or corrected evidence")
        count += 1
    if not prior:
        require(sources[1:]==[revision(),revision("unit"),revision("value","unit"),
                revision("value","unit",repair=True)],"Not the known fixture sources")
    failed,passed=select("checked")
    jump,=select("backjump")
    pruned,=select("pruned")
    transfer,=select("promoted")
    proof,=select("verified")
    late,=select("retired")
    require(not failed["passed"] and passed["passed"] and
            failed["digest"]==jump["digest"]==pruned["digest"]!=passed["digest"] and
            passed["digest"]==transfer["digest"]==result["patch"] and jump["supports"]==1 and
            proof["proof"]=={"status":"verified","premise-count":3,"cancel":[calls[4]["lease"]]} and
            late["request"]==calls[4]["id"] and late["seconds"]>=proof["seconds"],
            "Wrong repair, pruning, promotion or retirement")
    phases = [calls[0],calls[1],calls[2],calls[7],jump,calls[9],pruned,proof,late]
    times = [r["seconds"] for r in phases]+[result["wall"]]
    require(times==sorted(times) and len(set(times))==len(times),"Non-monotone timing")
    spans = activity(events,0)
    require(spans["solvers"]["peak"]==3 and spans["commands"]["count"]==5 and
            not spans["unfinished_tools"],"Solver or tool trace incomplete")
    warm = [r["elapsed"] for r in orders if r["role"]=="goal" and r["decision"].get("reused")]
    return dict(times=times,warm_median=median(warm),order_total=sum(r["elapsed"] for r in orders),
                patch=result["patch"],solvers=spans["solvers"],outputs=len(select("output")))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--single",action="store_true",help="Verify one current control directory")
    args = parser.parse_args()
    if args.single:
        result = verify(args.folder)
    else:
        result = dict(delegated=verify(args.folder/"delegated",prior=True),
                      feedback=verify(args.folder/"feedback"))
        require(result["delegated"]["patch"]==result["feedback"]["patch"],"Unmatched answer")
    print(json.dumps(result,indent=2))
