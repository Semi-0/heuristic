"""Reconcile clock samples with raw events, lease receipts and the packets workers saw."""
import argparse
import json
from pathlib import Path
from statistics import median

from audit_finished import journal
from audit_timer import replay_cases, verify_script
from check_grader import require
from pilot_metrics import read
from swe.bridge_session import ActivityClock
from time_control import CHECK_MS, PROGRAM, budget, script

LABELS = {
    "early": "90 s · Prompt reply",
    "model-long": "300 s · Delayed model",
    "tool-long": "300 s · Delayed tool",
    "model-short": "90 s · Delayed model",
    "tool-short": "90 s · Delayed tool",
}


def verify(path, case):
    mode = "early" if case == "early" else "keep" if case.endswith("-long") else "expand"
    tool = case.startswith("tool-")
    rows, result = verify_script(path, mode, tools=tool, source=PROGRAM, script=script(case),
                                 helper="tool" if tool else "right", alarm_ms=CHECK_MS)
    roles = ("left","right","tool","late")
    snapshots, pending = {}, {}
    last = {r:{} for r in roles}
    for i, e in enumerate(rows):
        role, kind = e["role"], e["kind"]
        at = int(e["seconds"]*1000)
        if kind == "order":
            obs = e["decision"]["observations"]
            clock = obs["clock"]
            now = clock["elapsed-ms"]
            require(type(now) is int and int(rows[i-1]["seconds"]*1000) <= now
                    <= int((e["seconds"]-e["elapsed"])*1000)+1, "Clock outside decision boundary")
            workers = {r:dict(t) for r,t in last.items()}
            for (r,service),(start,_) in pending.items():
                workers[r][service+"-ms"] = now-start
            expected = {"elapsed-ms":now, "remaining-ms":budget(case)*1000-now, "workers":workers}
            require(clock == expected == e["observations"]["clock"], "Stale or invented timing")
            snapshots[obs["turn"]] = clock
        elif kind == "model_request":
            packet = json.loads(read(path/(e["id"]+".json"))[2]["content"])
            board = packet.get("board",packet)
            require(board["clock"] == snapshots[e["lease"][0]] and "plan:time" in board["guide"],
                    "Worker did not receive the decision snapshot")
        if role not in roles:
            continue
        if kind in ("model_request","launched"):
            key = role, "tool" if kind=="launched" else "model"
            require(key not in pending, "Overlapping requests for one worker")
            pending[key] = at, e["id"]
        elif kind in ("model_reply","retired","arrived"):
            service = "tool" if kind=="arrived" else "model"
            start, uid = pending.pop((role,service))
            require(service == "tool" or e["request"] == uid, "Wrong release")
            last[role]["last-"+service+"-ms"] = at-start
    require(not pending, "Unsettled request")
    view = list(snapshots.values())[2]
    left = view["workers"]["left"]
    if case == "early":
        require(set(left)=={"last-model-ms","last-tool-ms"}, "Missing settled durations")
    else:
        require((view["remaining-ms"] < 120000) == (mode == "expand")
                and (left.get("tool-ms",0)>500 if tool else left.get("model-ms",0)>1000),
                "Unexpected budget or service")
    result.update(view=view, winner=next(r["role"] for r in rows if r["kind"]=="promoted"))
    return rows, result


def historical(root):
    """What durations would have been visible? Never supply a synthetic SCC reply."""
    terminal, balance = read(root/"terminal.json"), read(root/"balance.json")
    rows = journal(root/"task/events.jsonl")
    meter = journal(root/"meter.jsonl")
    limit = int(1000*read(root/"task/opened.json")["seconds"])
    stop, = [e for e in meter if e["event"]=="cancel"]
    end, = [e for e in meter if e["event"]=="settle" and e["id"]==stop["id"]]
    require(terminal["status"]=="interrupted" and terminal["reason"]=="KeyboardInterrupt"
            and end["cancelled"] and end["seconds"]>stop["seconds"] and balance["closed"]
            and balance["calls"]==36 and balance["held"]==balance["active"]==balance["unresolved"]==0,
            "SCC cancellation or balance changed")
    samples, starts, clock = {"model":[], "tool":[]}, {}, ActivityClock()
    for e in rows:
        kind, at = e["kind"], int(e["seconds"]*1000)
        clock.observe(e)
        if e["role"]!="left":
            continue
        if kind in ("model_request","launched"):
            starts["model" if kind=="model_request" else "tool"] = at, e["id"]
        elif kind in ("model_reply","arrived"):
            service = "model" if kind=="model_reply" else "tool"
            first, uid = starts.pop(service)
            value = clock.snapshot(["left"],at,limit)["workers"]["left"]["last-"+service+"-ms"]
            require(value==at-first and (service=="tool" or uid==e["request"]), "Duration mismatch")
            samples[service].append(value)
    require([len(v) for v in samples.values()]==[34,29] and list(starts)==["model"]
            and all("clock" not in e["observations"] for e in rows if e["kind"]=="order"),
            "Unexpected SCC history")
    def stats(values):
        return dict(n=len(values),median_ms=median(values),max_ms=max(values),
                    over_30s=sum(v>30000 for v in values))
    return dict(model=stats(samples["model"]),tool=stats(samples["tool"]),
                pending_at_interrupt=clock.snapshot(["left"],at,limit)["workers"]["left"]["model-ms"],
                drain=end["seconds"]-stop["seconds"], wall=terminal["wall"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--scc", type=Path)
    args = parser.parse_args()
    summary, page = replay_cases(args.folder, LABELS, verify)
    if args.scc:
        summary["scc"] = historical(args.scc)
    if args.replay:
        args.replay.write_text(page)
    print(json.dumps(summary, indent=2))
