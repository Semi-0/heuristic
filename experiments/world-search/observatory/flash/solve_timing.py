"""Disjoint wall time from a saved Flash journal and its transport records."""
from collections import Counter, defaultdict
from math import isclose, isfinite
from statistics import median


def summarize(seconds):
    return dict(count=len(seconds), total=sum(seconds), maximum=max(seconds, default=None),
                median=median(seconds) if seconds else None)


def handoff(events, traces, result):
    """Follow only the winning role, starting at its first pass of the submitted bytes."""
    if not result["ready"]:
        return None
    winner = [e for e in events if e["role"] == result["winner"]]
    key = result["candidate"]
    current, first_pass, first_winner, passed = {}, None, None, None
    for e in events:
        role = e["role"]
        if e["kind"] == "observation":
            current[role] = e["candidate"]
        elif e["kind"] == "policy" and e["decision"]["effect"] in ("verified","deliver"):
            if first_pass is None:
                first_pass = (role, current[role], e["seconds"])
            if role == result["winner"]:
                if first_winner is None:
                    first_winner = current[role]
                if current[role] == key:
                    passed = e
                    break
    if passed is None:
        raise ValueError("Missing selected public pass")
    first = winner.index(passed)
    evidence = dict(firstRoleWon=first_pass[0] == result["winner"], firstBytesWon=first_pass[1] == key,
                    winnerFirstBytesWon=first_winner == key, firstToSelected=passed["seconds"] - first_pass[2])
    total = result["seconds"] - passed["seconds"]
    if passed["decision"]["effect"] == "deliver":
        # A submission can itself cause verification. There is no later model turn.
        return dict(total=total, passOnSubmission=True, **evidence)
    ready = max(i for i, e in enumerate(winner) if e["kind"] == "ready" and e["candidate"] == key)
    after = winner[first+1:ready]
    calls = [e for e in after if e["kind"] == "model_request"]
    if not calls or not after or after[-1]["kind"] != "model_response" or after[-1]["request"] != calls[-1]["id"]:
        raise ValueError("No matching submission reply")
    transport = [traces[e["id"]] for e in calls]
    requests = [r["request"]["request"]["messages"] for r in transport]
    durations = [(r["response"]["atMs"]-r["request"]["atMs"])/1000 for r in transport]
    # Monotonic event times bracket the same-host, millisecond-resolution traces.
    # Leave any rounding residual in the non-transport interval.
    before_first = calls[0]["seconds"] - passed["seconds"]
    in_driver = winner[ready]["seconds"] - calls[0]["seconds"] - sum(durations)
    if in_driver < -.1 or min(durations) < 0:
        raise ValueError("Submission calls exceed the elapsed window")
    clue = "All four public groups passed. Reply with the single word ready to submit."
    feedback = next((e["text"] for e in after if e["kind"] == "feedback"), None)
    delivered = bool(feedback and clue in feedback and
                     requests[0][-1] == dict(role="user", content=feedback))
    return dict(total=total, passOnSubmission=False, passFeedbackInNextPrompt=delivered, **evidence,
                extraCalls=len(calls)-1, extraCommands=sum(e["kind"] == "command" for e in after),
                extraEdits=sum(e["kind"] == "observation" and e["changed"] for e in after),
                firstDispatch=before_first, extraTransport=sum(durations[:-1]),
                submitTransport=durations[-1], outsideTransport=in_driver,
                submitToFreeze=result["seconds"]-winner[ready]["seconds"])


def measure(events, traces, result):
    """Match client-side trace spans, allowing for millisecond wall clock rounding.

    A call outstanding at selection can have a terminal trace after selection.
    Requests without a terminal trace are censored there and counted explicitly.
    A finished but unconsumed reply does not keep a transport interval open.
    """
    t0 = events[0]["start"]
    setup = next(e["seconds"] for e in events if e["kind"] == "model_request")
    selection, = [e["seconds"] for e in events if e["kind"] == "selection"]
    closed = events[-1]["seconds"]
    freeze, graded = result["seconds"], result["includingGrading"]
    if not 0 <= setup <= selection <= closed <= freeze <= graded:
        raise ValueError("Invalid solve clock")
    changes = defaultdict(Counter)
    changes[setup]
    changes[selection]
    receipt_times, return_delays, next_request = {}, [], []
    previous_reply, operations = {}, {}
    missing = censored = late = 0

    def span(kind, start, end):
        if not isfinite(start) or not isfinite(end) or start > end:
            raise ValueError("Invalid interval for " + kind)
        start, end = max(setup, start), min(selection, end)
        if end > start:
            changes[start][kind] += 1
            changes[end][kind] -= 1

    for e in events:
        k, role, t = e["kind"], e["role"], e["seconds"]
        if k == "model_request":
            trace = traces.get(e["id"])
            if not trace:
                missing += 1
                continue
            start = trace["request"]["atMs"] / 1000 - t0
            if start < t - .1:
                raise ValueError("Transport predates dispatch")
            terminal = trace.get("response") or trace.get("failure")
            if terminal:
                end = terminal["atMs"] / 1000 - t0
                receipt_times[e["id"]] = end
            else:
                censored += 1
                end = max(start, selection)
            late += start >= selection
            span("author" if role == "architect" else "solver", start, end)
            if role in previous_reply:
                next_request.append(max(0, start - previous_reply.pop(role)))
        elif k == "model_response":
            delay = t - receipt_times[e["request"]]
            if delay < -.1:
                raise ValueError("Driver consumed a reply before its transport record")
            return_delays.append(max(0, delay))
            if role != "architect":
                previous_reply[role] = t
        elif k in ("order", "policy"):
            span("policy", t-e["elapsed"], t)
        elif k in ("command", "check", "observation", "receipt"):
            key = (role, e.get("candidate"), e.get("port")) if k in ("check","receipt") else (role,)
            if k in ("command", "check"):
                if key in operations:
                    raise ValueError("Tool started twice without a receipt")
                operations[key] = t
            else:
                if key not in operations:
                    raise ValueError("Tool result without matching request")
                span("tool", operations.pop(key), t)
    for start in operations.values():
        span("tool", start, selection)

    # Count each second once. Also retain intersections for interpreting policy
    # cost and concurrency. Pending tool intervals include receipt processing.
    wall = dict(setup=setup, solverOnly=0, authorOnly=0, authorAndSolver=0,
                toolsWithoutModel=0, policyAlone=0, other=0, shutdown=closed-selection,
                finalPublic=freeze-closed, afterFreeze=graded-freeze)
    overlap = dict(parallelSolvers=0, parallelTools=0, policyWithModel=0, policyWithToolsOnly=0,
                   policyAfterSetup=0, toolsWithModel=0)
    active = Counter()
    last = setup
    for at in sorted(changes):
        dt = at-last
        solver, author, tool, policy = (active[k] for k in ("solver","author","tool","policy"))
        if solver and author:
            key = "authorAndSolver"
        elif solver:
            key = "solverOnly"
        elif author:
            key = "authorOnly"
        elif tool:
            key = "toolsWithoutModel"
        elif policy:
            key = "policyAlone"
        else:
            key = "other"
        wall[key] += dt
        if solver > 1:
            overlap["parallelSolvers"] += dt
        if tool > 1:
            overlap["parallelTools"] += dt
        if tool and (author or solver):
            overlap["toolsWithModel"] += dt
        if policy:
            overlap["policyAfterSetup"] += dt
            if author or solver:
                overlap["policyWithModel"] += dt
            elif tool:
                overlap["policyWithToolsOnly"] += dt
        active.update(changes[at])
        last = at
    if not isclose(sum(wall.values()), graded, abs_tol=1e-6) or any(active.values()):
        raise ValueError("Solve timeline does not balance")
    return dict(wall=wall, overlap=overlap, missingRequests=missing, openTraces=censored,
                startedAfterSelection=late, transportToDriver=summarize(return_delays),
                solverReplyToNextRequest=summarize(next_request), handoff=handoff(events, traces, result))
