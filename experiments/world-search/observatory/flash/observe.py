"""Append a read-only Flash view to an archived SWE Observatory export."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile
import time

HERE = Path(__file__).resolve().parent
PORTS = {"aplenty": ["syntax", "route", "volume", "integration"],
         "snailfish": ["syntax", "addition", "magnitude", "integration"],
         "almanac": ["syntax", "point", "ranges", "integration"]}
WORKERS = ("construct", "integrate", "examples", "boundaries", "reference",
           "invariants", "represent", "validate")
KINDS = {"admitted", "assignment", "runtime", "seek", "reproduce", "resume", "model_request",
         "model_response", "command", "observation", "policy", "check", "receipt",
         "feedback", "backjump", "known", "ready", "selection", "closed",
         "order", "verified", "retired", "compaction"}


def read(path):
    return json.loads(path.read_text())


def bounded(v, limit=1_000_000):
    if type(v) is not int or not 0 <= v <= limit:
        raise ValueError("Unexpected count")
    return v


def seconds(t):
    if type(t) not in (int, float) or not math.isfinite(t) or t < 0:
        raise ValueError("Unexpected timestamp")
    return round(t, 3)


def event(e, ports):
    # Positive field list only. Even a failed observation can contain source,
    # input examples, a traceback or a command, all of which stay private.
    k, actor = e["kind"], e["role"]
    if k not in KINDS or actor not in (*WORKERS, "architect", "goal"):
        raise ValueError("Unexpected project event")
    row = dict(t=seconds(e["seconds"]), k=k, a=actor)
    if k == "order":
        decision = e["decision"]
        if decision["status"] not in ("scheduled", "invalid", "consume", "exhausted"):
            raise ValueError("Unexpected allocation decision")
        allowed = (*WORKERS, "architect")
        def roles(names):
            return [allowed[allowed.index(n)] for n in names]
        row.update(status=decision["status"], elapsed=seconds(e["elapsed"]),
                   grants=roles([grant["role"] for grant in decision.get("issued", [])]),
                   team=roles(decision.get("offer", {}).get("team", [])),
                   withdraw=roles([lease[1] for lease in decision.get("cancel", [])]))
        if decision["status"] == "scheduled":
            row.update(idle=bounded(decision["idle"], 8), remaining=bounded(decision["remaining"]))
    elif k == "observation":
        row.update(changed=e["changed"] is True, ok=e["exit"] == 0)
    elif k == "policy":
        d = e["decision"]
        if d["effect"] not in ("launch", "freeze", "repair", "deliver", "verified", "check", "ask"):
            raise ValueError("Unexpected effect")
        row.update(effect=d["effect"], cached=e["cached"] is True)
        if "admitted" in e["input"]:
            row.update(added=bounded(len(d["workers"]), 8),
                       refuted=bounded(e["input"]["refutations"]),
                       stops=bounded(e["input"]["truncated"]),
                       green=bounded(e["input"]["green"], 8),
                       wake=bounded(d["wake"]))
        if "choice" in d:
            row.update(pool=bounded(len(d["remaining"]), 10), port=bounded(d["ports"][0], 3),
                       split=d["choice"]["selected"] != "none",
                       costs=[[bounded(i, 3), bounded(n, 10)] for i, n in
                              zip(d["options"], d["choice"]["costs"], strict=True)])
    elif k in ("receipt", "check"):
        row["port"] = ports.index(e["port"])
        if k == "receipt":
            r = e["outcome"]
            row.update(ok=r["ok"] is True, passed=bounded(r["passed"]), total=bounded(r["total"]))
        else:
            row.update(cached=e["cached"] is True)
    elif k == "admitted":
        row["slot"] = bounded(e["slot"], 8)
    elif k == "model_response":
        row.update(tokens=bounded((e.get("usage") or {}).get("completion_tokens", 0)),
                   truncated=e.get("finish") == "length")
    elif k == "resume":
        row.update(join=e["state"]["status"] == "completed" and e["state"]["support"] == 2,
                   failed=e["input"]["value"] is False)
    elif k == "selection":
        row["winner"] = WORKERS[WORKERS.index(e["winner"])]
        row["ready"] = e["ready"] is True
    return row


def trial(root, task):
    project, arm, block = (task[k] for k in ("project", "arm", "block"))
    ports = PORTS[project]
    if arm not in ("parallel", "adaptive", "slots4", "slots8", "session") or block not in ("1-" + project, "2-" + project):
        raise ValueError("Unknown assignment")
    path = root / (block + "-" + arm)
    result = dict(name=project, arm=arm, passNo=int(block[0]), ports=ports, events=[])
    if arm == "session":
        result["slots"] = bounded(task["slots"], 8)
    if arm.startswith("slots"):
        if task["slots"] != int(arm[-1]):
            raise ValueError("Invalid slot count")
        result["slots"] = int(arm[-1])
    journal = path / "events.jsonl"
    if not journal.exists():
        return result
    # Observe the final grade before the journal so its prerequisites are present.
    grade = read(path / "result.json") if (path / "result.json").exists() else None
    with journal.open("rb") as src:
        for line in src:
            if not line.endswith(b"\n"):
                break
            e = json.loads(line)
            if not result["events"]:
                if e["kind"] != "assignment" or e["ports"] != ports or e["task"] != task:
                    raise ValueError("Assignment changed")
                result["start"] = seconds(e["start"])
            result["events"].append(event(e, ports))
    if grade:
        result.update(duration=seconds(grade["seconds"]), delivered=grade["delivered"] is True,
                      correct=grade["correct"] is True)
        result["events"].append(dict(k="grade", a="goal", t=seconds(grade["includingGrading"])))
    return result


def frame(root):
    terminal = root / "terminal.json"
    status = ("complete" if read(terminal)["status"] == "complete" else "interrupted") if terminal.exists() else "running"
    receipt = root.parent / "finished.json"
    if status == "running" and receipt.is_file():
        status = "interrupted"
    jobs = [trial(root, t) for t in read(root / "plan.json")["tasks"]]
    if status == "interrupted" and receipt.is_file():
        # A terminated process cannot append a final journal event. Project
        # its separate wrapper receipt without inferring a grade or winner.
        stopped = seconds(read(receipt)["at"])
        for job in jobs:
            if job["events"] and "duration" not in job:
                elapsed = stopped - job["start"]
                if elapsed >= job["events"][-1]["t"]:
                    job["events"].append(dict(k="interrupted", a="goal", t=seconds(elapsed)))
    frame = dict(trials=jobs, status=status, at=seconds(time.time()))
    progress = root / "progress.json"
    if status == "running" and progress.exists():
        waiting = read(progress).get("coolingFor")
        if waiting:
            frame["cooling"] = read(root / "plan.json")["tasks"].index(waiting)
    return frame


def atomic(path, text):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
        out.write(text)
    os.replace(out.name, path)


def page(previous, paired=False):
    marker = '<div class="actions"><button id="load">'
    if previous.count(marker) != 1 or previous.count("</body>") != 1:
        raise ValueError("Expected the archived SWE page")
    nav = '<a id="flash-link" href="#flash">Flash goals ↗</a>'
    if paired:
        nav = '<a id="flash-link" href="#slots">Slot comparison ↗</a>'
    return previous.replace(marker, nav + marker).replace("</body>", (HERE / "view.html").read_text() + "</body>")


def publish(root, archive, out, once, history=None):
    if out.resolve() == archive.resolve():
        raise ValueError("Use an independent archive")
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    base = read(archive / "index.json")
    if "flash" in base or not base["completion"]:
        raise ValueError("Expected a finished SWE snapshot")
    html = page((archive / "index.html").read_text(), history is not None)
    if history:
        prior = read(history)
        base["flash"] = prior["flash"]
        if base["flash"]["status"] != "complete":
            raise ValueError("Expected a complete Flash replay")
        if "slots" in prior:
            if prior["slots"]["status"] != "complete":
                raise ValueError("Expected a complete slot comparison")
            base["slots"] = prior["slots"]
            html = html.replace('id="flash-link" href="#slots">Slot comparison',
                                'id="flash-link" href="#session">Live allocation')
    key = "session" if "slots" in base else "slots" if history else "flash"
    first = True
    while True:
        payload = frame(root)
        atomic(out / "index.json", json.dumps({**base, key: payload}, separators=(",", ":"), allow_nan=False))
        if first:
            atomic(out / "index.html", html)
            first = False
        if once or payload["status"] != "running":
            break
        time.sleep(4)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("run", "archive", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--history",type=Path)
    args = parser.parse_args()
    publish(args.run, args.archive, args.out, args.once, args.history)
