"""Reconcile scripted failure-driven context selection against stored receipts only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_dialogue import (FORMAT, ROLES, audit, budget, check_receipts, project,
                            reconcile_meter, require, rows, seconds, trace_packets)
from audit_retained import absent
from outcome_sample import FIRST, GOAL, GRANTS, LOCAL, RANK, SECOND, SHARED, WINDOW, outputs
from retained_sample import commit, verifier

TOKENS = 131072
ROSTER = ["architect","left","right","right","left","tool","right","right"]


def unsuccessful(root):
    path = root/"combined"
    events = rows(path,"events.jsonl")
    end = rows(path,"attempt.jsonl")[-1]
    row,balance,wire = reconcile_meter(path,"ddb",2,end["seconds"],tokens=TOKENS,calls=8)
    packets,_,requests = trace_packets(path,wire,events)
    bad = GRANTS.replace("(if free cohort", "(data:pick free cohort")
    invalid = [e for e in events if e["kind"]=="order" and e["role"]=="architect"]
    require(end["action"]=="exit" and end["reason"]=="unverified" and end["balance"]==balance
            and not (root/"race.json").exists() and len(invalid)==2
            and all(e["source"]==bad and e["decision"]["status"]=="invalid" for e in invalid)
            and all(q["role"]=="architect" and packets[q["id"]][1]==bad for q in requests)
            and not any(e["kind"] in ("launched","verified","promoted") for e in events),
            "Unexpected activity after unresolved program")
    row["wall_to_agent_exit"] = row.pop("wall")
    return row


def inputs(root, events, wire):
    target = (root/"target").read_text()
    expected = outputs(target)
    edit = commit(target+"\n")
    expected[edit] = ("committed\n",0)
    require((root/"sample/tests/test.sh").read_text()==verifier(target)
            and (root/"sample/instruction.md").read_text()==GOAL,"Unexpected task")
    packets,views,requests = trace_packets(root/"combined",wire,events)
    require([e["role"] for e in requests]==ROSTER, "Request role drift")
    bodies = {}
    evidence = [e for e in events if e["kind"]=="evidence"]
    out = [e for e in events if e["kind"]=="output"]
    roles = ["left","right","left","tool","right"]
    require(len(evidence)==len(out)==5 and [e["role"] for e in events if e["kind"]=="launched"]==roles
            and [e["readers"] for e in evidence]==[ROLES,["right"],ROLES,ROLES,["right"]],
            "Repeated execution or wrong readers")
    for i,(command,(text,code)) in enumerate(expected.items()):
        ref = f"turn-{i+1}"
        e,o = evidence[i],out[i]
        require(o["ref"]==e["ref"]==ref and e["role"]==o["role"]==roles[i] and e["category"]=="shell"
                and o["exit"]==code and o["stdout_hash"]==sha256(text.encode()).hexdigest()
                and o["stdout_kept"]==o["stdout"]==len(text.encode()) and o["stderr"]==0, "Output drift")
        bodies[ref] = dict(worker=roles[i],command=command,exit=code,stdout=text,stderr="")
    selected = [[],[],[],[2],[1],[1],[3],[3,5]]
    actions = {1:("share",FIRST),2:("inspect",LOCAL),4:("share",SECOND),5:("share",SHARED),
               6:("inspect",edit)}
    for i,q in enumerate(requests):
        ms,response = packets[q["id"]]
        p = views[q["id"]]
        # Older controls carried the solver task into the ranking turn.
        goal = GOAL
        if i==3 and "(define prioritize ...)" in ms[0]["content"]:
            goal = "Write the Lain ranking rule for the missed evidence in the final record."
        require(ms[1]["content"]==goal and p["ids"]==[f"turn-{k}" for k in selected[i]],
                "Wrong goal or selection")
        if i<6:
            absent([ms,response],target)
        if i==0:
            require(response==GRANTS and "replaces the active policy" in ms[0]["content"],"Not a planner")
            continue
        header = json.loads(ms[2]["content"])
        observed = [] if i<3 else ["turn-1" if i<6 else "turn-3"]
        require(header["policy"]==GRANTS and header["worker"]==q["role"] and header["team"]==ROLES
                and header["remaining"]==[None,5,5,2,2,2,1,0][i] and p["limit"]==WINDOW
                and p["observed"]==observed and p["version"]==int(i>=6) and p["author"]==(i==3)
                and p["review"]=={3:"revise",6:"retain"}.get(i,"covered"), "Stale feedback or budget")
        data = [json.loads(m["content"]) for m in ms[3:]]
        if i==3:
            brief = data.pop()
            require("Revise your evidence ranking" in ms[0]["content"] and FORMAT not in str(ms)
                    and "feed:unsuccessful" in ms[0]["content"] and response==RANK and brief["remaining"]==2
                    and brief["missed"]==[dict(kind="shell",tokens=717,exit=7)],"Wrong review")
        else:
            action = dict(action="submit") if i==7 else dict(action=actions[i][0],command=actions[i][1])
            require(ms[0]["content"]==FORMAT and json.loads(response)==action,"Wrong worker action")
        require(data==[bodies[ref] for ref in p["ids"]], "Unlinked or private evidence")
    trials = views[requests[6]["id"]]["trials"]
    require(sum(len(p.get("trials",[])) for p in views.values())==len(trials)==2,"Unexpected trial")
    for t,state,old,new in zip(trials,["validate","retain"],[2,4],[1,3]):
        require(t["status"]==state and t["cursor"]==old and t["parent"]==0
                and t["incumbent"]["ids"]==[f"turn-{old}"]
                and t["candidate"]["ids"]==t["targets"]==[f"turn-{new}"]
                and all(t[k]["limit"]==WINDOW and t[k]["status"]=="ready" for k in ("incumbent","candidate")),
                "Different trial inputs or failed transfer")
    return requests,trials


def inspect(root):
    trial = root/(root.name+"-race")
    info = audit(trial)
    stored = json.loads((root/"race.json").read_bytes())
    result = json.loads((trial/"result.json").read_bytes())
    require(info==dict(stored,wall=None) and info["passed"] and info["selection"]=="right" and
            info["calls"]==8 and info["remaining"]==0 and info["revisions"]==1 and
            stored["wall"]>=seconds(result)>0,"Unconfirmed trial")
    path = root/"combined"
    row,balance,wire = reconcile_meter(path,"ddb",8,stored["wall"],tokens=TOKENS,calls=8)
    events = rows(path,"events.jsonl")
    def get(kind):
        return [e for e in events if e["kind"]==kind]
    receipts = check_receipts(events)
    requests,trials = inputs(root,events,wire)
    arrivals = [e["value"] for e in receipts if e["op"]=="arrival"]
    author, = [e for e in get("model_reply") if e.get("author")]
    require(arrivals==ROSTER[:3]+["reviewed"]+ROSTER[4:] and author["request"]==requests[3]["id"]
            and [e["value"] for e in receipts if e["op"]=="shell"]==[7,0,9,0,0]
            and [e["value"] for e in receipts if e["op"]=="intent"]==
                ["share","inspect","share","share","inspect","submit"]
            and requests[5]["seconds"]<author["seconds"]<get("output")[2]["seconds"],
            "Review did not overlap siblings or also executed a tool")
    proof, = get("verified")
    checked, = get("checked")
    published, = get("promoted")
    snapshot, = get("snapshot")
    ledger = rows(path,"leases.jsonl")
    require(checked["passed"] and published["role"]==checked["role"]==snapshot["role"]=="right"
            and checked["head"]==published["head"]==snapshot["head"]
            and checked["digest"]==published["digest"]==snapshot["digest"]==info["digest"]
            and published["submitted"]==info["receipt"]["head"] and
            proof["proof"]=={"status":"verified","premise-count":3,"cancel":[]}
            and ledger[-1]["sealed"] and ledger[-1]["remaining"]==0 and not ledger[-1]["busy"]
            and events[-1]["balance"]==dict(balance,closed=False)
            and rows(path,"attempt.jsonl")[-1]["balance"]==balance, "Missing proof or stale commit")
    grants = [budget(e) for e in events if "grants" in e]
    require(grants[0]==grants[-1]=={"collector":8} and dict(collector=4,**dict.fromkeys(ROLES,1)) in grants
            and all(a["seconds"]<=b["seconds"] for a,b in zip(events,events[1:])), "Grant or clock drift")
    row.update(agent=seconds(result["agent_execution"]),verifier=seconds(result["verifier"]),
               selection="right",patch=info["digest"],receipts=len(receipts),first=requests[0]["seconds"],
               proof=proof["seconds"],pages=0,trial_seconds=[t["elapsed-ns"]/1e9 for t in trials],
               orders=sum(e["elapsed"] for e in get("order")),resumes=sum(e["elapsed"] for e in receipts),
               contexts=sum(e["elapsed"] for e in get("context")))
    return row


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--failed",type=Path)
    parser.add_argument("--replay",type=Path)
    args = parser.parse_args()
    report = {"verified":inspect(args.root)}
    if args.failed:
        report["unverified"] = unsuccessful(args.failed)
    if args.replay:
        project(args.root, report["verified"], args.replay, streams=True,
                programs=dict(allocation=GRANTS,ranking=RANK))
    print(json.dumps(report,indent=2))
