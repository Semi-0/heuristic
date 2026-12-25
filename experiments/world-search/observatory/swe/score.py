"""Read-only SWE-Verified-20 importer. Export fixed fields only, never raw events."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os

from projection import candidate_fields
from review import completion, provider_totals, reconcile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = Path(os.environ.get("SWE_ARCHIVE", "/home/lain/experiments/swe-verified-20"))
OUT = Path(os.environ.get("SWE_OUTPUT", Path.home() / "reports" / "lain-swe-observatory"))
PINS = {
    "manifest.json": "3f0831fc9c5b5e3e37f83ca3c2db331012bd5e986285f2e372c254f069db8d33",
    "scorecard.json": "6359283d5d50b706771ee761ca3170120537e280d6940856c332d9ad92632f1d",
    "pilot.py": "4b5b52d1a49e81a71a89e4ce0aef62b7e7b1c8170bc3ee7c30693612ce3d6ebb",
    "eval_one.py": "5f8e3095b6e34ba2c6aa5f3f3d94b6ed2c490a8bca343c8b33a19fb59b46da54",
}

def load(path):
    return json.loads(path.read_text())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pinned(name):
    path = ARCHIVE / name
    require(digest(path) == PINS[name], "Pin mismatch for " + name)
    return path

def manifest():
    return load(pinned("manifest.json"))

def eligible(iid):
    c = load(ARCHIVE / "controls" / (iid + ".json"))
    return all(c[role]["valid"] is True for role in ("base", "reference"))

def validate(folder, attempt, evidence):
    """Both the saved submission and the grader input must match the receipt."""
    record = load(evidence)
    fingerprint = digest(folder / "submission.patch")
    require(record["parsed"] and record["applied_without_fallback"], "Invalid execution")
    require(fingerprint == attempt["patch_sha256"] == digest(evidence.parent / "patch.diff"),
            "Submission bytes diverged")
    report = record["upstream"]
    require(report == attempt["report"] and report["tests_status"] and type(report["resolved"]) is bool,
            "Missing or inconsistent upstream report")
    return report["resolved"]

def historical(row):
    iid, role = row["instance"], row["arm"]
    folder = ARCHIVE / "runs" / (iid + "-" + role)
    if row["status"] == "unscored-control":
        require(not eligible(iid) and row["resolved"] is None, "Incorrect skipped control")
        return {"status": "excluded", "resolved": None}
    require(eligible(iid), "Missing task controls")
    attempts = load(folder / "grades.json")
    valid = [g for g in attempts if g["valid"]]
    result = None
    if valid:
        require(len(valid) == 1, "Multiple final judgments")
        g = valid[0]
        path = ARCHIVE / "logs/run_evaluation" / f"verified20-{role}-{g['attempt']}" / role / iid / "evidence.json"
        result = validate(folder, g, path)
    require(result is row["resolved"], "Scorecard disagrees with grade")
    outcome = load(folder / "outcome.json")
    for field in ("elapsed_seconds", "calls", "completion_tokens", "prompt_tokens", "status"):
        require(row[field] == outcome[field], "Ledger mismatch for " + field)
    # Each point is a cumulative model-call count at elapsed seconds. Only the
    # timing and count cross the export boundary, even for interrupted calls.
    points = []
    with (folder / "events.jsonl").open() as stream:
        for line in stream:
            event = json.loads(line)
            if event["event"] == "model_request":
                require(event["call"] == len(points) + 1, "Nonsequential calls")
                points.append(round(event["elapsed"], 2))
    require(len(points) == row["calls"], "Call ledger mismatch")
    return dict(status=row["status"], resolved=result, seconds=round(row["elapsed_seconds"], 3),
                requests=points, tokens=row["prompt_tokens"] + row["completion_tokens"],
                gradeSeconds=round(row["grading_seconds"], 2))

def candidate(root, iid, *, private_source=False):
    folder = root / "runs" / (iid + "-lain")
    if not folder.exists():
        return {"status": "not-started", "resolved": None}
    state = load(folder / "progress.json") if (folder / "progress.json").exists() else {}
    status = state.get("status", "running")
    require(status in ("running", "stopped", "grading", "graded", "ungraded"), "Bad state")
    result = None
    if status == "graded":
        g = load(folder / "grades.json")[-1]
        require(g["valid"] and eligible(iid), "Missing candidate controls")
        evidence = root / "logs/run_evaluation" / f"verified20-lain-{g['attempt']}" / "lain" / iid / "evidence.json"
        result = validate(folder, g, evidence)
    record = dict(status=status, resolved=result, seconds=float(state.get("seconds", 0)),
                  tokens=int(state.get("tokens", 0)), requests=[float(n) for n in state.get("requests", [])])
    if (root/"protocol.json").exists():
        record.update(candidate_fields(folder,state,private_source=private_source))
    if (folder/"grades.json").exists():
        record["gradeSeconds"]=round(sum(float(g["elapsed_seconds"]) for g in load(folder/"grades.json")),2)
    return record

def project(root=OUT, *, private_source=False):
    manifest_data = manifest()
    rows = load(pinned("scorecard.json"))["runs"]
    issues = []
    stop = completion(root)
    totals = provider_totals(root) if stop else {}
    for task in manifest_data["tasks"][:3]:
        iid = task["instance_id"]
        record = {"id":iid, "repo":task["repo"].split("/")[-1], "eligible":eligible(iid)}
        for row in rows:
            if row["instance"] == iid:
                record[row["arm"]] = historical(row)
        record["lain"] = candidate(root, iid, private_source=private_source) if record["eligible"] else {"status":"excluded","resolved":None}
        if stop and record["eligible"]:
            reconcile(root/"runs"/(iid+"-lain"), record["lain"], stop, totals)
        issues.append(record)
    times = [json.loads(line) for line in (HERE / "timings.jsonl").read_text().splitlines()]
    for row in times:
        require([(v["id"],v["resolved"]) for v in row["results"]] ==
                [(i["id"],i["heuristic"]["resolved"]) for i in issues], "Replay diverged")
    return {"schema":1,"privateSource":private_source,"revision":manifest_data["revision"],"issues":issues,"completion":stop,
            "captured":datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "timings":[row for row in times if row["trial"] >= 0]}

def paired(data, arm):
    issues = [i for i in data["issues"] if i["heuristic"]["resolved"] is not None
              and i[arm]["resolved"] is not None]
    return {role:dict(graded=len(issues), resolved=sum(i[role]["resolved"] for i in issues),
                      seconds=round(sum(i[role]["seconds"] for i in issues), 2),
                      requests=sum(len(i[role]["requests"]) for i in issues))
            for role in ("heuristic", arm)}

def comparison(data):
    rows = data["issues"]
    paired_successes = [i for i in rows if i["heuristic"]["resolved"] and i["lain"]["resolved"]]
    result = {}
    for r in ("heuristic","lain"):
        complete = [i[r] for i in rows if i[r]["status"] not in ("running","not-started","grading")]
        result[r] = dict(graded=sum(i["resolved"] is not None for i in complete),
                         solved=sum(i["resolved"] is True for i in complete),
                         solvedWithin2h=sum(i["resolved"] is True and i["seconds"]<=7200 for i in complete),
                         finishedSeconds=round(sum(i["seconds"] for i in complete),2),
                         calls=sum(len(i["requests"]) for i in complete),
                         tokens=sum(i["tokens"] for i in complete),
                         gradingSeconds=round(sum(i.get("gradeSeconds",0) for i in complete),2),
                         sharedSeconds=round(sum(i[r]["seconds"] for i in paired_successes),2))
    result["shared"] = [i["id"] for i in paired_successes]
    elapsed = result["lain"]["sharedSeconds"]
    result["matchedRatio"] = round(result["heuristic"]["sharedSeconds"]/elapsed,3) if elapsed else None
    return result


def render(data):
    source = (HERE / "web/index.html").read_text()
    for marker, file in [("/*STYLES*/","style.css"),("/*GRAPH*/","graph.js"),("/*APP*/","app.js")]:
        source = source.replace(marker, (HERE / "web" / file).read_text())
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    return source.replace("/*DATA*/", payload),payload


def publish(path, data):
    require(not data.get("privateSource") and not any(
                {"authored","lineage","prior","measurements"}.intersection(flow)
                for issue in data["issues"]
                for flow in (issue["lain"].get("graph") or {}).get("flows",[])),
            "Private planner code is only available in the local viewer")
    path.parent.mkdir(parents=True, exist_ok=True)
    html,payload = render(data)
    temp = path.with_suffix(".tmp")
    temp.write_text(html)
    temp.replace(path)
    temp.write_text(payload)
    temp.replace(path.with_suffix(".json"))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=OUT)
    parser.add_argument("--out", type=Path, default=OUT / "index.html")
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    data = project(args.run)
    print("Validated", len(data["issues"]), "manifest tasks")
    print("Historical", paired(data,"plain"))
    print("New comparison", comparison(data))
    for issue in data["issues"]:
        record = issue["lain"]
        print(issue["id"], record["status"], record.get("reason",""), "resolved", record["resolved"],
              "seconds", round(record.get("seconds",0),3), "tokens", record.get("tokens",0))
    if not args.audit:
        publish(args.out, data)
        print(args.out)
