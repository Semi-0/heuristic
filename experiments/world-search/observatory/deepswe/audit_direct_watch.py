"""Check a planner wake, worker receipt, deadline, accepted proof and release."""
from dataclasses import asdict
import json
from pathlib import Path
import sys

from audit_arrival import verify_repair
from audit_worker import History, grants_and_leases, load
from check_direct import CASE, LIMIT, PROFILE, pilot, recorded, require, scripts


def audit(prior, target):
    path = target/"session"
    result = load(path/"result.json")
    agent = pilot.client("ddb", assembly=PROFILE)
    # The first archived control wrote the client defaults in this file.
    # Check the effective limits independently against the actual lease and board.
    defaults = pilot.settings(agent, output=LIMIT.output)
    fixture = dict(defaults, limits=asdict(LIMIT))
    saved = load(path/"settings.json")
    require(result["verified"] and result["case"] == CASE+1 and result["arm"] == PROFILE
            and load(path/"replies.json") == scripts(CASE, PROFILE, recorded(prior))
            and saved in (fixture, defaults),
            "Inputs or solver changed")
    history = History(path)
    events = list(history.events.values())

    def get(kind, role=None):
        return [r for r in events if r["kind"] == kind and (role is None or r["role"] == role)]

    grants_and_leases(path, history, get, result, LIMIT)
    checks, jumps, winner, proof = verify_repair(path, CASE, get, result, fixed_first=False)
    opening, review, worker = get("model_request")
    require(winner == "late" and not jumps and len(checks) == 1 and
            [r["role"] for r in (opening, review, worker)] == ["architect", "architect", "late"]
            and review["purpose"] == "consult" and not result["revisions"],
            "Unexpected grants, intervention or proof")
    direct, = get("direct")
    launch, = get("launched")
    timer, = get("timer")
    signal, = get("signal")
    arrived, = get("arrived")
    output, = get("output")
    require(direct["workers"] == ["late"] and launch["operation"] == "coral"
            and signal["role"] == "architect" and signal["name"] == "hint-late"
            and launch["role"] == arrived["role"] == output["role"] == "late"
            and timer["delay"] == 60000, "Changed command, alarm or sender")
    orders = get("order")
    budget = orders[0]["decision"]["observations"]
    require(budget["calls-free"] == budget["remaining"] == LIMIT.calls and
            budget["capacity"] == LIMIT.slots and budget["tokens-free"] == LIMIT.tokens,
            "Unexpected effective resource limits")
    first = orders[1]["decision"]
    at = first["observations"]["clock"]
    start = int(launch["seconds"]*1000)
    due = min(start+900000, at["elapsed-ms"]+at["remaining-ms"])
    require(orders[0]["source"] == agent.initial and
            all(r["decision"]["status"] == "scheduled" for r in orders)
            and not first["issued"] and not first["observations"]["roster"]["ready"]
            and first["await-idle"] and first["alarm"] and first["from-sample"]
            and first["wake-ms"] == 60000 and first["offer"]["team"] == ["late"]
            and at["elapsed-ms"]-start == at["workers"]["late"]["tool-ms"]
            and all(r["decision"]["brief"]["save-due-ms"] == [0,0,0,due] for r in orders[1:]),
            "Watch missing, changed the team or reset a deadline")

    def header(req):
        messages = load(path/(req["id"]+".json"))
        return json.loads(messages[2]["content"]), messages[3:]

    board, _ = header(review)
    recipient, feedback = header(worker)
    note = "Share partial evidence and your next check"
    require(board["experiment"]["brief"]["question"] and
            board["clock"]["workers"]["late"]["tool-ms"] >= 60000 and
            recipient["experiment"]["brief"]["replies"] == ["","","",note] and
            dict(role="user",content=history.memory.recall("late",output["ref"])) in feedback,
            "The planner or worker did not see the expected evidence")
    context, = [r for r in get("context") if r["request"] == review["id"]]
    sequence = [direct, launch, orders[1], timer, review, context, signal, arrived, output, worker]
    times = [r["seconds"] for r in sequence]
    require(times == sorted(times) and times[-1] < proof and
            timer["seconds"]*1000 >= at["elapsed-ms"]+60000-1,
            "Review absent, premature or too late")
    return dict(result, effectiveLimits=fixture["limits"], savedDefaults=saved != fixture,
                proof=proof, launched=launch["seconds"], sample=at["elapsed-ms"],
                due=due, timer=timer["seconds"], review=context["seconds"], hint=signal["seconds"],
                arrived=arrived["seconds"], worker=worker["seconds"], orders=len(orders),
                orderSeconds=sum(r["elapsed"] for r in orders))


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])), indent=2))
