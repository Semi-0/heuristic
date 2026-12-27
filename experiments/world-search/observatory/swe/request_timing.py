"""Audit observed request time on completed SWE task pairs without calling a solver."""
import argparse
import gzip
import json
from math import fsum, isclose
from pathlib import Path
import re

import score
from compare_archive import scored_tasks
from matched import occupancy
from score import load, require


def verified_scores(root, previous=None, digest=None):
    """The archived comparison can corroborate task grades, never a service exit."""
    data = score.project(root)
    stop = data["completion"]
    if previous is not None or digest is not None:
        require(previous and digest and score.digest(previous)==digest, "Invalid reference digest")
    if stop is not None:
        require(stop["terminalFile"] and not stop["interrupted"], "Incomplete archive")
    else:
        require(previous is not None,
                "Missing watchdog evidence requires an explicitly pinned earlier score")
        wake = load(root/"wake-task.json")
        match = re.fullmatch(r"lain-test-([a-f0-9]{32})\.service", wake["unit"])
        require(match and Path(wake["evidence"]).resolve()==root.resolve(), "Unrelated task")
        path = Path.home()/".local/state/lain-watchdog/receipts"/(match[1]+".json")
        require(not path.exists(), "Outstanding or inconsistent watchdog receipt")
    scores = scored_tasks(root,data)
    if previous is not None:
        require(scores==load(previous), "Reconstructed scores differ from reference")
    if stop is None:
        # Only the completed, graded task path is legal here. Do not infer the
        # watchdog outcome, manufacture an end time or alter the saved result.
        totals = score.provider_totals(root)
        for task in data["issues"]:
            score.reconcile(root/"runs"/(task["id"]+"-lain"), task["lain"], None, totals)
    return scores,stop


def traces(root):
    calls = {}
    for kind in ("request","response","failure"):
        for path in (root/"model-traces").glob("*/*."+kind+".json.gz"):
            with gzip.open(path) as src:
                value = json.load(src)
            key = value["requestId"]
            row = calls.setdefault(key,{})
            require(kind not in row and value["call"]==path.name.split(".")[0], "Duplicate or misnamed trace")
            row[kind]=value
    for row in calls.values():
        require(set(row) in ({"request","response"},{"request","failure"}) and
                len({v["call"] for v in row.values()})==1, "Unpaired provider trace")
    return calls


def settings(body,cap):
    template = body["chat_template_kwargs"]
    require(body["temperature"]==1 and template.get("enable_thinking") is True
            and template.get("reasoning_effort")=="xhigh"
            and body.get("reasoning_effort","xhigh")=="xhigh"
            and body.get("max_tokens")==cap and "max_completion_tokens" not in body,
            "Unmatched request settings")
    return body["model"]


def measure(folder, arm, score_row, cap, calls, models):
    old = arm=="heuristic"
    raw = load(folder/("outcome.json" if old else "progress.json"))
    wall = raw["elapsed_seconds" if old else "seconds"]
    require(round(wall,3 if old else 2)==score_row["submitted"], "Submission clock mismatch")
    rows = [json.loads(line) for line in (folder/"events.jsonl").read_text().splitlines()]
    pending, answered, retired, over, receipts = {}, [], [], [], []
    last = 0
    for e in rows:
        t = e["elapsed" if old else "seconds"]
        require(t>=last, "Journal time reversed")
        last = t
        kind = e["event" if old else "kind"]
        role = arm if old else e["role"]
        if kind=="model_request":
            require(role not in pending and t<wall, "Duplicate or late request")
            if old:
                require(e["call"]==len(answered)+1, "Unexpected call number")
                models.add(settings(e["body"],None))
                pending[role]=(t,e["call"],None)
            else:
                trace = calls.pop(e["id"],None)
                require(trace is not None, "Missing request trace")
                models.add(settings(trace["request"]["request"],cap))
                pending[role]=(t,e["id"],trace)
        elif kind=="model_response":
            require(role in pending and t<=wall, "Missing request or late response")
            start,key,trace = pending.pop(role)
            usage = e["usage"]
            if old:
                require(key==e["call"], "Mismatched call number")
            else:
                require(key==e["requestId"] and "response" in trace
                        and trace["response"]["response"]["usage"]==usage, "Invalid response trace")
            n = usage["completion_tokens"]
            require(usage["total_tokens"]==n+usage["prompt_tokens"] and (old or n<=cap), "Invalid usage")
            if n>cap:
                over.append(dict(call=key,seconds=t-start,completion=n))
            answered.append((start,t))
            receipts.append(usage)
        elif kind=="retired" and not old and e["target"] in pending:
            start,_,trace = pending.pop(e["target"])
            require(t<=wall and "failure" in trace, "Unconfirmed retirement")
            retired.append((start,t))
    spans = answered+retired
    require(not pending and spans, "Missing request end")
    clock = occupancy(spans)
    complete = occupancy(answered)
    counts = {k:sum(r[k] for r in receipts) for k in ("prompt_tokens","completion_tokens")}
    if old:
        require(clock["peak"]==1 and len(spans)==raw["calls"]
                and all(v==raw[k] for k,v in counts.items()), "Historical usage mismatch")
    else:
        require(rows[-2]["kind"]=="frozen" and rows[-2]["status"]=="complete"
                and rows[-2]["sha256"]==score.digest(folder/"submission.patch")
                and rows[-1]["kind"]=="graded" and rows[-1]["resolved"]==bool(score_row["reward"]),
                "Missing freeze or inconsistent grade")
        require(0<=rows[-2]["seconds"]-wall<0.1 and
                abs(last-score_row["including_grade"])<0.1,"Grade clock mismatch")
    return dict(submission=wall,request_seconds=clock["total"],union=clock["union"],
                overlap=clock["total"]-clock["union"],outside=wall-clock["union"],
                answered_overlap=complete["total"]-complete["union"],
                answered_union=complete["union"],retired_alone=clock["union"]-complete["union"],
                calls=len(spans),retired=len(retired),over_cap=over,
                reasoning=sum(r["completion_tokens_details"]["reasoning_tokens"] for r in receipts),**counts)


def difference(h,d):
    # H wall minus D wall. Expose overlap as an accounting identity only.
    long = fsum(x["seconds"] for x in h["over_cap"])
    terms = dict(historical_long_calls=long,
                 other_request_difference=h["request_seconds"]-long-d["request_seconds"],
                 overlap_difference=d["overlap"]-h["overlap"],
                 outside_difference=h["outside"]-d["outside"])
    require(isclose(fsum(terms.values()),h["submission"]-d["submission"],abs_tol=1e-7),
            "Intervals do not cover the issue clock")
    return terms


def audit(root,previous=None,digest=None):
    results,watch = verified_scores(root,previous,digest)
    protocol = load(root/"protocol.json")
    cap = protocol["completion_cap"]
    require(type(cap) is int and cap>0 and protocol["instances"]==[p["task"] for p in results["pairs"]]
            and protocol["matched_seconds"]==results["comparison"]["horizon"], "Protocol drift")
    calls,models = traces(root),set()
    shared = {entry["pair"] for entry in results["comparison"]["matched"]}
    tasks,terms = [],[]
    for n,pair in enumerate(results["pairs"],1):
        iid = pair["task"]
        h = measure(score.ARCHIVE/"runs"/(iid+"-heuristic"),"heuristic",pair["heuristic"],cap,calls,models)
        d = measure(root/"runs"/(iid+"-lain"),"ddb",pair["ddb"],cap,calls,models)
        row = dict(task=iid,heuristic=h,ddb=d,matched=n in shared)
        if n in shared:
            row["components"]=difference(h,d)
            terms.append(row["components"])
        tasks.append(row)
    require(not calls and len(models)==1, "Unexpected traces or model drift")
    totals = {k:fsum(row[k] for row in terms) for k in terms[0]} if terms else None
    return dict(watchdog=watch,reference_sha256=digest,
                model=next(iter(models)),ddb_cap=cap,comparison=results["comparison"],
                tasks=tasks,matched_components=totals,
                matched_seconds_saved=fsum(totals.values()) if totals else None)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run",type=Path)
    p.add_argument("--previous",type=Path,help="Prior verified comparison if watchdog retention expired")
    p.add_argument("--sha256",help="Previously recorded SHA-256 of that comparison")
    opts=p.parse_args()
    print(json.dumps(audit(opts.run.resolve(),opts.previous,opts.sha256),indent=2,allow_nan=False))
