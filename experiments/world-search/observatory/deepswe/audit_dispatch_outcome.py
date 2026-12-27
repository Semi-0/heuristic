"""Audit the recorded handoff against the worker and planner requests and proof."""
import json
from pathlib import Path
import sys

from audit_arrival import verify_repair
from audit_worker import grants_and_leases
from check_dispatch_outcome import CASE, History, LIMITS, PROFILE, load, pilot, recorded, require
from supervision_replay import trace, annotate, records, snapshot


def inspect(path):
    history = History(path)
    memory = history.memory
    result = load(path/"result.json")

    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]

    grants_and_leases(path,history,get,result,LIMITS)
    checks,jumps,winner,proof = verify_repair(path,CASE,get,result,fixed_first=False)
    require(result["arm"]==PROFILE and result["verified"] and winner=="late" and len(checks)==1
            and not jumps and not (path/"expired").exists(), "Wrong proof")
    first,fix = get("launched")
    failed,passed = get("output")
    require([first["operation"],fix["operation"]]==["coral+submit","coral"]
            and [failed["exit"],passed["exit"]]==[1,0], "Commands changed")
    dispatch, = [e for e in get("evidence") if e.get("category")=="dispatch"]
    status, = [e for e in get("evidence") if e.get("category")=="dispatch-result"]
    parent,ref,tool = dispatch["ref"],status["ref"],failed["ref"]
    expected = dict(worker="architect",dispatch=parent,destination="late",exit=1,ref=ref)
    require(status["result_of"]==parent and status["destination"]=="late" and
            memory.entries[ref]["needs"]==[parent] and memory.entries[ref]["readers"]==["architect"]
            and json.loads(memory.recall("architect",ref))==expected and
            all(ref not in memory.visible(r) for r in ("late","tool","left","right"))
            and tool not in memory.visible("architect"), "Incorrect status or readers")
    opening,worker,review = get("context")
    def messages(event):
        return load(path/(event["request"]+".json"))
    private, = [json.loads(m["content"]) for m in messages(worker)[3:]]
    shown = [json.loads(m["content"]) for m in messages(review)[3:5]]
    require(worker["role"]=="late" and review["role"]=="architect" and private["ref"]==tool
            and private["exit"]==1 and private["stderr"] and private["unverified_assignment"]
            and review["projection"]["ids"]==[parent,ref] and expected in shown
            and private["stderr"] not in json.dumps(messages(review))
            and failed["seconds"]<=status["seconds"]<=worker["seconds"]<review["seconds"]<fix["seconds"],
            "Review or private context changed")
    memory.withdrawn.add(parent)
    require(ref not in memory.visible("architect") and tool in memory.visible("late"),
            "Invalid support after withdrawal")
    view = trace(path,scripts=(pilot.client("ddb",assembly=PROFILE).initial,),scripted=True)
    journal = list(records(path/"events.jsonl"))
    events = annotate(journal,view["events"])
    for entry,public in zip(events,snapshot(path),strict=True):
        require(all(entry.get(k)==public.get(k) for k in
                    ("k","r","t","dispatchResult","supports","evidence","supervision")), "Snapshot mismatch")
    ix, = [i for i,e in enumerate(events) if "dispatchResult" in e]
    outcome = events[ix]
    source, = outcome["supports"]
    require(events[source]["dispatchRecord"] and events[outcome["dispatchResult"]]["exit"]==1
            and [e["r"] for e in events if ix in e.get("evidence",[])]==["architect"],
            "Missing link to planner")
    return view, dict(verified=True, grants=result["grants"], calls=0, events=len(events),
                      first=first["seconds"], failure=failed["seconds"], status=status["seconds"],
                      worker=worker["seconds"], review=review["seconds"], fix=fix["seconds"],
                      proof=proof, wall=result["wall"], patch=result["patch"])


if __name__=="__main__":
    prior,path = map(Path,sys.argv[1:])
    require(recorded(prior/"live/paced")==load(path/"replies.json")
            and (prior/"live/paced/model.patch").read_bytes()==(path/"model.patch").read_bytes(),
            "Flash recording or result changed")
    print(json.dumps(inspect(path)[1],indent=2))
