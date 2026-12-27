"""Reconcile the single real policy response. No network or code execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_meter import packet, read, rows
from audit_provider import check_supply, encode, leg, load, require
from author_choice import BUDGET, GOAL, ROLES, TURNS, client


def verify_turn(path,messages,result):
    events=rows(path,"events.jsonl")
    last,seen={},set()
    for event in events:
        require(event["id"] not in seen and event["after"]==last.get(event["role"]),"Broken role history")
        seen.add(event["id"])
        last[event["role"]]=event["id"]
    require([e["kind"] for e in events]==
            ["runtime","opening","preparation","order","model_request","context","model_reply"]
            and [e["seconds"] for e in events]==sorted(e["seconds"] for e in events),
            "Wrong planner journal")
    _,opening,_,order,request,context,reply=events
    owner=load(path/"owner.json")
    require(request["purpose"]=="author" and request["role"]=="architect"
            and request["deadline"]==int(opening["deadline"]*1000)==int(owner["deadline"]*1000)
            and opening["provider_calls"]==1 and opening["virtual_turns"]==TURNS,
            "Incorrect planner limits")
    leases=rows(path,"leases.jsonl")
    require([e["action"] for e in leases]==["open","observed","scheduled","accepted"]
            and all(e["seq"]==e["version"]==i and e["capacity"]==BUDGET.slots
                    and e["remaining"]==TURNS-int(i>=2) and e["idle"]==BUDGET.slots-int(i==2)
                    and e["busy"]==e["issued"]==([[2,"W1"]] if i==2 else [])
                    and not e["draining"] for i,e in enumerate(leases))
            and leases[2]["issued"]==[leases[3]["receipt"]]==[[2,"W1"]]
            and request["lease"]==context["lease"]==[2,"architect"]
            and leases[3]["provider"]==dict(limit=BUDGET.slots,outside=0,unresolved=0),
            "Wrong planner allocation")
    source,=(path/"model-traces").glob("*/*.request.json.gz")
    response,=(path/"model-traces").glob("*/*.response.json.gz")
    require(response==source.with_name(source.name.replace(".request.",".response.")),
            "Unmatched model traces")
    sent=read(source)
    got=read(response)
    item,=messages
    text=item["text"]
    answer=got["response"]
    require(sent["requestId"]==got["requestId"]==request["id"]==context["request"]==reply["request"]
            and sent["call"]==got["call"] and sent["timeoutMs"]>0
            and encode(packet(sent["request"],BUDGET))==encode(item["body"])
            and answer["usage"]==reply["usage"]==item["usage"] and answer["http-status"]==200
            and answer["finish-reason"]==reply["finish"]==item["finish"]
            and item["finish"] in ("stop","length") and not item["tool"] and not item["body"].get("tools")
            and bool(answer["truncated?"])==reply["truncated"]==(item["finish"]=="length")
            and answer["text"]==reply["text"]==text,"Model, gateway and receipt disagree")
    projection=context["projection"]
    require(projection["status"]=="ready" and projection["tokens"]==item["usage"]["prompt_tokens"]
            and projection["limit"]==BUDGET.context and projection["reserve"]==BUDGET.output,
            "Wrong token count")
    system,task,update=item["body"]["messages"]
    active=client("ddb",assembly="experiment")
    brief=json.loads(update["content"])
    require(system["role"]=="system" and system["content"].startswith(active.author+"\n\n")
            and task==dict(role="user",content=GOAL) and update["role"]=="user"
            and brief["active"]==order["source"]==active.initial
            and brief["board"]["remaining"]==TURNS-1
            and brief["board"]["roster"]["authors"]==ROLES
            and brief["board"]["allocation"]==dict(capacity=4,busy_before=0,running_before=[],
                    draining_before=0,issued=["architect"],idle_after=3),"Changed messages")
    complete=bool(text.strip()) and not reply["truncated"]
    file=path/"response.lain"
    require(result==dict(request=request["id"],finish=item["finish"],characters=len(text),complete=complete)
            and (file.read_bytes()==text.encode() if complete else not file.exists()),
            "Edited or partial source")
    return dict(complete=complete,characters=len(text),sha256=sha256(text.encode()).hexdigest(),
                grantSeconds=request["seconds"],receiptSeconds=reply["seconds"],
                deadlineMs=request["deadline"],timeoutMs=sent["timeoutMs"])


def audit(root):
    charges={}
    record=leg(root,"ddb",charges,False,limits=BUDGET,review=verify_turn)
    check_supply(root,charges,owners=1,limits=BUDGET)
    return record


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder),indent=2))
