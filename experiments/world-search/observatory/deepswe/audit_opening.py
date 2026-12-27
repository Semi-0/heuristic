"""Reconcile recorded first grants, per-scope identities and disjoint clocks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from opening_control import require, semantic


def read(path):
    return [json.loads(row) for row in path.read_bytes().splitlines()]


def logical(ledger):
    return [{k:v for k,v in row.items() if k!="ms"} for row in ledger]


def audit(home, source):
    events = read(source/"events.jsonl")
    expected = next(e["decision"] for e in events if e["kind"]=="order")
    leases = read(source/"leases.jsonl")[:3]
    counts = [len(e["steps"]) for e in events if e["kind"]=="receipt"][:2]
    digest = sha256((source/"events.jsonl").read_bytes()).hexdigest()
    scopes, tickets, contexts = set(), set(), set()
    start = ["issue","opened","base","solve","split","order","closed"]
    results = {}
    for mode in ("original","parallel","isolated","loading","final"):
        path = home/mode
        log = read(path/"events.jsonl")
        require([e["event"] for e in log]==["begin","ready",*start,"issue","opened","closed",
                *start,"exit","verified"] and log[0]["journal"]==digest,"Wrong opening sequence")
        times = [r["seconds"] for r in log]
        require(0<=times[0] and all(a<b for a,b in zip(times,times[1:])),"Reversed clock")
        trace = path/"model-traces"
        require(not list(trace.rglob("*.gz")) and log[-1]["tickets"]==6 and
                len(log[-1]["contexts"])==2 and set(log[-1]["contexts"])==
                {p.name for p in trace.glob("*/context-*")},"Unexpected model effect or archive")
        usage = (home/(mode+".log")).read_text()
        peak = int(re.search(r"Maximum resident set size \(kbytes\): (\d+)",usage).group(1))
        require("Exit status: 0" in usage,"Launcher failed")
        result = results[mode] = dict(total=times[-2],peak_kib=peak)
        for label,i,end in (("cold",2,8),("abandon",9,11),("reuse",12,18)):
            a = log[i]
            scope = a["scope"]
            require(a["run"]==label==log[end]["run"] and scope not in scopes and
                    (trace/scope).is_dir(),"Scope reused or mislabeled")
            scopes.add(scope)
            dirs = list((trace/scope).glob("context-*"))
            require(len(dirs)==int(label!="abandon"),"Context created without a solve")
            if mode!="original":
                require(log[i+1]["preparation"]["reserved"] is True,"Missing empty interpreter")
            if label=="abandon":
                result[label] = times[end]-times[i]
                continue
            require(dirs[0].name not in contexts,"Shared context")
            contexts.add(dirs[0].name)
            decision = log[i+5]["decision"]
            require(logical([log[i+3]["initial"],*decision["ledger"]])==logical(leases)
                    and semantic(decision)==semantic(expected)
                    and [log[k]["steps"] for k in (i+2,i+4)]==counts,"Different allocation or receipts")
            for k in (i+2,i+4,i+5):
                ticket = log[k]["ticket"]
                require(ticket not in tickets,"Reused ticket")
                tickets.add(ticket)
            setup = log[i+1]["opening"]
            require(set(setup)=={"configure","sample","prepare"} and min(setup.values())>=0 and
                    sum(setup.values())/1e9<=times[i+1]-times[i],"Invalid opening cost")
            measures = dict(zip(start[1:-1],(times[k]-times[k-1] for k in range(i+1,i+6))))
            measures["startup"] = times[i] if label=="cold" else 0
            elapsed = times[i+5] if label=="cold" else times[i+5]-times[i]
            require(abs(elapsed-sum(measures.values()))<1e-8,"Intervals do not sum to elapsed time")
            if mode!="original":
                prepared = decision["preparation"]
                require(prepared["reserved"] and prepared["prepared-ns"]>0 and
                        0<=prepared["startup-ns"]/1e9<=measures["order"],"Missing reserved worker")
            result[label] = dict(elapsed=elapsed,intervals=measures,
                                 preparation=log[i+3]["preparation"],worker=decision.get("preparation"))
    comparison = {}
    for key in ("cold","reuse"):
        before,after = (results[name][key]["elapsed"] for name in ("original","final"))
        comparison[key] = dict(saved=before-after,reduction=1-after/before)
    issued, = expected["issued"]
    require(issued["role"]=="architect","Unexpected first grant")
    grant = dict(grant=issued["role"],idle=expected["idle"],remaining=expected["remaining"])
    return dict(results=results,comparison=comparison,grant=grant,tickets=len(tickets),
                scopes=len(scopes),contexts=len(contexts))


def project(report, destination):
    """Only trusted source and aggregate durations leave the private audit."""
    destination.mkdir(mode=0o700)
    names = {
        "startup":("Interpreter startup","Start the trusted interpreter and load declarations."),
        "opened":("Open portfolio","Lain requests an isolated interpreter while opening the goal."),
        "base":("Base receipt","Replay the recorded clean repository check."),
        "solve":("Counted session","Open a new private archive and initialize the allocation ledger."),
        "split":("Split receipt","Replay the recorded branch layout using fresh continuation tickets."),
        "order":("Architect grant","Both policies granted one architect turn. The control stopped before inference.")}
    source = (Path(__file__).resolve().parents[1]/"meter_limits.lain").read_text()
    for arm,title in (("cold","Cold start"),("reuse","Reused interpreter")):
        before,after = (report["results"][key][arm] for key in ("original","final"))
        base = clock = 0
        rows = []
        for key,(label,detail) in names.items():
            if arm=="reuse" and key=="startup":
                continue
            start,old = round(clock),round(base)
            clock += 1000*after["intervals"][key]
            base += 1000*before["intervals"][key]
            row = dict(type="phase",seq=len(rows),label=label,detail=detail,ms=round(clock),
                       baseline=round(base),duration=round(clock)-start,prior=round(base)-old)
            if not rows:
                row.update(title=title,mode="First grant",note="Recorded receipts · No Docker or model time")
            if key=="opened":
                row["source"] = source
            if key=="order":
                row.update(**report["grant"],library=round(after["worker"]["prepared-ns"]/1e6))
            rows.append(row)
        with (destination/(arm+".jsonl")).open("x") as out:
            for row in rows:
                out.write(json.dumps(row,ensure_ascii=False)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("home",type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    report = audit(args.home,args.source)
    if args.export:
        project(report,args.export)
    print(json.dumps(report,indent=2))
