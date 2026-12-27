"""Audit the two scripted routing experiments from local evidence only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_agenda import check_continuations
from audit_finished import journal
from check_grader import require
from experiment_control import HERE, responses
from pilot_metrics import activity, read

ROLES = ["left","right","tool","late"]


def verify(folder, location):
    rows = journal(folder/"events.jsonl")
    check_continuations(rows)
    result = read(folder/"result.json")
    patch = (folder/"model.patch").read_bytes()
    require(sha256(patch).hexdigest()==result["patch"] and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and result["product"]==42 and result["revisions"]==3 and result["support"]==3,
            "Unexpected solution or proof")
    require(read(folder/"replies.json")==responses(),"Script changed")
    def select(kind):
        return [r for r in rows if r["kind"]==kind]
    trials = []
    calls = select("model_request")
    orders = select("order")
    require([r["role"] for r in calls]==["architect",*ROLES,*([location]*4),*(["tool"]*3)]
            and result["calls"]==12 and len(orders)==11,"Unexpected routing")
    revisions = [r for r in orders if r["role"]!="goal"]
    require([r["role"] for r in revisions]==["architect",location,"tool"] and
            [r["source"] for r in revisions]==[(HERE/f"experiment_{name}.lain").read_text()
                                               for name in ("open","repair","reuse")],
            "Unexpected revision")
    current = None
    pending = []
    receipts = [dict(id=1,source="session",kind="open",ms=0)]
    shared = set()
    retained = []
    previous_ms = 0
    elapsed = 0
    for row in rows:
        role = row["role"]
        kind = row["kind"]
        if kind=="evidence" and set(row["readers"])==set(ROLES):
            shared.add(row["ref"])
        if (kind=="output" and row["ref"] in shared) or kind in ("backjump","pruned"):
            event = dict(id=len(receipts)+1,source=role,
                         kind={"output":"trial","backjump":"refutation","pruned":"pruned"}[kind])
            if kind=="output":
                event["exit"] = row["exit"]
            receipts.append(event)
        if kind=="order":
            require(not pending,"Unsent lease")
            d = row["decision"]
            observed = d["observations"]
            elapsed = row["elapsed"]
            require(d["status"]=="scheduled" and observed["previous-ms"]==previous_ms
                    and observed["timeline"]==row["observations"]["timeline"],"Wrong observations")
            timeline = observed["timeline"]
            require(len(timeline)==len(receipts),"Unexpected timeline length")
            for x,y in zip(receipts,timeline):
                x.setdefault("ms",y["ms"])
                require(x==y,"Wrong observation or private result exposed")
            require(all(a["ms"]<=b["ms"] for a,b in zip(timeline,timeline[1:])),"Reversed clock")
            if row["source"] is not None:
                current=row["source"]
            pending = [g["request"] for g in d["issued"]]
            if "trials" in d:
                require("retained" in d and len(pending)==1 and
                        d["trials"][0]==[pending[0][1]],"Proposed winner did not receive grant")
                retained=d["retained"]
                trials.append(row)
            else:
                require("retained" not in d,"Selection without comparison")
            previous_ms = None
        if kind=="model_request":
            require(pending and pending.pop(0)==row["lease"],"Missing or reordered lease")
            messages=read(folder/(row["id"]+".json"))
            packet=json.loads(messages[2]["content"])
            header=packet.get("board",packet)
            record=header["experiment"]
            require(record["turn"]==row["lease"][0]==observed["turn"]
                    and record["events"]==observed["timeline"] and record["trials"]==d.get("trials",[])
                    and record["retained"]==[{k:v for k,v in action.items() if k in ("op","name")}
                                             for action in retained]
                    and packet.get("active",packet.get("policy"))==current
                    and abs(1000*elapsed-record["order_ms"])<100,"Bad decision feedback")
            if previous_ms is not None:
                require(previous_ms==record["order_ms"],"Inconsistent order time")
            previous_ms=record["order_ms"]
            if role=="tool" and retained:
                require("committed=41" not in str(messages) and "unit=" in str(messages)
                        and "value=" in str(messages),"Wrong shared evidence")
        if kind=="order" and not pending:
            # Orders issuing no request still report their measured cost to the next policy.
            i=orders.index(row)
            previous_ms=orders[i+1]["observations"]["previous-ms"]
            require(abs(previous_ms-1000*elapsed)<100,"Wrong previous duration")
    require(not pending and len(trials)==2,"Incomplete comparisons")
    other = "left" if location=="right" else "right"
    require({e["source"]:e["exit"] for e in receipts if e["kind"]=="trial"}==
            {location:0,other:1,"tool":0},"Probe outcomes changed")
    first,second = [e["decision"] for e in trials]
    route = lambda role: f'(define route (strategy:instrument (network [n] (data:vector "{role}"))))'
    history=[dict(op="load",source=route(location))]
    require(first["trials"]==[[location],[other]] and first["retained"]==history and
            len(first["observations"]["timeline"])==4 and not first["observations"]["refutations"],
            "Did not select successful sibling")
    # world.program/definition appends a newline before the closing parenthesis.
    rewrite = dict(op="rewrite",name="route",source=route("tool")[:-1]+"\n)")
    require(second["trials"]==[["tool"],[location]] and second["retained"]==history+[rewrite] and
            [e["kind"] for e in second["observations"]["timeline"][-2:]]==["refutation","pruned"] and
            second["observations"]["refutations"]==1,"Wrong recovery")
    failed,passed=select("checked")
    jump,=select("backjump")
    pruned,=select("pruned")
    promotion,=select("promoted")
    proof,=select("verified")
    late,=select("retired")
    require(not failed["passed"] and failed["digest"]==jump["digest"]==pruned["digest"]
            and jump["supports"]==1 and passed["passed"] and
            failed["digest"]!=passed["digest"]==promotion["digest"]==result["patch"] and
            proof["proof"]==dict(status="verified",**{"premise-count":3},cancel=[calls[4]["lease"]])
            and late["request"]==calls[4]["id"] and late["seconds"]>=proof["seconds"],
            "Unexpected proof, duplicate or cancellation")
    clocks = [calls[0],calls[1],trials[0],revisions[1],jump,pruned,trials[1],revisions[2],proof,late]
    times=[e["seconds"] for e in clocks]+[result["wall"]]
    require(times==sorted(times) and len(set(times))==len(times),"Invalid chronology")
    spans=activity(rows,0)
    require(spans["solvers"]["peak"]==4 and spans["commands"]["count"]==5 and
            not spans["unfinished_tools"],"Missing activity")
    return dict(times=times, patch=result["patch"], route=location,
                orders=sum(r["elapsed"] for r in orders), trials=[e["elapsed"] for e in trials],
                solvers=spans["solvers"], grants=len(calls), events=len(rows))


def audit(root):
    results={name:verify(root/name,name) for name in ("left","right")}
    require(results["left"]["patch"]==results["right"]["patch"],"Different patches")
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder),indent=2))
