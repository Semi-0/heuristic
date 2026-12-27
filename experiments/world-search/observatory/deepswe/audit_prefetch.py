"""Audit paired callback reconstruction with identical past decisions and fresh boards."""
import argparse
import json
from pathlib import Path

from alongside_replay import document
from audit_evolving import recording
from audit_finished import journal
from check_grader import require


def measure(path, delay, early):
    stats, arm = recording(path, "repair")
    rows = journal(path/"events.jsonl")
    orders = [e for e in rows if e["kind"] == "order"]
    decisions = [e["decision"] for e in orders]
    require(len(orders) == 13 and [i for i,d in enumerate(decisions) if "renewed" in d] == [7]
            and decisions[7]["renewed"] is True and bool(decisions[7].get("restoring")) == early
            and [i for i,d in enumerate(decisions) if "restoring" in d] == ([7] if early else []),
            "Wrong reservation")
    require([i for i,d in enumerate(decisions) if "preparation" in d] == [0,8]
            and decisions[0]["preparation"]["reserved"] is True
            and not any(k.startswith("restore") for k in decisions[0]["preparation"])
            and stats["cold"] == [(8, orders[8]["elapsed"])], "Changed evaluator lifetime")
    grant, wake = orders[7:9]
    call, = [e for e in rows if e["kind"]=="model_request" and
             e["lease"]==decisions[7]["issued"][0]["request"]]
    reply, = [e for e in rows if e["kind"]=="model_reply" and e["request"]==call["id"]]
    lag = reply["seconds"] - call["seconds"]
    start = wake["seconds"] - wake["elapsed"]
    require(grant["seconds"] <= call["seconds"] < reply["seconds"] <= start
            and delay <= lag < delay+9 and call["role"]=="tool", "Wrong reply interval")
    prep = decisions[8]["preparation"]
    phases = decisions[8]["phases-ns"]
    require(prep["reserved"] is True and (("restore-ns" in prep) == early) and
            (("restore-wait-ns" in prep) == early), "Missing preparation measurement")
    work = {k:phases[k]/1e9 for k in ("world","bindings","source","result")}
    build = prep.get("restore-ns",0)/1e9
    wait = prep.get("restore-wait-ns",0)/1e9
    startup = prep["startup-ns"]/1e9
    gap = start-grant["seconds"]
    other = wake["elapsed"]-sum(work.values())-wait-startup
    require(min(*work.values(), wait, build, startup, other) >= 0
            and (not early or 0 < build <= gap+startup+wait+grant["elapsed"]),
            "Unreconciled preparation cost")
    schedule = [[d.get(k) for k in ("offer","issued","cancel","remaining","agenda","retained",
                                    "brief","resample","restart","reused")] for d in decisions]
    events = arm["events"]
    projected = [(i,e) for i,e in enumerate(events) if e["k"]=="order"]
    a,b = projected[7][0], projected[8][0]
    require(b+1==stats["event"] and events[b].get("restoredFrom")== (a if early else None)
            and events[a].get("restoring",False)==early, "Wrong restoration link")
    stats.update(gap=gap, reply=lag, startup=startup, restore=build, wait=wait, other=other,
                 callback=phases["extend"]/1e9, **work)
    return schedule, stats, arm


def compare(root):
    results, arms, schedules, patches = {}, [], [], set()
    for group, delay in (("prompt",0),("partial",9),("delayed",18)):
        for early in (False,True):
            case = group + ("-restore" if early else "-library")
            path = root/case/"repair"
            schedule, result, arm = measure(path, delay, early)
            label = (f"{delay} s delay" if delay else "Prompt reply") + (" · Reconstruct" if early else " · Library")
            patches.add((path/"model.patch").read_bytes())
            schedules.append(schedule)
            results[case] = result
            arms.append(dict(arm,pair=len(arms)+1,label=label))
    require(len(patches)==1 and all(s==schedules[0] for s in schedules), "Changed work")
    return results, document(arms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    summary, page = compare(args.folder)
    if args.replay:
        args.replay.write_text(page)
    print(json.dumps(summary, indent=2))
