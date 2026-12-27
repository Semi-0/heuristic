"""Recheck a finished SWE archive against historical Heuristic. Read only."""
import argparse
import json
from pathlib import Path
import sys

import score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from matched import compare


def attempt(row):
    score.require(type(row["resolved"]) is bool and row["gradeSeconds"] > 0,
                  "Missing official grade or grade duration")
    return dict(status="graded", reward=int(row["resolved"]), submitted=row["seconds"],
                including_grade=row["seconds"] + row["gradeSeconds"])


def audit(run):
    data = score.project(run)
    stop = data["completion"]
    score.require(stop and stop["terminalFile"] and not stop["interrupted"], "Incomplete archive")
    return scored_tasks(run, data)


def scored_tasks(run, data):
    """Reconstruct task-level grades and timings separately from job completion."""
    score.require(score.load(run / "terminal.json") == {i["id"]: "complete" for i in data["issues"]},
                  "Terminal disagrees with scored assignments")
    pairs = []
    for issue in data["issues"]:
        score.require(issue["eligible"] and issue["lain"]["status"] == "graded"
                      and issue["heuristic"]["status"] == "complete", "Expected two completed arms")
        pairs.append(dict(task=issue["id"], repo=issue["repo"], ddb=attempt(issue["lain"]),
                          heuristic=attempt(issue["heuristic"])))
    result = compare(pairs, 7200, baseline="heuristic", clocks=("submitted", "including_grade"))
    return dict(pairs=pairs, comparison=result,
                including_grade="Sum of recorded issue and grading seconds. Excludes gaps.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(audit(parser.parse_args().run.resolve()), indent=2, allow_nan=False))
