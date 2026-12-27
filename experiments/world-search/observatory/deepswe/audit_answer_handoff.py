"""Correlate a planner signal, the resulting Lain grant and a worker command."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from answer_handoff import ARM, CASE, LIMIT, SOURCE, goal, participants, q, require
from audit_arrival import verify_repair
from audit_checkpoint_flash import roles
from audit_concurrent_feedback import clients, streams
from audit_meter import packet, rows
from audit_questions import check_trace
from audit_worker import History, grants_and_leases, load, regression_notice
from dialogue import QUESTION, action_body, unique


def audit(root, *, answer=None):
    live = answer is None
    path = root/ARM
    history = History(path)
    events = list(history.events.values())

    def get(kind, role=None):
        return [r for r in events if r["kind"] == kind and (role is None or r["role"] == role)]

    result = load(root/"terminal.json")
    scripts = participants(CASE, ARM, answer, live=live)
    require(result == load(path/"result.json") and result["case"] == CASE+1 and
            result["arm"] == ARM and result["delay"] == 0 and load(path/"replies.json") == scripts,
            "Unexpected exercise")
    grants_and_leases(path, history, get, result, LIMIT)
    checks, jumps, winner, proof = verify_repair(path, CASE, get, result)
    orders = get("order")
    ddb = q.control.client("ddb", assembly=ARM)
    direct, = get("direct")
    opening, review, *other = get("model_request", "architect")
    require(orders[0]["source"] == ddb.initial and direct["proposal"] and direct["workers"] == ["right"]
            and orders[1]["source"] == SOURCE and orders[1]["decision"]["status"] == "scheduled"
            and all(o["library_sha256"] == sha256(ddb.library.encode()).hexdigest()
                    for o in orders if o.get("source")) and opening["purpose"] == "author"
            and review["purpose"] == "consult" and not other
            and history.owners[review["id"]] == history.owners[opening["id"]]
            and all(e["readers"] == [e["role"]] for e in get("evidence") if e["category"] == "shell"),
            "Unexpected opening, reviewer or shell visibility")

    def order_for(req):
        item, = [o for o in orders if any(g["request"] == req["lease"]
                                         for g in o["decision"].get("issued", []))]
        return item

    invitation = order_for(review)
    decision = invitation["decision"]
    question = decision["brief"]["question"]
    failure, jump = checks[0]["seconds"], jumps[0]["seconds"]
    require(roles(invitation) == ["tool", "architect"] and question in SOURCE
            and decision["alarm"] and decision["offer"]["wake-ms"] == 90000
            and failure <= jump <= invitation["seconds"] and
            not any(e["seconds"] <= invitation["seconds"] for e in get("signal")),
            "Missing automatic, concurrent review")
    signals = get("signal", "architect")
    require(len(signals) <= 1, "Duplicate planner answer")
    signal = signals[0] if signals else None
    if not live:
        require(signal and signal["name"] == answer, "Unexpected scripted answer")
    sent, received = clients(path, "request"), clients(path, "response")
    wires, cost = (streams(root, path) if live else
                   ([], dict(calls=0, tokens=0, wall=result["wall"], peak=0)))
    counts, records = Counter(), []
    for req in get("model_request"):
        role, key = req["role"], req["id"]
        fixture = scripts[role][counts[role]]
        counts[role] += 1
        if key == opening["id"] or role == "right":
            continue
        ctx, = [e for e in get("context", role) if e["request"] == key]
        end, = [e for e in events if e["kind"] in ("model_reply", "retired", "ignored")
                and e.get("request") == key]
        order = order_for(req)
        d = order["decision"]
        messages = load(path/(key+".json"))
        h = json.loads(messages[2]["content"])
        ex = h["experiment"]
        require(messages[1] == dict(role="user", content=goal(CASE))
                and h["worker"] == role and h["purpose"] == req["purpose"]
                and h["allocation"]["issued"] == roles(order)
                and ex["events"] == d["observations"]["timeline"] and ex.get("brief") == d.get("brief")
                and ctx["lease"] == req["lease"] == end["lease"]
                and order["seconds"] <= req["seconds"] <= ctx["seconds"] <= end["seconds"],
                "Decision or messages changed")
        if order == invitation or role == "late" and counts[role] == 1:
            ref = jumps[0]["digest"]
            notice = history.memory.recall(role, ref)
            require(h["policy"] == SOURCE and ref in ctx["projection"]["ids"]
                    and dict(role="user", content=notice) in messages[3:]
                    and json.loads(notice) == regression_notice(ref, "right"), "Missing failure context")
        if role == "architect":
            require(messages[0] == dict(role="system", content=QUESTION) and
                    ex["brief"]["question"] == question, "Wrong review protocol")
        record = dict(role=role, grant=order["seconds"], request=req["seconds"],
                      context=ctx["seconds"], reply=end["seconds"], terminal=end["kind"],
                      live=fixture == {"live":True}, turn=d["observations"]["turn"],
                      running=d["observations"]["roster"]["running"])
        if record["live"]:
            client = sent.pop(key)
            body = packet(client["request"], LIMIT)
            index, = [j for j,(wire,_) in enumerate(wires) if wire["body"] == body]
            wire, timing = wires.pop(index)
            reply = check_trace(client, received.pop(key), req, wire, LIMIT)
            require(messages == body["messages"] and ctx["projection"]["tokens"] == timing["prompt"]
                    and ctx["projection"]["reserve"] == LIMIT.output and
                    ctx["projection"]["limit"] == LIMIT.context, "Provider input mismatch")
            record.update(timing)
            if end["kind"] == "model_reply":
                require(end["usage"] == reply["usage"], "Unexpected provider usage")
                fixture = action_body(reply, True)[0]
        if end["kind"] == "model_reply":
            later = [e for e in events if e["role"] == role and e["seconds"] > end["seconds"]
                     and e["kind"] in ("intent","model_request")]
            intent = later[0] if later and later[0]["kind"] == "intent" else None
            if intent and intent["action"] != "invalid":
                parsed = json.loads(fixture["text"], object_pairs_hook=unique)
                require(parsed["action"] == intent["action"], "Action differs from model response")
                if role == "architect" and parsed["action"] == "signal":
                    require(signal and signal["name"] == parsed["name"]
                            and end["seconds"] <= signal["seconds"] <= intent["seconds"],
                            "Signal differs from reply")
                if "command" in parsed:
                    launch = next(e for e in get("launched", role) if e["seconds"] >= intent["seconds"])
                    require(launch["operation"] == parsed["command"], "Unexpected command")
                    record["command"] = launch["seconds"]
            record["action"] = intent["action"] if intent else None
        record["guided"] = bool(signal and signal["name"] == "late" and role == "late" and
            signal["seconds"] <= order["seconds"] and ex.get("brief", {}).get("next") and
            any(r["source"] == "architect" and r["kind"] == "signal-late" for r in ex["events"]))
        records.append(record)
    require(not sent and not received and not wires and cost["wall"] >= result["wall"]
            and cost["calls"] == sum(t["live"] for t in records), "Unmatched request or trace")
    first = next(t for t in records if t["role"] == "tool")
    planner, = [t for t in records if t["role"] == "architect"]
    require(first["grant"] == planner["grant"] == invitation["seconds"], "Different invitations")
    if live:
        cost["overlap"] = max(0, min(first["settled"], planner["settled"])
                              - max(first["start"], planner["start"]))
    if proof and first["terminal"] == "retired":
        ledger = rows(path, "leases.jsonl")
        sealed, = [e for e in ledger if e["action"] == "verified"]
        retired, = [e for e in ledger if e["action"] == "retired"]
        require(sealed["draining"] == sealed["cancel"] == [retired["receipt"]]
                and sealed["idle"] == LIMIT.slots-1 and retired["idle"] == LIMIT.slots
                and get("verified")[0]["proof"]["cancel"] == [get("model_request","tool")[0]["lease"]]
                and not get("launched", "tool") and first["start"] <= proof <= first["settled"]
                and first["settled"] <= first["reply"] <= cost["wall"], "Invalid release")
        cost["heldAfterProof"] = first["settled"] - proof
    late = next((t for t in records if t["role"] == "late"), {})
    if late.get("guided"):
        require("tool" in late["running"] and winner == "late" and late.get("command") and
                late["context"] <= late["command"] <= checks[-1]["seconds"] < proof,
                "Guidance missed its target")
    return dict(provider=cost, proof=proof, wall=result["wall"], patch=result.get("patch"),
                winner=winner, verified=result["verified"], grants=result["grants"],
                checks=[dict(role=c["role"], time=c["seconds"], passed=c["passed"]) for c in checks],
                jumps=[j["seconds"] for j in jumps], turns=records, failure=failure, jump=jump,
                question=question, plannerDelay=planner["context"]-jump, workerDelay=first["context"]-jump,
                signal=signal["name"] if signal else None, at=signal["seconds"] if signal else None,
                guided=late.get("guided",False), lateGrant=late.get("grant"), lateAction=late.get("command"),
                checkToLate=late["command"]-failure if late.get("command") else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--answer", choices=("late","tool"))
    args = parser.parse_args()
    print(json.dumps(audit(args.folder, answer=args.answer), indent=2))
