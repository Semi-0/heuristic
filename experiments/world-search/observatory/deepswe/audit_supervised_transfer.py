"""Check a recorded supervisory transfer against grants, DDB and provider traces."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys

from audit_arrival import verify_repair
from audit_concurrent_feedback import clients, streams
from audit_meter import packet
from audit_questions import check_trace
from audit_worker import History, grants_and_leases, load, regression_notice
from dialogue import QUESTION, action_body, unique
from supervised_transfer import ARM, CASE, LIMIT, SOURCE, client, goal, participants, require


def audit(root, *, live, original=None):
    path = root / ARM
    result = load(root/"terminal.json")
    scripts = participants(CASE, ARM, "late", live=live)
    ddb = client()
    program, library = SOURCE, ddb.library
    if original is not None:
        program, library = original["program"], original["library"]
        opening = scripts["architect"][0]
        body = json.loads(opening["text"])
        require(body["source"] == SOURCE, "Missing source in opening")
        opening["text"] = json.dumps(dict(body, source=program))
    require(result == load(path/"result.json") and result["case"] == CASE+1
            and result["arm"] == ARM and result["delay"] == 0
            and load(path/"replies.json") == scripts, "Changed exercise")
    history = History(path)
    events = list(history.events.values())

    def get(kind, role=None):
        return [r for r in events if r["kind"] == kind and (role is None or r["role"] == role)]

    grants_and_leases(path, history, get, result, LIMIT)
    checks, jumps, winner, proof = verify_repair(path, CASE, get, result)
    orders = get("order")
    direct, = get("direct")
    require(orders[0]["source"] == ddb.initial and direct["proposal"] and direct["workers"] == ["right"]
            and orders[1]["source"] == program and orders[1]["decision"]["status"] == "scheduled"
            and all(o["library_sha256"] == sha256(library.encode()).hexdigest()
                    for o in orders if o.get("source"))
            and all(e["readers"] == [e["role"]] for e in get("evidence") if e["category"] == "shell"),
            "Unexpected declaration, start or shell visibility")
    opening, review, *_ = get("model_request", "architect")
    require(history.owners[review["id"]] == history.owners[opening["id"]], "Different reviewer")
    decisions = {}
    saved = {}
    withdrawals = []
    discarded = []
    for order in orders:
        d = order["decision"]
        if d["status"] != "scheduled":
            require(d["status"] in ("consume", "invalid", "exhausted"), "Unexpected order")
            continue
        b = d["observations"]
        require(b["registers"] == 1 and order["observations"].get("measurements", {}) ==
                b.get("measurements", {}) == ({} if order.get("source") else saved),
                "Incorrect checkpoint or replay observations")
        cols = {k: v for k, v in d.get("brief", {}).items() if k.startswith("save-")}
        width = max(map(len, cols.values()), default=0)
        saved = {k: v + [0]*(width-len(v)) for k, v in cols.items()}
        for grant in d["issued"]:
            decisions[tuple(grant["request"])] = order
        for row in d.get("discarded", []):
            require(row["lease"][1] in b["roster"]["retained"] and
                    row["lease"][1] not in d["offer"]["team"], "Unjustified discard")
            discarded.append(dict(row, at=order["seconds"]))
        for lease in d["cancel"]:
            withdrawals.append(dict(lease=lease, at=order["seconds"], turn=b["turn"]))

    def grant(req):
        return decisions[tuple(req["lease"])]

    first = grant(review)["decision"]
    require([g["role"] for g in first["issued"]] == ["architect", "tool"]
            and first["brief"]["states"] == ["stopped", "active", "idle"]
            and first["offer"]["wake-ms"] == 120000 and first["from-sample"]
            and review["purpose"] == "consult" and not any(
                e["seconds"] <= review["seconds"] for e in get("signal")), "Missing automatic review")
    wires, cost = (streams(root, path) if live else
                   ([], dict(calls=0, tokens=0, peak=0, wall=result["wall"])))
    sent, received = clients(path, "request"), clients(path, "response")
    counts, records = Counter(), []
    signals = get("signal", "architect")
    signal = signals[0] if signals else None
    for req in get("model_request"):
        role, key = req["role"], req["id"]
        fixture = scripts[role][counts[role]]
        counts[role] += 1
        ctx, = [e for e in get("context", role) if e["request"] == key]
        end, = [e for e in events if e["kind"] in ("model_reply", "retired", "ignored")
                and e.get("request") == key]
        order = grant(req)
        d = order["decision"]
        require(ctx["lease"] == req["lease"] == end["lease"] and
                order["seconds"] <= req["seconds"] <= ctx["seconds"] <= end["seconds"],
                "Nonmonotone context or wrong lease")
        if req == opening or role == "right":
            continue
        messages = load(path/(key+".json"))
        head = json.loads(messages[2]["content"])
        ex = head["experiment"]
        brief = d.get("brief")
        scoped = brief and "plan-readers" in brief and role not in brief["plan-readers"]
        if scoped:
            brief = {k:v for k,v in brief.items() if k != "question"}
            if result["revisions"] == 1:
                require("policy" not in head and head.get("policy_sha256") ==
                        sha256(program.encode()).hexdigest() and first["brief"]["question"]
                        not in messages[2]["content"], "Planner question in worker context")
        require(messages[1] == dict(role="user", content=goal(CASE)) and head["worker"] == role
                and head["purpose"] == req["purpose"] and ex.get("brief") == brief
                and ex["events"] == d["observations"]["timeline"], "Divergent model context")
        if req == review:
            require(messages[0] == dict(role="system", content=QUESTION), "Wrong planner protocol")
        ref = jumps[0]["digest"]
        if counts[role] == 1 or req == review:
            notice = history.memory.recall(role, ref)
            require(ref in ctx["projection"]["ids"] and dict(role="user",content=notice) in messages[3:]
                    and json.loads(notice) == regression_notice(ref,"right"), "Rejection missing")
        rec = dict(role=role, key=key, lease=req["lease"], grant=order["seconds"], context=ctx["seconds"],
                   end=end["seconds"], terminal=end["kind"], live=fixture == {"live":True},
                   turn=d["observations"]["turn"], states=ex.get("brief",{}).get("states"))
        if rec["live"]:
            source = sent.pop(key)
            body = packet(source["request"], LIMIT)
            index, = [j for j,(wire,_) in enumerate(wires) if wire["body"] == body]
            wire, timing = wires.pop(index)
            reply = check_trace(source, received.pop(key), req, wire, LIMIT)
            require(messages == body["messages"] and ctx["projection"]["tokens"] == timing["prompt"]
                    and ctx["projection"]["reserve"] == LIMIT.output and
                    ctx["projection"]["limit"] == LIMIT.context, "Provider input mismatch")
            rec.update(timing)
            if end["kind"] == "model_reply":
                require(end["usage"] == reply["usage"], "Unexpected provider usage")
                fixture = action_body(reply, True)[0]
        if end["kind"] == "model_reply":
            after = [e for e in events if e["role"] == role and e["seconds"] > end["seconds"]
                     and e["kind"] in ("intent","model_request")]
            intent = after[0] if after and after[0]["kind"] == "intent" else None
            if intent and intent["action"] != "invalid":
                parsed = json.loads(fixture["text"], object_pairs_hook=unique)
                require(parsed["action"] == intent["action"], "Action differs from reply")
                if req == review and parsed["action"] == "signal":
                    require(signal and signal["name"] == parsed["name"]
                            and end["seconds"] <= signal["seconds"] <= intent["seconds"],
                            "Signal differs from reply")
                if "command" in parsed:
                    launch = next(e for e in get("launched", role) if e["seconds"] >= intent["seconds"])
                    require(launch["operation"] == parsed["command"], "Unexpected command")
                    rec["command"] = launch["seconds"]
            rec["action"] = intent["action"] if intent else None
        rec["directed"] = bool(signal and signal["name"] in ("late","both") and role == "late"
            and signal["seconds"] <= order["seconds"] and (scoped or head["policy"] == program)
            and any(r["source"] == "architect" and r["kind"] == "signal-"+signal["name"] for r in ex["events"])
            and not any(e["seconds"] < order["seconds"] for e in get("backjump","tool")))
        records.append(rec)
    require(not sent and not received and not wires and cost["wall"] >= result["wall"]
            and cost["calls"] == sum(t["live"] for t in records), "Unmatched request or trace")
    planner = next(t for t in records if t["key"] == review["id"])
    tool = next(t for t in records if t["role"] == "tool")
    late = next((t for t in records if t["role"] == "late"), {})
    if live:
        cost["overlap"] = max(0, min(tool["settled"], planner["settled"])
                              - max(tool["start"], planner["start"]))
        if proof:
            cost["heldAfterProof"] = max(0, max(t["settled"] for t in records if t["live"])-proof)
    for item in withdrawals:
        receipt, = [t for t in records if t["lease"] == item["lease"]]
        require(receipt["terminal"] == "retired" and receipt["end"] >= item["at"] and
                not receipt.get("command"), "Withdrawn reply took effect")
    for item in discarded:
        done, = [t for t in records if t["key"] == item["id"] and t["lease"] == item["lease"]]
        require(done["terminal"] == "retired" and done["end"] >= item["at"] and not done.get("command"),
                "Queued command reached a worker")
    post_stop = [e["seconds"] for e in get("launched", "tool") if any(
        o["seconds"] < e["seconds"] and o["decision"].get("brief",{}).get("states",[])[1:2] == ["stopped"]
        for o in orders)]
    return dict(provider=cost, proof=proof, wall=result["wall"], grants=result["grants"],
                winner=winner, verified=result["verified"], withdrawals=withdrawals,
                afterStop=post_stop, discarded=discarded, orderSeconds=sum(o["elapsed"] for o in orders),
                checks=[dict(role=c["role"],time=c["seconds"],passed=c["passed"]) for c in checks],
                jumps=[j["seconds"] for j in jumps], turns=records, directed=late.get("directed", False),
                signal=signal["name"] if signal else None, at=signal["seconds"] if signal else None,
                plannerDelay=planner["context"]-jumps[0]["seconds"],
                workerDelay=tool["context"]-jumps[0]["seconds"])


if __name__ == "__main__":
    root = Path(sys.argv[1])
    saved = load(Path(sys.argv[2])) if len(sys.argv) > 2 else None
    print(json.dumps(audit(root, live=(root/"supply").exists(), original=saved), indent=2))
