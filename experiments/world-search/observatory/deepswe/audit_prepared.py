"""Compare full validated offers on a fixed sequence. Time is descriptive."""
import json
from pathlib import Path
import sys


def load(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open() as f:
        return list(map(json.loads, f))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify(rows_by_case, receipt):
    def brief(label):
        return rows_by_case[label]["brief"]

    def grant(label):
        return rows_by_case[label]["plan"]

    check(rows_by_case["receipt"] == rows_by_case["repeat"] == rows_by_case["return"],
          "Prior calls affected the repeated input")
    check(grant("receipt")["credits"] == ["architect", "late"], "Missing early review")
    due = receipt["measurements"]["save-due-ms"]
    for label in ("launch", "receipt", "pause", "resume", "hint", "interrupt", "stop",
                  "refuted", "worker"):
        check(brief(label)["save-due-ms"] == due, "Deadline changed at " + label)
    # A refutation additionally wakes the architect on this board.
    for label, credits in (("pause", []), ("refuted", ["architect"])):
        check(brief(label)["states"][-1] == "paused" and grant(label)["credits"] == credits,
              "Unexpected pause or planner invitation at " + label)
    for label in ("resume", "worker"):
        check(brief(label)["states"][-1] == "active" and grant(label)["credits"] == ["late"],
              "Unexpected command authority at " + label)
    check(brief("stop")["states"][-1] == "stopped" and not grant("stop")["team"], "Expected stop")
    check(brief("hint")["replies"][-1] == "Share partial evidence and your next check",
          "Hint did not reach the offer")
    check(brief("focus")["milestones"][-1] == "Narrow to a reproducer and share one finding" and
          brief("focus")["save-due-ms"][-1] == receipt["clock"]["elapsed-ms"] + 300000,
          "Unexpected task deadline on reorientation")
    for label in ("interrupt", "focus"):
        check(brief(label)["states"][-1] == "active" and "late" not in grant(label)["team"],
              "The old turn retained permission at " + label)
    check(grant("guard")["credits"] == ["right"] and grant("reassign")["credits"] == ["left"],
          "Failed to follow the author's requested team")
    check(brief("reassign")["states"] == ["active", "idle", "idle", "idle"],
          "Failed to release the earlier worker")


def audit(root, earlier):
    for name in ("decisions", "arrival", "prepared"):
        d = load(root / (name + "-watchdog.json"))
        first = (root / (name + ".log")).read_text().splitlines()[0]
        check("lain-test-" + d["token"] + ".service" in first and d["finished"] and
              d["exit"] == 0 and not d["signals"] and not d["interrupted"], "Bad receipt " + name)
    controls = rows(root / "results.jsonl")
    check(len(controls) == 24 and controls == rows(earlier / "results.jsonl") and
          load(root / "report.json") == load(earlier / "report.json"), "Changed control")
    cases = load(root / "cases.json")
    labels = [r["label"] for r in cases]
    check(len(set(labels)) == len(labels) == 14, "Missing or duplicate input")
    decisions = {}
    report = {}
    for variant in ("arrival", "prepared"):
        opening, *results = rows(root / (variant + ".jsonl"))
        check(opening["resource"] == load(root / (variant + ".json"))["assembly"]["offer"],
              "Changed offer module")
        check([r["case"] for r in results] == labels, "Different input order")
        observed = {r["case"]: r["decision"] for r in results}
        verify(observed, next(r["input"]["board"] for r in cases if r["label"] == "receipt"))
        if decisions:
            check(decisions == observed, "Validated offers differ")
        decisions = observed
        times = {r["case"]: r["ms"] for r in results}
        report[variant] = dict(common_ms=opening["common-ms"], open_ms=opening["ms"],
                               transform_ms=times, sum_ms=sum(times.values()),
                               through_validation_ms=sum(r["through-validation-ms"] for r in results))
    return report


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2))
