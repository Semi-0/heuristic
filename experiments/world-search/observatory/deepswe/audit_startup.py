"""Audit fixed repairs and host startup separately from work after the first request."""
import argparse
import json
from pathlib import Path

from alongside_replay import document
from audit_direct import verify as direct
from audit_finished import journal
from audit_open import verify as planned
from audit_turn_setup import measure
from check_grader import require
from observe_pilot import RECEIPTS
from pilot import client, settings
from pilot_metrics import read
from startup_control import DIRECT, OPEN

CASES = dict(single="One command", four="Four commands and notes", source="Lain plan first",
             roster="Four workers", compose="Policy revision", recover="Rejection and backjump")
TIERS = {"standard":4,"first":1}


def host(folder,profile):
    data = read(folder/"host.json")
    require(data["flags"]==dict(TieredCompilation="true",TieredStopAtLevel=str(TIERS[profile]),
                                UseG1GC="true",MaxHeapSize=str(896*1024**2),ActiveProcessorCount="2")
            and isinstance(data["java"],str) and data["java"] and data["compiler-bytes"]>0,
            "Unexpected VM or compiler settings")
    return data["java"],data["compiler-bytes"]


def returns(rows,view):
    """Reconcile complete round trips in raw and redacted histories."""
    expected,shown = {},{}
    end = 0
    for row in rows:
        if row["kind"]!="receipt":
            continue
        elapsed = row["elapsed"]
        require(0<=elapsed<=row["seconds"]-end,"Invalid or overlapping continuation time")
        end = row["seconds"]
        key = row["op"] if row["op"] in RECEIPTS else "other"
        expected.setdefault(key,[]).append(round(elapsed*1_000_000))
    for e in view:
        for key,(n,total,peak) in e.get("resumes",{}).items():
            bucket = shown.setdefault(key,[0,0,0])
            bucket[0] += n
            bucket[1] += total
            bucket[2] = max(bucket[2],peak)
    require(expected and shown=={k:[len(v),sum(v),max(v)] for k,v in expected.items()},
            "Different receipt timings")
    return shown


def sample(root,case,profile,package):
    folder = root/profile/case
    vm = host(folder,profile)
    stats = (direct(folder,case,package,assignments=case=="four") if case in DIRECT
             else planned(folder,case))
    label = CASES[case]+(" · Standard" if profile=="standard" else " · First tier")
    times,arm,work = measure(folder.parent,case,False,stats,label=label)
    rows = journal(folder/"events.jsonl")
    times["returns"] = returns(rows,arm["events"])
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    first = events("model_request")
    require(first[0]["role"]=="architect" and len(first)==stats["calls"] and
            len(events("verified"))==1,"Changed requests or proof")
    # The direct and plan-first readers historically used different definitions of first.
    times.pop("first")
    times.update(worker=first[1]["seconds"], tool=events("launched")[0]["seconds"],
                 reply=events("model_reply")[0]["seconds"], later=times["wall"]-times["author"],
                 receipts=sum(r["elapsed"] for r in events("receipt")))
    require(times["author"] < times["reply"] < min(times["worker"],times["tool"]) and
            max(times["worker"],times["tool"]) < times["proof"] <= times["wall"]
            and 0 <= times["receipts"] < times["proof"], "Inconsistent solve timing")
    return times,arm,(vm,work,(folder/"replies.json").read_bytes(),
                      [(r["role"],r["lease"]) for r in first])


def compare(root,cases=DIRECT+OPEN):
    require(cases and len(cases)==len(set(cases)) and all(case in CASES for case in cases),
            "Invalid control list")
    package=client("ddb")
    require(settings(package)==read(root/"open.json")["settings"],"Different endpoint")
    require(all((root/profile/case/"result.json").is_file() for profile in TIERS for case in cases),
            "Incomplete repair pair")
    results,arms,answers,hosts = {},[],set(),set()
    for case in cases:
        pair = results[case] = {}
        matched = []
        for profile in TIERS:
            times,arm,identity = sample(root,case,profile,package)
            matched.append(identity)
            hosts.add(identity[0])
            answers.add((root/profile/case/"model.patch").read_bytes())
            pair[profile] = times
            arms.append(dict(pair=len(arms)+1,**arm))
        require(matched[0]==matched[1],"Different host, replies, decisions or work")
        pair["saved"] = {k:pair["standard"][k]-pair["first"][k]
                         for k in ("runtime","program","setup","author","tool","policy",
                                   "receipts","later","proof","wall")}
    require(len(answers)==len(hosts)==1,"Mismatched answer or runtime")
    return results,document(arms)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--replay",type=Path)
    args = parser.parse_args()
    summary,html = compare(args.folder)
    if args.replay:
        args.replay.write_text(html)
    print(json.dumps(summary,indent=2))
