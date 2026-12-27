"""Read the reserve fixtures, reconstruct all grants and check selective recovery."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_finished import journal
from audit_incremental import continuations
from check_grader import require
from pilot import client
from pilot_metrics import read
from reserve_control import GOAL, PROGRAM, scripts

CASES=("stale-left","stale-right","duplicate-left","missing-right","current-left")


def rule(role,initial):
    position="0" if role=="left" else "(- n 1)"
    code=f"(define pick (strategy:instrument (network [n] (data:vector {position})))"
    if initial:
        return dict(op="load",source=code+")")
    return dict(op="rewrite",source=code+"\n)",name="pick")


def verify(folder,case):
    mode,first=case.split("-")
    peer="right" if first=="left" else "left"
    changed=mode in ("stale","duplicate")
    fallback=mode in ("missing","duplicate")
    winner="tool" if fallback else peer if changed else first
    rows=journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    package=client("ddb",assembly="reserve")
    result=read(folder/"result.json")
    patch=(folder/"model.patch").read_bytes()
    require(result["support"]==3 and result["product"]==42 and result["revisions"]==1
            and patch.endswith(b"@@ -0,0 +1 @@\n+42\n") and sha256(patch).hexdigest()==result["patch"]
            and read(folder/"replies.json")==scripts(first),"Unverified source or product")
    calls=events("model_request")
    attempts=[first]+([peer] if changed else [])+(["tool"] if fallback else [])
    expected=["architect","left","right"]+[role for role in attempts for _ in range(2)]
    require([c["role"] for c in calls]==expected and result["calls"]==len(expected)
            and sorted(e["role"] for e in events("launched"))==sorted(["left","right",*attempts]),
            "Repeated probe or missing request")
    require([(r["role"],r["source"]) for r in events("order") if r["source"] is not None]==
            [("goal",package.initial),("architect",PROGRAM)],"Unexpected author intervention")
    checks=events("checked")
    jumps,skips=events("backjump"),events("pruned")
    require([e["passed"] for e in checks]==([False] if mode!="current" else [])+[True]
            and len(jumps)==int(mode!="current") and len(skips)==int(mode=="duplicate"),
            "Rechecked a known patch or lost a conflict")
    if jumps:
        jump,=jumps
        require(checks[0]["digest"]==jump["digest"]!=result["patch"] and jump["supports"]==1
                and checks[0]["role"]==jump["role"]==first,"Wrong explanation")
        if skips:
            require(skips[0]["role"]==peer and skips[0]["digest"]==jump["digest"] and
                    skips[0]["seconds"]>jump["seconds"],"Unrelated duplicate")
    promoted,=events("promoted")
    proof,=events("verified")
    require(checks[-1]["role"]==promoted["role"]==winner
            and checks[-1]["digest"]==promoted["digest"]==result["patch"]
            and proof["proof"]==dict(status="verified",**{"premise-count":3},cancel=[])
            and proof["seconds"]<=result["wall"],"Wrong promotion or proof")
    decisions=[]
    previous,seen,shared={},set(),set()
    public=[dict(source="session",kind="open",id=1,ms=0)]
    pending,retained=[],[]
    clears=0
    for row in rows:
        role,kind=row["role"],row["kind"]
        require(row["after"]==previous.get(role) and row["id"] not in seen,"Broken role history")
        previous[role]=row["id"]
        seen.add(row["id"])
        if kind=="evidence" and set(row["readers"])=={"left","right","tool","late"}:
            shared.add(row["ref"])
        if kind=="output" and row["ref"] in shared:
            public.append(dict(source=role,kind="trial",id=len(public)+1,exit=row["exit"]))
        if kind in ("backjump","pruned"):
            public.append(dict(source=role,kind="refutation" if kind=="backjump" else kind,id=len(public)+1))
        if kind=="order":
            require(not pending,"Unsent lease")
            d=row["decision"]
            if d["status"]=="consume":
                require(row["source"] is None,"Lost proposal")
                continue
            elapsed=row["elapsed"]
            require(d["status"]=="scheduled","Bad order")
            facts=d["observations"]
            timeline=facts["timeline"]
            require(row["observations"]["timeline"]==timeline and len(timeline)==len(public),
                    "Missing shared observation")
            for x,y in zip(public,timeline,strict=True):
                x.setdefault("ms",y["ms"])
                require(x==y,"Altered evidence or private result exposed")
            pending=[g["request"] for g in d["issued"]]
            if "trials" in d:
                selected=peer if decisions else first
                other=first if decisions else peer
                retained=retained+[rule(selected,not decisions)]
                require(d["trials"]==[[selected],[other]] and d["retained"]==retained
                        and [r[1] for r in pending]==[selected],"Wrong rewrite or grant")
                if decisions:
                    require(timeline[-1]["kind"]=="refutation" and timeline[-1]["source"]==first,
                            "Switch without refutation")
                decisions.append(row)
            elif "retained" in d:
                require(fallback and d["retained"]==[] and [r[1] for r in pending]==["tool"],
                        "Wrong fallback")
                retained=[]
                clears+=1
        if kind=="model_request":
            require(pending and pending.pop(0)==row["lease"],"Missing grant")
            messages=read(folder/(row["id"]+".json"))
            packet=json.loads(messages[2]["content"])
            header=packet.get("board",packet)
            record=header["experiment"]
            require(record["order_ms"]>=0 and abs(record["order_ms"]-1000*elapsed)<100 and
                    header["allocation"]["issued"]==[x["role"] for x in d["issued"]] and
                    header["allocation"]["idle_after"]==d["idle"],"Wrong budget feedback")
            if role=="architect":
                require(messages[0]["content"].startswith(package.author+"\n\n"),"Changed contract")
            require(messages[1]["content"]==GOAL and
                    packet.get("active",packet.get("policy"))==(package.initial if role=="architect" else PROGRAM)
                    and record["turn"]==row["lease"][0]==facts["turn"] and record["events"]==timeline
                    and record["trials"]==d.get("trials",[])
                    and record["retained"]==[{k:v for k,v in r.items() if k in ("op","name")} for r in retained],
                    "Missing worker feedback")
            if jumps and row["seconds"]>jumps[0]["seconds"]:
                context=[m["content"] for m in messages[3:]]
                require("Public product check failed for patch "+jumps[0]["digest"] in context
                        and sum('"command": "probe"' in text for text in context)==2,
                        "Lost refutation or shared probes")
    probes=[e for e in public if e["kind"]=="trial"]
    require([(e["source"],e["exit"]) for e in probes]==[(first,0),(peer,int(mode=="missing"))]
            and len(decisions)==1+int(changed) and clears==int(fallback) and not pending,
            "Incomplete comparison")
    return dict(winner=winner,events=len(rows),leases=len((folder/"leases.jsonl").read_text().splitlines()),
                calls=len(calls),orders=len(events("order")),checks=len(checks),pruned=len(skips),
                deferred=sum(r["decision"]["status"]=="consume" for r in events("order")),
                policy=sum(r["elapsed"] for r in events("order")),first=calls[1]["seconds"],
                choice=decisions[0]["seconds"],correction=decisions[1]["seconds"] if changed else None,
                backjump=jumps[0]["seconds"] if jumps else None,proof=proof["seconds"],wall=result["wall"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    root=parser.parse_args().folder
    print(json.dumps({key:verify(root/key,key) for key in CASES},indent=2))
