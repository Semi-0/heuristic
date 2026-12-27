"""Match interruption to its lease, the private note, replacement and clean verification."""
import json
from pathlib import Path
import sys

from audit_arrival import verify_repair
from audit_worker import History, grants_and_leases, load
from check_interrupt import CASE, LABEL, LIMITS, NOTE, PROFILE, pilot, require, script
from supervision_replay import annotate, records, snapshot, trace


def audit(path,prior):
    history=History(path)
    result=load(path/"result.json")
    events=list(history.events.values())

    def get(kind,role=None):
        return [r for r in events if r["kind"]==kind and (role is None or r["role"]==role)]

    def messages(context):
        return load(path/(context["request"]+".json"))

    require(result["arm"]==PROFILE and not (path/"expired").exists()
            and load(path/"replies.json")==script(prior/"live/early"), "Invalid fixture")
    grants_and_leases(path,history,get,result,LIMITS)
    checks,jumps,winner,proof=verify_repair(path,CASE,get,result,fixed_first=False)
    require(result["verified"] and winner=="late" and len(checks)==1 and not jumps
            and (path/"model.patch").read_bytes()==(prior/"live/early/model.patch").read_bytes(),
            "Invalid repair")
    original,new=get("model_request","late")
    old_context,new_context=get("context","late")
    sibling,=get("model_request","right")
    sibling_done,=get("model_reply","right")
    planner,review=get("context","architect")
    signal,=get("signal","architect")
    note,=[e for e in get("evidence") if e.get("category")=="peer"]
    cancelled,=[e for e in get("order") if e["decision"].get("cancel")]
    retired,=get("retired")
    accepted,=get("model_reply","late")
    require(signal["name"]==LABEL and note["readers"]==["architect","late"]
            and cancelled["decision"]["cancel"]==[original["lease"]]
            and retired["request"]==original["id"] and accepted["request"]==new["id"]
            and sibling_done["request"]==sibling["id"] and original["lease"]!=new["lease"]
            and all(e["operation"]!="stale" for e in get("launched")), "Unexpected release or grant")
    require(sibling["seconds"]<review["seconds"]<signal["seconds"]<=cancelled["seconds"]
            <=retired["seconds"]<=new["seconds"]<=new_context["seconds"]<=sibling_done["seconds"]
            <=accepted["seconds"]<proof, "Expected overlapping sibling and ordered handoff")
    key=note["ref"]
    original_error=get("output","late")[0]
    memory=history.memory
    text=memory.recall("late",key)
    require(json.loads(text)==dict(worker="architect",ref=key,label=LABEL,unverified_message=NOTE)
            and key not in old_context["projection"]["ids"]
            and key in new_context["projection"]["ids"]
            and all(key not in memory.visible(r) for r in ("left","right","tool"))
            and dict(role="user",content=text) in messages(new_context)
            and all(original_error["ref"] in ctx["projection"]["ids"] for ctx in (old_context,new_context))
            and NOTE not in json.dumps(messages(get("context","right")[0])), "Incorrect audience or history")
    prompt=messages(review)
    require(json.loads(prompt[2]["content"])["note_recipients"]==["left","right","tool","late"]
            and "interrupt" in prompt[-1]["content"] and "1024 UTF-8 bytes" in prompt[0]["content"],
            "Missing reviewer capability")
    clocks={tuple(e["decision"]["brief"]["save-due-ms"]) for e in get("order")
            if "save-due-ms" in e["decision"].get("brief",{})}
    deadlines,=clocks
    for role,index in [("right",1),("late",3)]:
        require(deadlines[index]==int(1000*get("launched",role)[0]["seconds"])+900000,
                "Changed deadline")
    trace_view=trace(path,scripts=(pilot.client("ddb",assembly=PROFILE).initial,),scripted=True)
    view=annotate(list(records(path/"events.jsonl")),trace_view["events"])
    for r,s in zip(view,snapshot(path),strict=True):
        require(all(r.get(k)==s.get(k) for k in ("k","r","t","reviewNote","evidence","stops","stop")),
                "Different links on replay")
    index,=[i for i,e in enumerate(view) if "reviewNote" in e]
    require([e["r"] for e in view if index in e.get("evidence",[])]==["late"]
            and NOTE not in json.dumps(trace_view), "Unexpected public note or delivery")
    return trace_view,dict(verified=True,wall=result["wall"],grants=result["grants"],events=len(view),
             direct=get("launched","late")[0]["seconds"],review=review["seconds"],
             signal=signal["seconds"],withdrawal=cancelled["seconds"],retired=retired["seconds"],
             delivery=new_context["seconds"],otherStart=sibling["seconds"],otherEnd=sibling_done["seconds"],
             deadline=deadlines[3]/1000,proof=proof)


if __name__=="__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:]))[1],indent=2))
