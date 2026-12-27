"""Cross-check the synthetic Harbor grades, private receipts and projected replay."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from audit_race import audit, budget, seconds
from audit_meter import LIMITS, reconcile_meter, require, rows, trace_packets
from fixture import PROMPT, COMMANDS

HERE = Path(__file__).parent
ROLES = ["left","right","tool","late"]


def tickets(events):
    pending, started, seen = {}, {}, set()
    steps, replies, stops = [], [], []
    for e in events:
        k, role = e["kind"],e["role"]
        if k=="opening":
            pending = dict(e["pending"])
        elif k=="effect":
            t = e["ticket"]
            require(pending[role]==t and t not in seen and role not in started, "Stale request")
            started[role] = (t,e["instruction"]["op"])
            seen.add(t)
        elif k in ("receipt","withdraw"):
            require(started.pop(role)==(e["ticket"],e["op"]), "Unexpected effect or ticket")
            if k=="withdraw":
                require(role not in pending, "Spurious withdrawal")
                stops.append(role)
                continue
            replies.append(e)
            steps.extend(e["steps"])
            after = dict(e["pending"])
            del pending[role]
            if e["op"]=="check" and e["value"] is True:
                require(set(pending)=={"tool","inference"} and list(after)==[role], "Missing cut")
            else:
                require(all(after.get(r)==t for r,t in pending.items()), "Lost sibling continuation")
            pending = after
    require(not pending and not started and sorted(stops)==["inference","tool"]
            and [r["op"] for r in replies]==
            "base split order arrival order arrival arrival execute check refuted order arrival execute pruned arrival execute check retain publish".split()
            and [r["value"] for r in replies if r["op"]=="order"]==[1,4,1]
            and [r["value"] for r in replies if r["op"]=="check"]==[False,True]
            and steps[-1]["op"]=="verify" and max(s.get("parked",0) for s in steps)==2
            and [s["step"] for s in steps]==list(range(steps[0]["step"],steps[-1]["step"]+1)),
            "Missing proof, overlap or termination")
    return replies


def inspect(root, info, wire, balance, winner):
    log = rows(root,"events.jsonl")
    def of(kind):
        return [e for e in log if e["kind"]==kind]
    require(all(a["seconds"]<=b["seconds"] for a,b in zip(log,log[1:])), "Journal clock")
    replies = tickets(log)
    peer = "right" if winner=="left" else "left"
    bad, = info["refused"]
    good = info["digest"]
    jump, = of("backjump")
    pruned, = of("pruned")
    first,last = of("checked")
    pub, = of("promoted")
    require(info["selection"]==winner and bad!=good and info["revisions"]==1 and
            info["calls"]==6 and info["remaining"]==0 and
            [(e["role"],e["digest"]) for e in of("snapshot")]==[(winner,bad),(peer,bad),(winner,good)]
            and [e["value"] for e in replies if e["op"]=="execute"]==[bad,bad,good]
            and jump["supports"]==1 and jump["role"]==first["role"]==last["role"]==pub["role"]==winner
            and pruned["role"]==peer and pruned["digest"]==jump["digest"]==first["digest"]==bad
            and last["digest"]==pub["digest"]==good and pub["submitted"]==info["receipt"]["head"]
            and not first["passed"] and last["passed"], "Wrong duplicate, backjump or commitment")

    packets, contexts, requests = trace_packets(root,wire,log)
    turns = [packets[r["id"]] for r in requests]
    orders = of("order")
    require([r["role"] for r in requests]==["architect",*ROLES,winner] and
            [r["request"] for o in orders for r in o["decision"]["issued"]]==[r["lease"] for r in requests]
            and turns[0][1]==orders[1]["source"]==(HERE/"resource_grants.lain").read_text()
            and "replaces the active policy" in turns[0][0][0]["content"] and
            orders[2]["source"] is None and orders[2]["decision"]["reused"]
            and all(ms[0]["content"].strip()==PROMPT and ms[1]["content"]==r["role"]
                    for (ms,_),r in zip(turns[1:],requests[1:]))
            and turns[-1][0][-1]==dict(role="user",content="Public check rejected committed patch "+bad)
            and turns[4][1]=="obsolete" and json.loads(turns[-1][1])==dict(command=COMMANDS["good"])
            and [e["role"] for e in of("model_reply")]==["architect","tool",winner,peer,winner]
            and jump["seconds"]<requests[-1]["seconds"]<pruned["seconds"]<of("model_reply")[-1]["seconds"],
            "Missing revision, repair feedback or wrong reply")

    ledger = rows(root,"leases.jsonl")
    proof,late = ledger[-2:]
    verified, = of("verified")
    retired, = of("retired")
    held = of("balance")[0]["balance"]
    plans = [e for e in ledger if e["action"]=="scheduled"]
    def cost(i):
        return contexts[requests[i]["id"]]["tokens"]
    require([r["seq"] for r in ledger]==list(range(14)) and
            all(r["capacity"]==4 for r in ledger) and
            [p["issued"] for p in plans]==[[[2,"W1"]],[[5,"W2"],[5,"W3"],[5,"W4"],[5,"W5"]],
                                          [[9,"W2" if winner=="left" else "W3"]]]
            and [proof["action"],late["action"]]==["verified","retired"]
            and proof["sealed"] and late["sealed"] and proof["premise-count"]==3
            and proof["busy"]==proof["cancel"]==[late["receipt"]]==[[5,"W5"]] and not late["busy"]
            and verified["proof"]=={"status":"verified","premise-count":3,"cancel":[[5,"late"]]}
            and held["held"]==cost(4)+LIMITS.output and held["active"]==1
            and retired["request"]==requests[4]["id"] and retired["seconds"]>verified["seconds"]
            and held["used"]+cost(4)+40==balance["used"]
            and log[-1]["kind"]=="settled" and log[-1]["balance"]==dict(balance,closed=False),
            "Late inference or missing proof")
    i = ROLES.index(winner)+1
    j = ROLES.index(peer)+1
    for p,o,spent,locked,calls in zip(plans,orders,[0,cost(0)+40,cost(0)+cost(3)+cost(i)+120],
            [0,0,cost(j)+cost(4)+2*LIMITS.output],[6,5,1],strict=True):
        signals = {"tokens-free":LIMITS.tokens-spent-locked,"tokens-held":locked,
                   "tokens-spent":spent,"calls-free":calls}
        require(p["signals"]==signals and all(o["observations"][k]==v for k,v in signals.items()),
                "Stale balance")
    shares = [budget(e) for e in log if "grants" in e]
    slow, = [e for e in of("release-requested") if e["busy"]]
    gone, = [e for e in of("released") if e["role"]=="tool"]
    require(shares[0]==shares[-1]=={"collector":8} and shares[5]==dict(collector=4,**dict.fromkeys(ROLES,1))
            and shares[-3]=={"collector":4,winner:4} and slow["role"]=="tool"
            and [(e["role"],e["exit"]) for e in of("arrived")]==[(winner,0),(peer,0),(winner,0),("tool",137)]
            and of("launched")[0]["role"]=="tool" and last["seconds"]<slow["seconds"]<gone["seconds"]<pub["seconds"],
            "Invalid resource transfer")
    return dict(first_request=requests[0]["seconds"],orders=sum(e["elapsed"] for e in orders),
                contexts=sum(e["elapsed"] for e in of("context")),resumes=sum(e["elapsed"] for e in replies),
                backjump=jump["seconds"],repair=requests[-1]["seconds"],pruned=pruned["seconds"],
                accepted=last["seconds"],stop=gone["seconds"]-slow["seconds"],promoted=pub["seconds"],
                verified=verified["seconds"],late=retired["seconds"],held=held["held"])


def summarize(left,right,acp):
    tasks, patches, cases = set(),set(),{}
    for label,root in (("left",left),("right",right),("acp",acp)):
        name = "autolith" if label=="acp" else "race"
        trial = root/(root.name+"-"+name)
        info = audit(trial)
        stored = json.loads((root/(name+".json")).read_bytes())
        result = json.loads((trial/"result.json").read_bytes())
        require(info==dict(stored,wall=None) and info["case"]==name and info["passed"] and
                stored["wall"]>=seconds(result)>0,"Grade or clock drift")
        tasks.add(result["task_checksum"])
        patches.add(info["digest"])
        private = root/"combined"
        # ACP's gateway wraps the whole trial. Its close follows Harbor's wall clock.
        end = rows(private,"meter.jsonl")[-1]["seconds"] if label=="acp" else stored["wall"]
        require(stored["wall"]<=end<=120, "Missing meter window")
        row,balance,wire = reconcile_meter(private,"acp" if label=="acp" else "ddb",
                                           2 if label=="acp" else 6,end)
        finish = datetime.fromisoformat(result["agent_execution"]["finished_at"])
        verify = datetime.fromisoformat(result["verifier"]["started_at"])
        row.update(wall=stored["wall"],agent=seconds(result["agent_execution"]),
                   verifier=seconds(result["verifier"]),handoff_gap=(verify-finish).total_seconds(),
                   setup=sum(seconds(result[k]) for k in ["environment_setup","agent_setup"]))
        if label=="acp":
            require([budget(e) for e in info["resources"]]==[{"collector":8}]*2 and
                    [v["status"] for k,v in info["acp"] if k=="acp-tool"]==["in_progress","completed"]
                    and any(k=="acp-end" and v["method"]=="session/prompt" and v["stop"]=="end_turn"
                            for k,v in info["acp"]),"Incomplete ACP")
        else:
            row.update(inspect(private,info,wire,balance,label))
        cases[label] = row
    require(len(tasks)==len(patches)==1,"Mismatched tasks or committed diffs")
    return dict(task=tasks.pop(),patch=patches.pop(),cases=cases)


def project(root, label, clock, output):
    """Only allow the known fixture labels, measurements and checked-in Lain."""
    data = []
    for event in rows(root/"combined","events.jsonl"):
        kind, role = event["kind"],event["role"]
        if kind not in {"resize","runtime","opened","order","model_request","launched","arrived",
                        "checked","backjump","pruned","release-requested","released","promoted",
                        "verified","retired","settled"}:
            continue
        require(role in ROLES+["goal","architect","collector"], "Unexpected role")
        row = dict(seq=len(data),ms=round(event["seconds"]*1000),type="workspace",role=role,action=kind)
        if not data:
            row.update(title=label,mode="Scripted",roles=ROLES)
        if "grants" in event:
            row["units"] = budget(event)
            require(set(row["units"])<=set(ROLES+["collector"]), "Unexpected grant")
        if kind=="order":
            decision = event["decision"]
            row.update(granted=len(decision["issued"]),held=int(event["observations"]["tokens-held"]),
                       cost=round(event["elapsed"]*1000))
            if role=="architect":
                row["source"] = (HERE/"resource_grants.lain").read_text()
        if kind=="checked":
            row["pass"] = bool(event["passed"])
            if row["pass"]:
                row["selected"] = role
        if kind=="arrived":
            row["exit"] = int(event["exit"])
        if kind=="release-requested":
            row["busy"] = bool(event["busy"])
        if kind=="verified":
            row.update(premises=3,held=int(clock["held"]))
        if kind=="settled":
            row.update(grade=1,wall=round(clock["wall"]*1000),verifier=round(clock["verifier"]*1000))
        data.append(row)
    with output.open("x") as sink:
        for item in data:
            sink.write(json.dumps(item)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("left","right","acp"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--replay",type=Path)
    opt = parser.parse_args()
    result = summarize(opt.left,opt.right,opt.acp)
    if opt.replay:
        opt.replay.mkdir(mode=0o700)
        project(opt.left,"Original",result["cases"]["left"],opt.replay/"2-workspace.jsonl")
        project(opt.right,"Swapped",result["cases"]["right"],opt.replay/"1-workspace.jsonl")
    print(json.dumps(result,indent=2))
