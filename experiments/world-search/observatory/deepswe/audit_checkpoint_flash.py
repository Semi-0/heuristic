"""Reconcile local checkpoint sessions with their actual Flash traffic, offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

from audit_arrival import verify_repair
from audit_questions import trace as provider_trace
from audit_review import account
from audit_worker import History, check_supply, grants_and_leases, load, regression_notice
from checkpoint_flash import ARMS, LIMIT, goal, options, order, participants, q, require
from dialogue import CONSULT, action_body, parse


def roles(event):
    return [r["role"] for r in event["decision"].get("issued", [])]


def review(path, i, history, get, ddb, req, jump, wire, cost):
    messages = load(path/(req["id"]+".json"))
    header = json.loads(messages[2]["content"])
    invitation, = [e for e in get("order") if any(
        item["request"] == req["lease"] for item in e["decision"].get("issued", []))]
    dec = invitation["decision"]
    ctx, = [e for e in get("context", "architect") if e["request"] == req["id"]]
    projection = ctx["projection"]
    ref = jump["digest"]
    notice = history.memory.recall("architect", ref)
    require(messages == wire["body"]["messages"] == [
                dict(role="system", content=CONSULT), dict(role="user", content=goal(i)),
                dict(role="user", content=messages[2]["content"]), dict(role="user", content=notice)]
            and json.loads(notice) == regression_notice(ref, "right")
            and header["history"] == dict(count=1, recent=[dict(id=ref, kind="refutation")])
            and projection["ids"] == [ref] and projection["status"] == "ready"
            and projection["tokens"] == cost["prompt"] and projection["reserve"] == LIMIT.output
            and projection["limit"] == LIMIT.context, "Missing or changed refutation in provider request")
    experiment = header["experiment"]
    require(req["purpose"] == header["purpose"] == "consult" and header["worker"] == "architect"
            and header["policy"] == ddb.initial and header["plan_reference"] == ddb.author
            and header["remaining"] == LIMIT.calls-4 and header["revisions"] == 0
            and header["allocation"]["issued"] == roles(invitation) == ["right", "architect"]
            and experiment["brief"] == dec["brief"] and dec["brief"]["reason"] == "event"
            and header["clock"] == dec["observations"]["clock"]
            and experiment["events"] == dec["observations"]["timeline"]
            and [(e["kind"],e["source"]) for e in experiment["events"]] ==
                [("open","session"), ("refutation","right")]
            and jump["seconds"] <= invitation["seconds"] <= req["seconds"] <= ctx["seconds"],
            "Unmatched review or event window")
    reply = provider_trace(path, req, wire, limits=LIMIT)
    terminal, = [r for kind in ("model_reply", "retired", "ignored")
                 for r in get(kind,"architect") if r["request"] == req["id"]]
    deadline = dec["brief"]["review-until-ms"]/1000
    require(dec["observations"]["clock"]["elapsed-ms"]+300000 == dec["brief"]["review-until-ms"],
            "Unexpected review deadline")
    withdrawn = [e for e in get("order") if req["lease"] in e["decision"].get("cancel",[])]
    withdrawal = drain = None
    if withdrawn:
        stop, = withdrawn
        withdrawal = stop["seconds"]
        drain = terminal["seconds"] - withdrawal
        require(terminal["kind"] == "retired" and drain >= 0
                and any(deadline <= event["seconds"] <= withdrawal for event in get("timer")),
                "Unmatched reviewer withdrawal")
    intents = get("intent", "architect")
    changes = get("order", "architect")
    require(ctx["seconds"] <= terminal["seconds"] and terminal["lease"] == req["lease"],
            "Unmatched reviewer response")
    decision = terminal["kind"]
    if decision == "model_reply":
        body, _ = action_body(reply, True)
        action = parse(body, ["yield", "revise", "invalid"])
        require(terminal["usage"] == reply["usage"] and intents[0]["action"] == action["action"]
                and terminal["seconds"] <= intents[0]["seconds"]
                and all(e["action"] == "yield" for e in intents[1:]), "Unexpected planner action")
        decision = "truncated" if reply["truncated?"] else action["action"]
    else:
        require(not intents, "A discarded answer affected the plan")
    require(len(changes) == int(decision == "revise"), "Unrequested or missing policy change")
    digest = None
    adopted = False
    if changes:
        change, = changes
        require(change["source"] == action["source"] and change["seconds"] >= intents[0]["seconds"]
                and change["decision"]["status"] in ("scheduled", "invalid"), "Changed author proposal")
        digest = sha256(change["source"].encode()).hexdigest()
        adopted = change["decision"]["status"] == "scheduled"
    return dict(action=decision, admitted=adopted, sourceDigest=digest, request=req["seconds"],
                deadline=deadline, withdrawal=withdrawal, drain=drain,
                context=ctx["seconds"], response=terminal["seconds"], finish=wire["finish"],
                reasoning=wire["usage"]["completion_tokens_details"]["reasoning_tokens"],
                feedbackToContext=ctx["seconds"]-jump["seconds"])


def trial(path, i, arm, owners, charges):
    history = History(path)
    def get(kind, role=None):
        return [r for r in history.events.values() if r["kind"] == kind
                and (role is None or r["role"] == role)]
    result = load(path/"result.json")
    require(result["arm"] == arm and result["case"] == i+1 and result["delay"] == 0
            and load(path/"replies.json") == participants(i, arm, None), "Unexpected fixture")
    grants_and_leases(path, history, get, result, LIMIT)
    ddb = q.control.client("ddb", assembly=arm)
    orders = get("order")
    direct, = get("direct")
    first, *reviews = get("model_request","architect")
    require(orders[0]["source"] == ddb.initial and first["purpose"] == "author"
            and all(e["library_sha256"] == sha256(ddb.library.encode()).hexdigest()
                    for e in orders if e.get("source"))
            and direct["workers"] == ["right"] and not get("signal") and not get("launched","architect")
            and all(history.owners[e["id"]] == history.owners[first["id"]] for e in reviews)
            and all(e["operation"] == options(i)[e["role"]] for e in get("launched"))
            and all(e["readers"] == [e["role"]] for e in get("evidence") if e["category"] == "shell"),
            "Policy, opening candidate or private evidence changed")
    checks, jumps, winner, proof = verify_repair(path, i, get, result)
    details = dict(action="none", admitted=False, sourceDigest=None)
    cost, wire = account(path, bool(reviews), owners, charges, limits=LIMIT, allow_withdrawal=True)
    require(result["wall"] <= cost["total"], "Close time precedes result")
    if reviews:
        details = review(path, i, history, get, ddb, reviews[0], jumps[0], wire, cost)
    else:
        require(not any((path/"traces").glob("*/*.json.gz")), "Unexpected model trace")
    require((arm == "checkpoint") == bool(reviews) and (not proof or result["revisions"] == 1)
            and (not proof or details["admitted"]), "Unexpected trigger or promotion")
    requests = [r for r in get("model_request") if r["role"] in ("tool","late")]
    groups = [roles(o) for o in orders if any(r in ("tool","late") for r in roles(o))]
    require([r["role"] for r in requests] == [r for g in groups for r in g if r in ("tool","late")]
            and (not requests or (details["admitted"] and details["response"] <= requests[0]["seconds"])),
            "Unattributed replacement grants")
    jump = jumps[0]["seconds"]
    gap = requests[0]["seconds"] - jump if requests else None
    return dict(case=i+1, arm=arm, title=q.CASES[i][0], wall=cost.pop("total"), **cost, **details,
                jump=jump, firstDigest=checks[0]["digest"], groups=groups,
                feedbackToGrant=gap, grants=result["grants"], invitations=len(reviews),
                backjumps=len(jumps), checks=[e["role"] for e in checks], winner=winner,
                proof=proof, verified=bool(proof), patch=result.get("patch"), solver=result["wall"],
                policy=sum(e["elapsed"] for e in orders))


def audit(root):
    terminal = load(root/"terminal.json")
    require(len(terminal) == len(q.CASES) == 5, "Incomplete session list")
    charges, owners, pairs = {}, set(), []
    for i, record in enumerate(terminal):
        require(tuple(record) == order(i), "Changed pair order")
        pair = {}
        for arm in record:
            path = root/str(i+1)/arm
            require(record[arm] == load(path/"result.json"), "Changed terminal result")
            pair[arm] = trial(path, i, arm, owners, charges)
        require(len({r["firstDigest"] for r in pair.values()}) == 1, "Mismatched first candidates")
        pairs.append(pair)
    check_supply(root, charges, owners=10, limits=LIMIT, accounts=owners)
    totals = {}
    for arm in ARMS:
        sessions = [p[arm] for p in pairs]
        stats = {k:sum(r[k] for r in sessions) for k in
                 ("verified","calls","tokens","grants","admitted","invitations","backjumps")}
        stats.update(withdrawals=sum(r.get("withdrawal") is not None for r in sessions),
                     outputLimit=sum(r.get("finish")=="length" for r in sessions),
                     dispatched=sum(bool(r["groups"]) for r in sessions),
                     parallel=sum(any(len(g)>1 for g in r["groups"]) for r in sessions))
        for key in ("wall","feedbackToContext","feedbackToGrant","proof","inference","policy","drain"):
            values = [r[key] for r in sessions if r.get(key) is not None]
            if values:
                stats[key] = dict(n=len(values), mean=mean(values), median=median(values),
                                  minimum=min(values), maximum=max(values))
        totals[arm] = stats
    return dict(totals=totals, matched=sum(bool(p[ARMS[0]]["patch"]) and
                p[ARMS[0]]["patch"] == p[ARMS[1]]["patch"] for p in pairs), pairs=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(audit(parser.parse_args().root), indent=2))
