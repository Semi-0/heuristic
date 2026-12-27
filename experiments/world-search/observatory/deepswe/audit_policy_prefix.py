"""Read the SCC archive and, optionally, the separate single-author receipt.

Only the first public scheduling prefix is given to Flash. The rest of the
record and the private diagnostic references are for offline measurement.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from audit_meter import encode, packet, read, rows
from audit_provider import check_supply, load
from audit_questions import check_trace
from audit_review import account
from journal_tree import History
from meter import decode_limits
from policy_prefix import ARM, LIMIT, ROLE, ROLES, client, declaration, prefix, prompt, require


def historical(journal):
    require(journal.name == "events.jsonl", "Expected a solve journal")
    history = History(journal.parent)
    events = list(history.events.values())
    meter = rows(journal.parent.parent, "meter.jsonl")
    limits = decode_limits(meter[0]["limits"])
    def by(kind):
        return {r["id"]: r for r in meter if r["event"] == kind}
    held, paid = by("reserve"), by("settle")
    counted = {e["digest"]: e["id"] for e in meter if e["event"] == "count"}
    packets = {}
    billing = {}
    for path in (journal.parent/"model-traces").glob("*/*.request.json.gz"):
        sent = read(path)
        key = sent["requestId"]
        require(key not in packets, "Duplicate request trace")
        body = packet(sent["request"], limits)
        billing[key] = counted[sha256(encode(body)).hexdigest()]
        packets[key] = body["messages"]
    require(len(held) == len(packets) == len(counted) and set(held) == set(billing.values())
            and set(packets) == {e["id"] for e in events if e["kind"] == "model_request"},
            "Incomplete request traces")
    require(all(x["seconds"] <= y["seconds"] for x, y in zip(events, events[1:])),
            "Non-monotonic journal")
    orders = [e for e in events if e["kind"] == "order" and e["decision"].get("observations")]
    planners = [e for e in events if e["kind"] == "model_request" and e["role"] == ROLE]
    data = []
    for i, fault in enumerate(events):
        if fault.get("category") != "diagnostic" or fault.get("fault") != "invalid-action":
            continue
        role, start = fault["role"], fault["seconds"]
        require(fault["readers"] == [role] and role in ROLES, "Changed evidence visibility")
        following = [e for e in events[i+1:] if e["role"] == role]
        def first(kind):
            return next((e for e in following if e["kind"] == kind), None)
        def delta(e):
            return e["seconds"] - start if e else None
        req, ctx, reply, launch = map(first, ("model_request", "context", "model_reply", "launched"))
        message = history.memory.recall(role, fault["ref"])
        require(packets[req["id"]][-1] == dict(role="user", content=message),
                "Diagnostic absent from actual request")
        order = next(o for o in orders if any(g["request"] == req["lease"]
                     for g in o["decision"].get("issued", [])))
        board = order["decision"]["observations"]
        public, = [r for r in board["timeline"] if r["id"] == fault["observation"]]
        require(public["source"] == role and public["kind"] == fault["fault"]
                and first("intent")["action"] == "invalid" and ctx["request"] == req["id"]
                and fault["ref"] in ctx["projection"]["ids"]
                and 0 <= delta(order) <= delta(req) <= delta(ctx)
                and (not reply or (reply["request"] == req["id"] and delta(ctx) <= delta(reply)))
                and (not launch or reply and delta(reply) <= delta(launch)), "Broken diagnostic chain")
        # A repeat rejection starts a new interval. Never count the same
        # command as a direct recovery from two different rejected actions.
        intents = [e for e in following if e["kind"] == "intent"]
        action = intents[1]["action"] if len(intents) > 1 else None
        if action == "invalid":
            require(not launch or delta(intents[1]) < delta(launch), "Unexpected early command")
            launch = None
        else:
            require((action == "inspect" and launch and delta(intents[1]) <= delta(launch))
                    or (not action and not reply and not launch), "Unexpected follow-up")
        later = next((p for p in planners if p["seconds"] > start), None)
        uid = billing[req["id"]]
        require(bool(reply) == (uid in paid) and held[uid]["prompt"] == ctx["projection"]["tokens"],
                "Unmatched meter receipt")
        occupied = paid[uid]["seconds"] - held[uid]["seconds"] if reply else None
        if reply:
            require(0 < occupied <= delta(reply) - delta(ctx)
                    and paid[uid]["completion"] == reply["usage"]["completion_tokens"],
                    "Invalid charge interval")
        data.append(dict(id=public["id"], role=role, turn=board["turn"], start=start,
                         allocation=delta(order), context=delta(ctx), reply=delta(reply),
                         provider=occupied, action=action, launch=delta(launch), planner=delta(later)))
    require(len(data) == 9 and len(planners) == 1 and planners[0]["purpose"] == "author"
            and not any(d["planner"] for d in data), "Unexpected SCC history")
    # Use one clock for the latency measurements. The policy sees its own
    # monotonic board and timeline clocks, which have different origins.
    def summary(name):
        values = [d[name] for d in data if d[name] is not None]
        return dict(n=len(values), median=median(values), minimum=min(values), maximum=max(values))
    n = next(i for i, o in enumerate(orders)
             if o["decision"]["observations"]["turn"] == data[0]["turn"])
    excerpt = []
    for o in orders[n-1:n+4]:
        d = o["decision"]
        b = d["observations"]
        require(d["status"] == "scheduled" and b["roster"]["authors"] == ROLES and
                all(set(r) == {"id", "ms", "source", "kind"} for r in b["timeline"]),
                "Unexpected observation")
        excerpt.append(dict(board=b, issued=[g["role"] for g in d["issued"]], offer=d["offer"]))
    require(len(excerpt) == 5 and excerpt[1]["board"]["timeline"] == prefix(journal)["timeline"],
            "Wrong historical window")
    return dict(observed=data, packets=len(packets), contexts=summary("context"), replies=summary("reply"),
                reservation=summary("provider"),
                commands=summary("launch"),
                requests=len(planners), orders=excerpt)


def receipt(root, journal):
    path = root/ARM
    owners, charges = set(), {}
    cost, wire = account(path, True, owners, charges, limits=LIMIT)
    check_supply(root, charges, owners=1, limits=LIMIT, accounts=owners)
    events = rows(path, "events.jsonl")
    require([e["kind"] for e in events] == ["runtime", "opening", "preparation", "order",
            "model_request", "context", "model_reply"] and
            all(x["seconds"] <= y["seconds"] for x, y in zip(events, events[1:])),
            "Unexpected activity")
    order, req, ctx, end = events[-4:]
    trace = path/"model-traces"
    sent, = trace.glob("*/*.request.json.gz")
    received, = trace.glob("*/*.response.json.gz")
    reply = check_trace(read(sent), read(received), req, wire, LIMIT)
    ddb = client("ddb", assembly=ARM)
    messages = wire["body"]["messages"]
    header = json.loads(messages[2]["content"])
    snapshot = prefix(journal)
    p = ctx["projection"]
    require(load(root/"prefix.json") == snapshot and len(messages) == 3 and
            messages[0]["role"] == "system" and messages[0]["content"].startswith(ddb.author+"\n\n")
            and messages[1] == dict(role="user", content=prompt(snapshot)) and
            messages[2]["role"] == "user" and header["active"] == order["source"] == ddb.initial
            and order["library_sha256"] == sha256(ddb.library.encode()).hexdigest()
            and p["status"] == "ready" and p["tokens"] == cost["prompt"] and not p["ids"]
            and p["limit"] == LIMIT.context and p["reserve"] == LIMIT.output, "Changed author context")
    ledger = rows(path, "leases.jsonl")
    grant, = [g for row in ledger for g in row["issued"]]
    accepted, = [row["receipt"] for row in ledger if row["action"] == "accepted"]
    require(req["purpose"] == "author" and req["role"] == ctx["role"] == end["role"] == ROLE
            and req["id"] == ctx["request"] == end["request"]
            and req["lease"] == ctx["lease"] == end["lease"] and req["lease"][0] == grant[0]
            and order["decision"]["issued"] == [dict(role=ROLE, request=req["lease"])]
            and grant == accepted and ledger[-1]["remaining"] == 0 and not ledger[-1]["busy"]
            and ledger[-1]["idle"] == LIMIT.slots and not ledger[-1]["draining"], "Unsettled lease")
    kind, source = declaration(reply)
    digest = sha256(source.encode()).hexdigest() if source else None
    result = load(root/"terminal.json")
    require(result == load(path/"result.json") and result["response"] == end["response"] == kind
            and result["digest"] == end["digest"] == digest and end["usage"] == reply["usage"]
            and end["seconds"] <= result["elapsed"] <= cost["total"], "Author terminal mismatch")
    reasoning = reply["usage"].get("completion_tokens_details", {}).get("reasoning_tokens")
    require(reasoning is None or 0 <= reasoning <= cost["completion"], "Invalid reasoning count")
    return dict(**cost, **result, finish=wire["finish"], reasoning=reasoning,
                visibleCharacters=len(reply["text"]), request=req["seconds"],
                context=ctx["seconds"], reply=end["seconds"], idle=ledger[-1]["idle"]), source


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    report = historical(args.journal)
    if args.receipt:
        report["author"], report["candidate"] = receipt(args.receipt, args.journal)
    print(json.dumps(report, indent=2))
