"""Scripted OpenSession check. No provider, benchmark, or arbitrary shell."""
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

from answer_handoff import CASE, LIMIT, choice, goal, interpreter, options, q, require, save, worker
from audit_worker import History, grants_and_leases, load
from supervised import client


def participants(i, arm, answer):
    opening = q.action("start", workers={"late": options(i)["late"]})
    return dict(architect=[opening, q.action("signal", name="focus-late")],
                late=[q.action("signal", name="progress"), q.action("yield"),
                      q.action("yield"), q.action("submit")])


def verify(path, result):
    history = History(path)
    events = list(history.events.values())

    def get(kind, role=None):
        return [r for r in events if r["kind"] == kind and (role is None or r["role"] == role)]

    grants_and_leases(path, history, get, result, LIMIT)
    orders = get("order")
    require(result["verified"] and result["revisions"] == 0 and
            all(r["decision"]["status"] == "scheduled" for r in orders), "Unexpected result")
    review, = [e for e in get("model_request", "architect") if e["purpose"] == "consult"]
    answer, = get("signal", "architect")
    require(answer["name"] == "focus-late" and answer["seconds"] > review["seconds"],
            "Unexpected planner decision")
    previous, seen = {}, []
    for order in orders:
        d = order["decision"]
        b = d["observations"]
        require(b["registers"] == 1 and order["observations"].get("measurements", {}) ==
                b.get("measurements", {}) == previous, "Incorrect state passed to policy")
        previous = {k: v for k, v in d.get("brief", {}).items() if k.startswith("save-")}
    for req in get("model_request"):
        if req["purpose"] == "author":
            continue
        order, = [e for e in orders if any(g["request"] == req["lease"]
                                          for g in e["decision"]["issued"])]
        decision = order["decision"]
        messages = load(path/(req["id"]+".json"))
        head = json.loads(messages[2]["content"])
        ex = head["experiment"]
        brief = ex["brief"]
        expected = dict(decision["brief"])
        if req["role"] != "architect":
            expected.pop("question", None)
            require("policy" not in head and "policy_sha256" in head, "Planning prompt reached worker")
        require(head["worker"] == req["role"] and brief == expected
                and ex["events"] == decision["observations"]["timeline"]
                and "clock" in head and "allocation" in head, "Divergent model context")
        if req == review:
            require("focus-NAME" in brief["question"] and
                    any(e["source"] == "late" and e["kind"] == "signal-progress"
                        for e in ex["events"]), "Missing progress in planner context")
        if req["role"] == "late" and order["seconds"] > answer["seconds"]:
            i = brief["owners"].index("late")
            require("reproducer" in brief["milestones"][i] and brief["states"][i] == "active",
                    "Worker missing the new milestone")
            seen.append(req["id"])
    require(seen, "No redirected model request")
    return dict(result, review=review["id"], redirected=seen, model_calls=0)


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    path.mkdir(mode=0o700)
    worker.check()
    with patch.object(q.control, "fixture_bridge", interpreter):
        result = q.solve(path, q.dry_meter(LIMIT), time.time()+240, CASE, "supervision",
                         delay=0, goal=goal, choice=choice, reporter=None, participants=participants,
                         transport="participant_transport.clj", agent=client())
    save(path/"result.json", result)
    receipt = verify(path, result)
    save(path/"audit.json", receipt)
    print("PASS", receipt)
