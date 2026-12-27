"""Check actual deliveries, leases and proofs from isolated checkpoint fixtures."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

from audit_worker import History, grants_and_leases, load, require
from checkpoint_control import NOTE, REPLACEMENT, replies
from journal_replay import document, ms, trace
from meter import Limits
from pilot import client


CASES = {"direct": "Direct proof", "reject": "Rejected action · concurrent review",
         "repeat": "Single slot · two reviews", "clock": "Quiet worker · elapsed time"}


def audit(path, case):
    history = History(path)
    def get(kind, role=None):
        return [e for e in history.events.values()
                if e["kind"] == kind and (role is None or e["role"] == role)]

    result = load(path/"result.json")
    limits = Limits(calls=24, slots=1 if case == "repeat" else 4, tokens=24*131072)
    grants_and_leases(path, history, get, dict(result, grants=result["calls"]), limits)
    orders = get("order")
    ddb = client("ddb", assembly="checkpoint")
    require(load(path/"replies.json") == replies(case) and orders[0]["source"] == ddb.initial
            and all(e["library_sha256"] == sha256(ddb.library.encode()).hexdigest()
                    for e in orders if e.get("source")), "Policy or scripted input changed")
    proof, = get("verified")
    saved, = get("promoted")
    require(saved["seconds"] <= proof["seconds"] and result["product"] == 42
            and result["patch"] == sha256((path/"model.patch").read_bytes()).hexdigest()
            and result["support"] == proof["proof"]["premise-count"] == 3, "Missing proof")
    requests = get("model_request")
    seen = []
    for req in requests:
        messages = load(path/(req["id"]+".json"))
        header = json.loads(messages[2]["content"])
        if req["purpose"] == "consult":
            require(req["role"] == "architect" and header["policy"] == ddb.initial,
                    "Unexpected planner or policy")
            seen.append((req, header, messages[3:]))
        if req["purpose"] == "author":
            require(req == requests[0] and messages[0]["content"].startswith(ddb.author+"\n\n"),
                    "Opening replayed or manual missing")
    require(all(e["readers"] == [e["role"]] for e in get("evidence")
                if e["category"] in ("shell", "diagnostic")), "Private output was shared")
    groups = [[x["role"] for x in e["decision"]["issued"]] for e in orders if e["decision"].get("issued")]
    require(groups[:2] == [["architect"], ["left"]], "Wrong opening")
    details = {}
    if case == "direct":
        require(not seen and len(requests) == 2 and saved["role"] == "left", "Extra review")
    if case in ("reject", "repeat"):
        rejection, = [e for e in get("evidence") if e.get("fault") == "invalid-action"]
        req, header, messages = seen[0]
        experiment = header["experiment"]
        event = experiment["events"][-1]
        require(not messages and experiment["brief"]["reason"] == "event"
                and event["id"] == rejection["observation"] and event["source"] == "left"
                and event["kind"] == "invalid-action" and not get("signal", "architect")
                and len(get("launched", "left")) == (1 if case == "reject" else 3),
                "Missing diagnostic, leaked output or invalid command ran")
        details["failure_to_review"] = req["seconds"] - rejection["seconds"]
        require(details["failure_to_review"] >= 0, "Review preceded fault")
    if case == "repeat":
        require(groups == [[role] for role in ("architect", "left", "architect", "left",
                                               "left", "architect", "left")] and len(seen) == 2,
                "Repeated event or stale review")
        _, header, notes = seen[1]
        require(header["experiment"]["events"][-1]["kind"] == "signal-review"
                and len(notes) == 1 and json.loads(notes[0]["content"])["unverified_message"] == NOTE
                and all(o["decision"].get("restart") == 1 for o in (orders[2], orders[5])),
                "Lost addressed evidence or restart")
    if case == "clock":
        timer, = get("timer")
        req, header, messages = seen[0]
        require(not messages and not get("signal") and timer["seconds"] <= req["seconds"]
                and header["experiment"]["brief"]["reason"] == "elapsed"
                and "left" in header["allocation"]["running_before"]
                and not any(e["seconds"] <= req["seconds"] for e in get("model_reply", "left")),
                "Review waited for a quiet worker")
        due = orders[1]["decision"]["brief"]["checkpoint-ms"]
        details["alarm_after_due_ms"] = round(timer["seconds"]*1000 - due, 3)
        details["board_after_due_ms"] = header["clock"]["elapsed-ms"] - due
        details["request_after_due_ms"] = round(req["seconds"]*1000 - due, 3)
        require(0 <= details["alarm_after_due_ms"] <= details["board_after_due_ms"] + 1
                <= details["request_after_due_ms"] + 1, "Invalid timer or review clocks")
    if case in ("reject", "clock"):
        change, = get("order", "architect")
        require(len(seen) == 1 and saved["role"] == "tool" and change["source"] == REPLACEMENT
                and change["decision"]["status"] == "scheduled" and groups[-1] == ["tool"]
                and groups[2] == (["left", "architect"] if case == "reject" else ["architect"]),
                "Missing review, overlap or replacement")
    return dict(case=case, groups=groups, calls=len(requests), reviews=len(seen),
                proof=proof["seconds"], wall=result["wall"], patch=result["patch"], **details)


def render(root):
    scripts = (client("ddb", assembly="checkpoint").initial, REPLACEMENT)
    arms = []
    for case, label in CASES.items():
        result = audit(root/case, case)
        view = trace(root/case, scripts=scripts, scripted=True)
        arms.append(dict(view, pair=len(arms)+1, label=label, fixture=True, passed=True,
                         calls=result["calls"], wall=ms(result["wall"]), proof=ms(result["proof"])))
    return document(arms)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("cases", nargs="*")
    parser.add_argument("--replay", type=Path, help="Export all four checked cases")
    args = parser.parse_args()
    for case in args.cases or CASES:
        require(case in CASES, "Unknown fixture")
        print(json.dumps(audit(args.folder/case, case)))
    if args.replay:
        args.replay.write_text(render(args.folder), encoding="utf-8")
