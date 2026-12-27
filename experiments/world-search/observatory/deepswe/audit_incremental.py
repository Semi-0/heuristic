"""Audit the fixed-worker controls. No model or execution of proposed source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_finished import journal
from author_choice import ROLES
from check_grader import require
from incremental_control import GOAL, OPEN, RACE, REUSE, responses
from pilot import client
from pilot_metrics import read


def continuations(rows):
    """Reconstruct each ticket, including cancellation of an outstanding shell."""
    pending,started,cancelled={},{},{}
    steps=[]
    for row in rows:
        role,kind=row["role"],row["kind"]
        if kind=="opening":
            pending=dict(row["pending"])
        if kind=="effect":
            ticket=row["ticket"]
            require(pending.get(role)==ticket and ticket not in started,"Reissued effect")
            started[ticket]=row["instruction"]["op"]
        if kind=="receipt":
            ticket=row["ticket"]
            require(pending.pop(role)==ticket and started[ticket]==row["op"],"Invalid effect receipt")
            resumed=dict(row["pending"])
            for worker,original in pending.items():
                if resumed.get(worker)!=original:
                    require(row["op"]=="check" and row["value"] is True and
                            started[original] in ("arrival","shell","timer"),"Dropped effect before success")
                    cancelled[original]=(worker,started[original])
            pending=resumed
            steps.extend(r["step"] for r in row["steps"])
        if kind=="withdraw":
            require(cancelled.pop(row["ticket"])==(role,row["op"]),"Wrong withdrawal")
    require(not pending and not cancelled and steps==list(range(steps[0],steps[-1]+1)),
            "Incomplete continuation")


def verify(folder,location,*,hold=False):
    agent=client("ddb",assembly="incremental")
    rows=journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    result=read(folder/"result.json")
    patch=(folder/"model.patch").read_bytes()
    require(result["product"]==42 and result["support"]==3 and
            patch.endswith(b"@@ -0,0 +1 @@\n+42\n") and sha256(patch).hexdigest()==result["patch"],
            "Unexpected patch")
    require(read(folder/"replies.json")==responses(hold=hold),"Script changed")
    fallback=location=="right"
    calls=events("model_request")
    require([c["role"] for c in calls]==["architect","left","left","tool","late",*([location]*3)]
            and result["calls"]==8 and result["revisions"]==3-int(fallback),"Unexpected requests")
    orders=events("order")
    sources=[("goal",agent.initial),("architect",OPEN),("left",RACE)]
    if not fallback:
        sources.append((location,REUSE))
    require([(r["role"],r["source"]) for r in orders if r["source"] is not None]==sources,
            "Missing or unexpected allocation revision")
    next_grants=[]
    shared=set()
    public=[dict(id=1,kind="open",source="session",ms=0)]
    prior=[]
    choices=[]
    frames={}
    previous,seen={},set()
    for row in rows:
        kind,role=row["kind"],row["role"]
        require(row["after"]==previous.get(role) and row["id"] not in seen,"Broken journal link")
        previous[role]=row["id"]
        seen.add(row["id"])
        if kind=="evidence" and set(row["readers"])==set(ROLES):
            shared.add(row["ref"])
        if kind=="output" and row["ref"] in shared:
            public.append(dict(id=len(public)+1,kind="trial",source=role,exit=row["exit"]))
        if kind=="order":
            require(not next_grants,"Superseded grant")
            d=row["decision"]
            if d["status"]=="consume":
                require(row["source"] is None,"Lost revision")
                continue
            require(d["status"]=="scheduled","Order rejected")
            facts=d["observations"]
            timeline=facts["timeline"]
            require(row["observations"]["timeline"]==timeline and len(timeline)==len(public),
                    "Missing shared observation")
            for x,y in zip(public,timeline,strict=True):
                x.setdefault("ms",y["ms"])
                require(x==y,"Altered or private observations")
            if row["source"] is not None:
                current=row["source"]
            next_grants=[g["request"] for g in d["issued"]]
            if "trials" in d:
                choices.append(row)
                prior=d["retained"]
                require([g[1] for g in next_grants]==[location] and
                        any(e.get("exit")==0 and e["source"]==location for e in timeline),
                        "Winning worker missing evidence or grant")
            else:
                require("retained" not in d,"Unsupported winner")
        if kind=="model_request":
            require(next_grants and next_grants.pop(0)==row["lease"],"Missing grant")
            messages=read(folder/(row["id"]+".json"))
            packet=json.loads(messages[2]["content"])
            header=packet.get("board",packet)
            record=header["experiment"]
            if role=="architect":
                require(messages[0]["content"].startswith(agent.author+"\n\n")
                        and OPEN.splitlines()[0] in agent.author and "only when listed" in agent.author,
                        "Incorrect revision guidance")
            elif role=="left":
                require(OPEN.splitlines()[0] in header["policy"],"Missing race syntax")
            require(messages[1]["content"]==GOAL and
                    packet.get("active",packet.get("policy"))==current and
                    record["turn"]==row["lease"][0]==facts["turn"] and record["events"]==timeline
                    and record["trials"]==d.get("trials",[])
                    and record["retained"]==[dict(op=r["op"]) for r in prior],
                    "Changed policy, goal or experiment feedback")
            frames[row["id"]]=header
    require(not next_grants,"Undelivered requests")
    expected={"left":1,"late":int(location!="late")}
    if not hold:
        expected["tool"]=int(location!="tool")
    if fallback:
        expected["right"]=0
    drains=[e for e in events("withdraw") if e["op"]=="shell"]
    for e in drains:
        role=e["role"]
        require(expected.pop(role)==1 and not fallback,"Unexpected withdrawal")
        tail=[r for r in rows if r["role"]==role and r["seconds"]>e["seconds"]]
        require([r["kind"] for r in tail]==["release-requested","arrived","released"]
                and tail[0]["busy"] and tail[1]["exit"]==1,"Withdrawn result consumed or lost")
    exits=[(r["source"],r["exit"]) for r in public[1:]]
    require(len(exits)==len(expected) and dict(exits)==expected,"Wrong probes")
    require(frames[calls[2]["id"]]["experiment"]["events"][-1]["exit"]==1,
            "First worker did not receive failure")
    if fallback:
        require(not choices and not prior,"Two failures retained a winner")
    else:
        chosen,=choices
        other="late" if location=="tool" else "tool"
        index="0" if location=="tool" else "(- n 1)"
        require(chosen["decision"]["trials"]==[[location],[other]] and
                prior==[dict(op="load",source=f"(define pick (strategy:instrument (network [n] (data:vector {index}))))")],
                "Incorrect ranking or retained program")
    checked,=events("checked")
    promoted,=events("promoted")
    proof,=events("verified")
    require(checked["passed"] and checked["role"]==promoted["role"]==location and
            checked["digest"]==promoted["digest"]==result["patch"] and
            proof["proof"]==dict(status="verified",**{"premise-count":3},
                                 cancel=[calls[3]["lease"]] if hold else []) and
            proof["seconds"]<=result["wall"],"Wrong handoff or proof")
    if hold:
        retired,=events("retired")
        require(retired["request"]==calls[3]["id"] and retired["seconds"]>=proof["seconds"],
                "Parked request did not retire")
    return dict(events=len(rows),leases=len((folder/"leases.jsonl").read_text().splitlines()),
                calls=result["calls"],orders=len(orders),first=calls[1]["seconds"],
                pair=calls[3]["seconds"],probes=exits,selected=choices[0]["seconds"] if choices else None,
                orderSeconds=sum(r["elapsed"] for r in orders),proof=proof["seconds"],
                wall=result["wall"],cancelled=len(events("retired")),drained=len(drains),
                patch=result["patch"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    path=parser.parse_args().folder
    report={s:verify(path/s,s) for s in ("tool","late","right")}
    report["held"]=verify(path/"held","late",hold=True)
    print(json.dumps(report,indent=2))
