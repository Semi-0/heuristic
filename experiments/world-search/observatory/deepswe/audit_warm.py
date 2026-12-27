"""Reconcile two reversed interpreter orders. No runtime, Docker or provider calls."""
import argparse
import json
from pathlib import Path
import re
from statistics import geometric_mean

from audit_meter import read
from audit_retained import (inspect_ddb, startup, check_ddb, GOAL, TOKENS, OFFSET, verifier,
                            require, project, rows, absent, STORED, TOTAL)


def record(root, fresh, other, seen):
    target = (root/"target").read_text()
    require(target!=other and (root/"sample/instruction.md").read_text()==GOAL and
            (root/"sample/tests/test.sh").read_text()==verifier(target),"Changed fixture")
    task,digest,stats = inspect_ddb(root,1,tokens=TOKENS,offset=OFFSET,
        check_inputs=lambda *args:check_ddb(target,*args))
    private = root/"combined"
    events = rows(private,"events.jsonl")
    def select(kind):
        return [e for e in events if e["kind"]==kind]
    lease, = select("lease")
    runtime, = select("runtime")
    opening, = select("opening")
    trace = private/"model-traces"
    owner = root.parent/"owner/model-traces"
    scope = lease["scope"]
    require(re.fullmatch("[0-9a-f]{32}",scope) and trace.is_symlink() and
            trace.resolve(strict=True)==owner.resolve()/scope and
            runtime["seconds"]<=lease["seconds"]<=opening["seconds"],"Wrong owner or lease")
    folders = list(trace.iterdir())
    ctx, = [d for d in folders if d.name.startswith("context-")]
    process, = [d for d in folders if d!=ctx]
    packets = sorted(process.iterdir())
    require(ctx.is_dir() and len(packets)==12 and not ctx.is_symlink() and not process.is_symlink()
            and all(p.suffix==".gz" for p in packets),"Unexpected private trace layout")
    for p in packets:
        absent(read(p),other)
    absent(events,other)
    absent(rows(private,"leases.jsonl"),other)
    wire = rows(private,"wire.jsonl")
    containers = {cid for e in events for cid in e.get("containers",{}).values()}
    trial = root/(root.name+"-race")
    verifier_id = (trial/"verifier/container").read_text().strip()
    require(len(containers)==5 and all(not cid.startswith(verifier_id) for cid in containers),
            "Wrong fixture containers")
    for label,values in {
            "scopes":{scope},"contexts":{ctx.name},"containers":{cid[:12] for cid in containers}|{verifier_id},
            "tickets":{e["ticket"] for e in select("effect")},"events":{e["id"] for e in events},
            "calls":{e["id"] for e in wire}}.items():
        history = seen.setdefault(label,set())
        require(history.isdisjoint(values),f"Reused {label}")
        history.update(values)
    ledger = rows(private,"leases.jsonl")
    require(ledger[0]["remaining"]==6 and ledger[0]["idle"]==4 and not ledger[0]["busy"] and
            select("order")[0]["observations"]["tokens-free"]==TOKENS and
            stats["kept"]+STORED==stats["total_bytes"]==TOTAL, "Earlier commitments survived")
    phases = startup(private,fresh=fresh)
    inner = {k:v/1e9 for k,v in lease["opening"].items()}
    require(sum(inner.values())<=phases["opening"] and min(inner.values())>=0 and
            abs(sum(phases.values())-stats["first"])<1e-6 and 0<=runtime["elapsed"]<=phases["runtime"]
            and phases["model_request"]>=select("order")[0]["elapsed"],"Overlapping time claims")
    require(stats["first"]<stats["proof"]<=stats["agent"]<stats["wall"],"Invalid agent times")
    stats.update(startup=phases,opening=inner,fresh=fresh,allocation=select("order")[0]["elapsed"],
                 stored=STORED,resident=stats["kept"],kept=TOTAL)
    execution = [(e["role"],e["op"],e["value"],e["steps"]) for e in select("receipt")]
    match = dict(target=target,task=task,patch=digest,receipts=execution,
                 packets=sorted(w["digest"] for w in wire))
    return stats,match,process.name


def export(root, stats, path):
    project(root,stats,path,streams=True)
    history = rows(path.parent,path.name)
    ready, = [e for e in history if e["action"]=="runtime"]
    ready["fresh"] = stats["fresh"]
    prompt, = [e for e in history if e["action"]=="context" and e["role"]=="architect"]
    prompt["startup"] = {k:round(value*1000) for k,value in stats["startup"].items()}
    prompt["first"] = round(stats["first"]*1000)
    with path.open("w") as out:
        for item in history:
            out.write(json.dumps(item)+"\n")


def audit(root, destination=None):
    clock = rows(root,"run.jsonl")
    require(len(clock)==12 and all(a["seconds"]<=b["seconds"] for a,b in zip(clock,clock[1:])),
            "Incomplete or reversed group clock")
    seen, pairs, processes, arms, shutdown, paths = {},{},{},{},[],{}
    for group,order in enumerate((("first","second"),("second","first"))):
        home = root/f"group-{group}"
        targets = {name:(home/name/"target").read_text() for name in order}
        start,a,b,c,d,finish = clock[group*6:group*6+6]
        require([(r["action"],r["group"],r.get("name")) for r in (start,a,b,c,d,finish)]==
                [("open",group,None),("begin",group,order[0]),("end",group,order[0]),
                 ("begin",group,order[1]),("end",group,order[1]),("close",group,None)],
                "Unexpected execution order")
        for fresh,name,begin,end in [(True,order[0],a,b),(False,order[1],c,d)]:
            label = name+("-cold" if fresh else "-warm")
            other, = [value for task,value in targets.items() if task!=name]
            stats,match,process = record(home/name,fresh,other,seen)
            require(processes.setdefault(group,process)==process,"Interpreter changed within a group")
            require(pairs.setdefault(name,match)==match,"Unmatched input, provider packet, steps or patch")
            require(stats["wall"]<=end["seconds"]-begin["seconds"],"Trial exceeds enclosing clock")
            arms[label] = stats
            paths[label] = home/name
        require(len(list((home/"owner/model-traces").iterdir()))==2,"Unexpected extra scope")
        shutdown.append(finish["seconds"]-d["seconds"])
    require(len(set(processes.values()))==2 and all(pairs["first"][k]!=pairs["second"][k]
            for k in ("task","target","patch")),"Unmatched isolation controls")
    ratios = [arms[n+"-cold"]["wall"]/arms[n+"-warm"]["wall"] for n in pairs]
    if destination:
        destination.mkdir(mode=0o700,parents=True,exist_ok=True)
        for label,path in paths.items():
            export(path,arms[label],destination/(label+".jsonl"))
    return dict(arms=arms,elapsed=clock[-1]["seconds"],close=shutdown,
                counts={k:len(v) for k,v in seen.items()},ratio=geometric_mean(ratios),
                reduction=1-sum(r["wall"] for r in arms.values() if not r["fresh"])/
                            sum(r["wall"] for r in arms.values() if r["fresh"]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--replay",type=Path)
    opt = parser.parse_args()
    print(json.dumps(audit(opt.root,opt.replay),indent=2))
