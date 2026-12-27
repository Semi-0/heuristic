"""Audit the recorded single-worker sessions. No inference, commands or retries."""
import argparse
import json
from pathlib import Path
from statistics import mean, median

from audit_worker import History, calls, check_supply, load, rows, trial
from command_control import ARMS, LIMIT, PLAN, goal, q, require, script


def session(path,i,arm,result,charges):
    stats,get = trial(path,i,arm,result,charges,limits=LIMIT,plan=PLAN,team=["tool"],
                      goal=goal,replies=script)
    require(not list(path.glob("*.gate.json")) and not get("model_request","right")
            and len(get("model_request","architect"))==1
            and stats["grants"]==stats["calls"]+1, "Unexpected peer, gate or grant")
    turns = stats["turns"]
    shortcuts = {"inspect+submit","share+submit"}
    enabled = arm=="optional"
    uses = attempted = 0
    outputs = get("output","tool")
    checks = get("checked","tool")
    intents = [e for e in get("effect","tool") if e["instruction"]["op"]=="intent"]
    for n,(request,effect,turn) in enumerate(zip(get("model_request","tool"),intents,turns,strict=True)):
        choices = shortcuts.intersection(effect["instruction"]["choices"])
        header = json.loads(load(path/(request["id"]+".json"))[2]["content"])
        require(choices==(shortcuts if enabled else set()) and
                all((name in header["guide"])==enabled for name in shortcuts) and
                header["policy"]==PLAN and header["experiment"]["brief"]["catalog"]==["worker","exit"]
                and header["remaining"]==LIMIT.calls-2-n, "Unexpected offer or budget")
        recent = {item["id"]:item for item in header.get("history",{}).get("recent",[])}
        for e in outputs:
            if e["seconds"] < request["seconds"]:
                require(e["ref"] in turn["feedback"] and recent[e["ref"]]["worker"]=="tool"
                        and recent[e["ref"]]["exit"]==e["exit"], "Missing worker feedback")
        if turn["action"] not in shortcuts:
            continue
        uses += 1
        require(enabled, "Continuation used without an offer")
        end = intents[n+1]["seconds"] if n+1<len(intents) else result["wall"]
        def during(e):
            return effect["seconds"]<e["seconds"]<=end
        out, = filter(during,outputs)
        invoked = [r for r in get("effect","tool") if during(r)
                   and r["instruction"]["op"]=="snapshot"]
        require(len(invoked)==int(out["exit"]==0), "Exit guard violated")
        if invoked:
            attempted += 1
            require(out["seconds"]<invoked[0]["seconds"] and
                    not any(out["seconds"]<r["seconds"]<invoked[0]["seconds"]
                            for r in get("model_request")), "Unexpected model call before check")
    first = outputs[0]["seconds"] if outputs else None
    verified = [c["seconds"] for c in checks if c["passed"]]
    require(len(verified)==int(result["verified"]),"Pass and proof disagree")
    return dict(stats,uses=uses,attempts=attempted,
                checked=len(checks),firstOutput=first,
                toPass=verified[0]-first if verified and first is not None else None,
                truncated=sum(t["finish"]=="length" for t in turns))


def audit(root):
    terminal = load(root/"terminal.json")
    require(len(terminal)==len(q.CASES)==5,"Missing trials")
    charges,pairs = {},[]
    for i,rec in enumerate(terminal):
        require(tuple(rec)==(ARMS if i%2==0 else ARMS[::-1]),"Incorrect trial order")
        pairs.append({arm:session(root/str(i+1)/arm,i,arm,rec[arm],charges) for arm in rec})
    check_supply(root,charges,owners=2*len(pairs),limits=LIMIT)
    match = [pair for pair in pairs if all(a["verified"] for a in pair.values())]
    totals = {arm:{k:sum(p[arm][k] for p in pairs)
                   for k in ("verified","uses","attempts","calls","grants","tokens","reasoning",
                             "feedback","backjumps","truncated","checked")}
              for arm in ARMS}
    metrics = {}
    if match:
        for k in ("proof","wall","model","allocation","projection","toPass","calls"):
            delta = [p["ordinary"][k]-p["optional"][k] for p in match]
            metrics[k] = dict(ordinary=mean(p["ordinary"][k] for p in match),
                              optional=mean(p["optional"][k] for p in match),
                              meanSaved=mean(delta),medianSaved=median(delta),wins=sum(d>0 for d in delta))
    return dict(pairs=pairs,totals=totals,matched=len(match),
                adopted=sum(bool(p["optional"]["uses"]) for p in pairs),success=metrics)


def interrupted(root):
    """Reconcile the December 26 disconnect without inferring the last call."""
    status = load(root.parent/"watchdog.json")
    require(status["finished"] and status["exit"]==120 and not status["interrupted"]
            and not status["signals"] and not (root/"terminal.json").exists()
            and {p.name for p in root.iterdir() if p.name.isdigit()}=={"1","2"},
            "Not the recorded stop")
    charges,records = {},[]
    for i,arm in ((0,"ordinary"),(0,"optional"),(1,"optional")):
        path = root/str(i+1)/arm
        records.append(session(path,i,arm,load(path/"result.json"),charges))
    path = root/"2"/"ordinary"
    h = History(path)
    events = list(h.events.values())
    def get(kind,role=None):
        return [r for r in events if r["kind"]==kind and (role is None or r["role"]==role)]
    turns,wall = calls(path,get,charges,1,h.memory,LIMIT,goal)
    require(len(turns)==2 and all(t["finish"]=="length" and t["action"]=="invalid"
            and t["completion"]==t["reasoning"]==LIMIT.output for t in turns)
            and not (path/"result.json").exists() and not (path/"model.patch").exists()
            and not any(get(k) for k in ("verified","unverified","launched","checked","promoted"))
            and load(path/"replies.json")==script(1,"ordinary",None)
            and get("order")[1]["source"]==PLAN, "Unexpected partial outcome")
    require(all("inspect+submit" not in json.loads(load(path/(r["id"]+".json"))[2]["content"])["guide"]
                for r in get("model_request","tool")), "Unexpected available action")
    orders = [r["decision"] for r in get("order")]
    issued = [k["request"] for d in orders for k in d["issued"]]
    leases = rows(path,"leases.jsonl")
    keys = [k for e in leases for k in e["issued"]]
    require(issued==[[2,"architect"],[5,"tool"],[8,"tool"],[11,"tool"]]
            and issued[:-1]==[e["lease"] for e in get("model_request")]
            and [k[0] for k in keys]==[k[0] for k in issued]
            and keys[:-1]==[e["receipt"] for e in leases if e["action"]=="accepted"]
            and keys[-1:]==leases[-1]["busy"] and leases[-1]["idle"]==3
            and events[-2]["kind"]=="effect" and events[-2]["instruction"]["op"]=="order"
            and events[-1]["kind"]=="order" and events[-1]["seconds"]<=wall
            and {e["ticket"] for e in get("effect")}-{e["ticket"] for e in get("receipt")}==
                {events[-2]["ticket"]},"Unaccounted order")
    check_supply(root,charges,owners=4,limits=LIMIT)
    records.append(dict(case=2,arm="ordinary",interrupted=True,verified=None,proof=None,
                        grants=len(issued),pending=issued[-1],turns=turns,calls=len(turns),
                        tokens=sum(t["prompt"]+t["completion"] for t in turns),
                        model=sum(t["held"] for t in turns),wall=wall,backjumps=0,uses=0,attempts=0))
    return dict(status="interrupted",pairs=1,calls=len(charges),records=records)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--interrupted",action="store_true")
    args = parser.parse_args()
    print(json.dumps((interrupted if args.interrupted else audit)(args.folder.resolve()),indent=2))
