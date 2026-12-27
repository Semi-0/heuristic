"""Join the public Observatory timeline to supervised Lain offers.

Works on a growing journal or an audited replay. Roles, states, time and local
link positions are the only new data. No planner text or worker output here.
"""
from observe_pilot import ROLES, choose, count, ms, observation, project, records, require

STATES = ("idle", "active", "paused", "stopped", "expired", "outside")


def board(decision):
    brief = decision.get("brief") or {}
    if decision["status"] != "scheduled" or not {"owners", "states", "save-due-ms",
                                                   "planner-until-ms"} <= brief.keys():
        return None
    b = decision["observations"]
    now = count(b["clock"]["elapsed-ms"])
    old = b.get("measurements", {}).get("save-clock", [])
    until = count(brief["planner-until-ms"])
    roster = b["roster"]
    running = [choose(role, ROLES) for role in roster["running"]]
    pending = [choose(role, ROLES) for role in roster.get("retained", [])]
    review = "architect" in running
    due = count(old[3]) if review and len(old) >= 4 else 0
    late = bool(due and now >= due)
    tasks = []
    for role, state, deadline in zip(brief["owners"], brief["states"], brief["save-due-ms"], strict=True):
        tasks.append(dict(role=choose(role, ROLES), state=choose(state, STATES),
                          deadline=count(deadline)))
    require(1 <= len(tasks) <= 12 and len({t["role"] for t in tasks}) == len(tasks))
    return dict(sample=now, until=until, reviewExpired=late, tasks=tasks,
                running=running, queued=pending)


def annotate(journal, events):
    """Match by journal order and identity. Two grants can share a timestamp."""
    requests = {}
    waiting = {}
    previous = {}
    orders = iter(event for event in journal if event["kind"] == "order")
    calls = iter(event for event in journal if event["kind"] == "model_request")
    for pos, event in enumerate(events):
        if event["k"] == "request":
            raw = next(calls)
            require(raw["role"] == event["r"] and ms(raw["seconds"]) == event["t"])
            requests[raw["id"]] = (pos, raw.get("lease"))
        elif event["k"] == "order":
            raw = next(orders)
            d = raw["decision"]
            require(raw["role"] == event["r"] and ms(raw["seconds"]) == event["t"]
                    and event["granted"] == [x["role"] for x in d.get("issued", [])])
            if d["status"] == "scheduled" and raw.get("source"):
                previous = {}
            view = board(d)
            if view:
                for task in view["tasks"]:
                    old = previous.get(task["role"])
                    if old and old["state"] != task["state"]:
                        task["was"] = old["state"]
                previous = {task["role"]: task for task in view["tasks"]}
                event["supervision"] = view
            elif d["status"] == "scheduled":
                previous = {}
            for row in d.get("discarded", []):
                ref, lease = requests[row["id"]]
                require(d["status"] == "scheduled" and lease == row["lease"]
                        and lease[1] in d["observations"]["roster"]["retained"]
                        and lease[1] not in d["offer"]["team"] and ref not in waiting)
                waiting[ref] = pos
                event.setdefault("drops", []).append(ref)
        elif event["k"] in ("model_reply", "retired", "ignored"):
            key = event["request"]
            if key in waiting:
                require(event["k"] == "retired")
                event["droppedBy"] = waiting.pop(key)
    require(next(orders, None) is None and next(calls, None) is None)
    if events and events[-1]["k"] in ("verified", "unverified"):
        require(not waiting)
    return events


def snapshot(path):
    """Use only newline-terminated journal records, without consulting the provider."""
    journal = [observation(e) for e in records(path / "events.jsonl")]
    # The controlled transport sometimes estimates context size without billing.
    for event in journal:
        if "usage" in event and "total_tokens" not in (event["usage"] or {}):
            del event["usage"]
    return annotate(journal, project(journal, 0))
