"""Read-only, offline audit. Do not execute submissions or import a task's grader."""
from collections import Counter
from datetime import datetime, timedelta
import io
import json
from pathlib import Path
import re
import sys
import tarfile
import xml.etree.ElementTree as ET

import check_grader as control
from check_grader import digest, inputs, require
from handoff import reconcile


def native_rows(path, fmt, join_suite):
    if fmt == "junit":
        for case in ET.parse(path).iter("testcase"):
            group = case.get("classname", "").strip()
            name = case.get("name", "").strip()
            if name:
                status = "passed"
                for child in case:
                    key = child.tag.rsplit("}", 1)[-1]
                    if key in ("failure", "error"):
                        status = "failed"
                    elif status == "passed" and key == "skipped":
                        status = "skipped"
                yield (f"{group}.{name}" if group else name), status
        return
    require(fmt == "ctrf", "Unknown report format")
    for record in json.loads(path.read_bytes())["results"]["tests"]:
        name = (record.get("name") or "").strip()
        if not name:
            continue
        group = record.get("suite") or ""
        if isinstance(group, list):
            group = group[0]
        if join_suite and group:
            name = str(group).strip()+"."+name
        status = (record.get("status") or "").strip().lower()
        if status in ("skipped", "pending", "other"):
            status = "skipped"
        elif status != "passed":
            status = "failed"
        yield name, status


def go_events(folder):
    # The first exporter missed the nested report directory. Its preserved
    # Go event streams contain all terminal outcomes, including failures.
    terminal = {"pass":"passed", "fail":"failed", "skip":"skipped"}
    with (folder/"run.log").open() as f:
        for line in f:
            if line.startswith("{"):
                row = json.loads(line)
                if row.get("Test") and row["Action"] in terminal:
                    yield row["Package"]+"."+row["Test"], terminal[row["Action"]]


def grade(config, folder, *, raw_go=False):
    """Independently match both source reports, normalized CTRF and all scores."""
    cfg = config["grade"]
    observed, absent = {}, []
    severity = {"failed":2, "skipped":1, "passed":0}
    if raw_go:
        for key, status in go_events(folder):
            require(key not in observed, "Repeated terminal Go event")
            observed[key] = status
    for path in ([] if raw_go else cfg["reports"]):
        report = folder/"reports"/Path(path).name
        if not report.is_file() or not report.stat().st_size:
            absent.append(report.name)
            continue
        for key, status in native_rows(report, cfg["format"], cfg.get("node_id") == "suite.name"):
            observed[key] = max(status, observed.get(key, "passed"), key=severity.get)

    if raw_go:
        require(observed, "Missing terminal Go events")
    doc = json.loads((folder/"ctrf.json").read_bytes())["results"]
    reward = json.loads((folder/"reward.json").read_bytes())
    require("apply_failed" not in reward and type(reward.get("reward")) is int,
            "No valid applied submission")
    scored = {}
    stats = {}
    missing = {}
    for kind in ("p2p", "f2p"):
        ids = list(dict.fromkeys(k.strip() for k in config[kind+"_node_ids"] if k.strip()))
        require(len(ids) > 0, "Empty grading bucket")
        missing[kind] = sum(key not in observed for key in ids)
        passed = sum(observed.get(key) == "passed" for key in ids)
        stats[kind+"_total"] = len(ids)
        stats[kind+"_passed"] = passed
        stats[kind] = passed/len(ids)
        scored.update({f"[{kind}] {k}":observed.get(k, "failed") for k in ids})
    tests = doc["tests"]
    require(len(tests) == len(scored) and {e["name"]:e["status"] for e in tests} == scored,
            "CTRF cases disagree with native reports or pinned task")
    counts = Counter(scored.values())
    require(doc["summary"] == dict(tests=len(scored), passed=counts["passed"],
            failed=len(scored)-counts["passed"], skipped=0, pending=0, other=0),
            "CTRF summary mismatch")
    stats["reward"] = int(counts["passed"] == len(scored))
    stats["partial"] = counts["passed"]/len(scored)
    require(stats == reward, "Incorrect aggregate reward")
    return dict(**stats, skipped=counts["skipped"], missing=missing, absent=absent)

FIRST = "630e9b6b4cc1f3a2b0aaf8cde4d169a3dc405ccc5b34522a7ba7b5eaaaa87d65"
SECOND = "f523f1b89a6045dec3ba3c4661406ec0b799598c4217f1e7a9a68a03309c55b6"


def audit(cache, inventory, results, number, mode):
    pair, iid, hook, tests, reference = inputs(cache, inventory, number)
    folder = results/f"{number:02d}-{mode}"
    start, collect, verify, end = [json.loads((folder/(s+".json")).read_bytes())
                                  for s in ("start","collect","verify","end")]
    raw_go = start["source"] == FIRST
    require((raw_go and number == 1) or start["source"] in (SECOND, digest(Path(control.__file__).read_bytes())),
            "Unknown control version")
    require(start["revision"] == control.REVISION and start["task"] == pair["task"],
            "Unexpected task or revision")
    for row in (start, collect, verify):
        require((row["image"],row["base"],row["mode"]) == (iid,pair["base"],mode),
                "Receipt identity mismatch")
    for stage, row, limit in (("collect",collect,300),("verify",verify,1800)):
        command = control.command(stage, iid, pair["base"], mode, hook)
        require(row["argv_sha256"] == digest(json.dumps(command).encode()), "Container command drift")
        require(row["exit"] == 0 and 0 < row["seconds"] < limit+10, "Stage failed or over time")
    require(datetime.fromisoformat(collect["start"]) < datetime.fromisoformat(verify["start"]),
            "Nonchronological control")
    require(collect["input_sha256"] == digest(reference if mode == "reference" else b""),
            "Wrong control input")
    require(end["producer"] != end["verifier"] and
            all(re.fullmatch(r"[a-f0-9]{12}", end[k]) for k in ("producer","verifier")),
            "Missing environment separation")
    model = folder/"model.patch"
    patch_sha = reconcile({"patch":end["committed"]}, model, end["received"])
    patch = model.read_bytes()
    require(bool(patch) == (mode == "reference") == (end["head"] != pair["base"]),
            "Unexpected patch presence or head")
    packet = ("\n".join([end["producer"],end["head"],patch_sha,""])).encode()+patch
    require(digest(packet) == collect["output_sha256"], "Collector output drift")
    require(digest(control.payload(tests, patch)) == verify["input_sha256"], "Verification input drift")
    if not raw_go:
        response = control.pinned(folder/"verify.bin", verify["output_sha256"])
        require(response.startswith(f"{end['verifier']}\n{patch_sha}\n".encode()), "Verifier handoff mismatch")
        # Compare the stored files to the byte stream that left the verifier.
        original = {}
        with tarfile.open(fileobj=io.BytesIO(response.split(b"\n", 2)[2]), mode="r:") as archive:
            for entry in archive:
                if entry.isfile():
                    name = entry.name.removeprefix("./")
                    require(name not in original, "Duplicate entry")
                    original[name] = digest(archive.extractfile(entry).read())
        require(original == end["outputs"], "Incomplete verifier archive")
    output = folder/"verifier"
    observed = {str(f.relative_to(output)):digest(f.read_bytes()) for f in output.rglob("*") if f.is_file()}
    require(observed == end["outputs"] and {"run.log","test-stdout.txt"} <= observed.keys(),
            "Raw verification output drift")
    score = grade(json.loads(tests["config.json"]), output, raw_go=raw_go)
    if raw_go:
        require(not sum(score["missing"].values()), "Incomplete Go event stream")
    return dict(control=mode, **score, source="go-events" if raw_go else "reports",
                collect_seconds=round(collect["seconds"],3), verify_seconds=round(verify["seconds"],3))


def verdict(base, reference):
    if reference["reward"] != 1 or base["reward"] != 0:
        return "unexpected-reward"
    if base["p2p_passed"] != base["p2p_total"]:
        return "base-regression"
    if any(row["absent"] or sum(row["missing"].values()) for row in (base, reference)):
        return "incomplete-report"
    if base["skipped"]:
        return "skipped"
    if base["f2p_passed"]:
        return "partial-base"
    return "complete"


def timing(results, count):
    expected = {f"{i:02d}-{mode}" for i in range(1, count+1) for mode in ("base","reference")}
    require({p.name for p in results.iterdir() if p.is_dir()} == expected, "Unexpected control set")
    containers, spans = set(), []
    for name in expected:
        end = json.loads((results/name/"end.json").read_bytes())
        containers.update([end["producer"], end["verifier"]])
        for stage in ("collect","verify"):
            record = json.loads((results/name/(stage+".json")).read_bytes())
            start = datetime.fromisoformat(record["start"])
            spans.append((start, start+timedelta(seconds=record["seconds"]), stage, record["seconds"]))
    require(len(containers) == len(spans), "Reused container")
    spans.sort()
    gaps = [(right[0]-left[1]).total_seconds() for left, right in zip(spans, spans[1:])]
    require(min(gaps) >= 0, "Overlapping serial controls")
    return dict(containers=len(containers), start=spans[0][0].isoformat(), end=spans[-1][1].isoformat(),
                elapsed_seconds=round((spans[-1][1]-spans[0][0]).total_seconds(), 3),
                gap_seconds=round(sum(gaps), 3),
                collect_seconds=round(sum(s[3] for s in spans if s[2]=="collect"), 3),
                verify_seconds=round(sum(s[3] for s in spans if s[2]=="verify"), 3))


def summarize(cache, inventory, results):
    plan = json.loads(control.pinned(control.ROOT/"pairs.json", control.PLAN))
    checked = []
    for number, task in enumerate(plan["pairs"], 1):
        base, ref = [audit(cache, inventory, results, number, m) for m in ("base","reference")]
        checked.append(dict(task=task["task"], base=base, reference=ref, status=verdict(base,ref)))
    return dict(revision=control.REVISION, platform="linux/arm64", controls=checked,
                counts=dict(Counter(r["status"] for r in checked)),
                timing=timing(results,len(checked)))


if __name__ == "__main__":
    print(json.dumps(summarize(*map(Path,sys.argv[1:])), indent=2))
