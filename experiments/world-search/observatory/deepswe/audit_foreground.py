"""Reconcile scripted arithmetic traces offline. Never call a provider or tokenizer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_meter import rows, require, trace_packets, PROFILE

ROLES = {"architect":"W1","left":"W2","right":"W3"}
CASES = dict(overlap=["left","architect"], reject=["left","architect","left"],
             revise=["left","architect","right"], single=["left"],
             serial=["architect","left"], parallel=["left","architect"])


def outside(intervals, wall):
    """Subtract the union of reservations, without charging an overlap twice."""
    cursor = total = 0
    for start, end in sorted(intervals):
        require(0 <= start <= end <= wall, "Impossible reservation")
        total += max(0, end-max(start,cursor))
        cursor = max(cursor,end)
    return wall-total


def balance(path, result, slots, count):
    limits = dict(tokens=131072, calls=5, slots=slots, context=131072, output=12288)
    events = rows(path,"meter.jsonl")
    wire = {e["id"]:e for e in rows(path,"wire.jsonl")}
    require(count==len(wire)==len(rows(path,"wire.jsonl")) and
            all(w["profile"]==PROFILE and w["tools"]==0 for w in wire.values())
            and events[0]["limits"]==limits==result["limits"]
            and events[0]["event"]=="open" and events[-1]["event"]=="close", "Wrong envelope")
    states = {k:[] for k in wire}
    held, used, peak, prev, intervals = {},0,0,0,{}
    for i, e in enumerate(events):
        step, key = e["event"],e["id"]
        require(e["seq"]==i and prev<=e["seconds"]<=result["wall"],"Invalid clock")
        prev = e["seconds"]
        if 0<i<len(events)-1:
            w = wire[key]
            states[key].append(step)
            if step=="count":
                require(all(w[k]==e[k] for k in ("digest","messages","tools")), "Wrong counted request")
            elif step=="reserve":
                require(e["prompt"]==w["prompt"],"Wrong reservation")
                held[key] = w["prompt"]+limits["output"]
                peak = max(peak,sum(held.values()))
                intervals[key] = [prev]
            elif step=="settle":
                require(e["prompt"]==w["prompt"] and e["completion"]==40 and e["finish"]=="stop",
                        "Unconfirmed usage")
                held.pop(key)
                used += w["prompt"]+40
                intervals[key].append(prev)
        require(e["active"]==len(held)<=slots and not e["unresolved"]
                and e["calls"]==sum(bool(v) for v in states.values())
                and e["preparing"]==sum(v[-1:] in (["request"],["count"]) for v in states.values())
                and e["closed"]==(i==len(events)-1) and e["held"]==sum(held.values())
                and e["used"]==used and e["free"]==limits["tokens"]-used-e["held"]>=0,
                "Invalid meter history")
    require(not held and all(s==["request","count","reserve","settle"] for s in states.values())
            and result["terminal"]=={k:events[-1][k] for k in
                ("calls","active","held","free","preparing","unresolved","closed","used")},
            "Unfinished charge")
    return wire, dict(used=used, maxHeld=peak, intervals=sorted(intervals.values()),
                      outside=outside(intervals.values(),result["wall"]))


def audit(path):
    case = path.name
    result = json.loads((path/"result.json").read_bytes())
    roles = CASES[case]
    slots = 1 if case=="single" else 2
    count = len(roles)
    require(result["mode"]==("early" if case=="overlap" else case),"Wrong case")
    wire, usage = balance(path,result,slots,count)
    opened, closed = rows(path,"attempt.jsonl")
    require(opened["action"]=="opened" and 149<opened["limit"]<=150 and closed["action"]=="exit"
            and closed["reason"] is None and closed["balance"]==result["terminal"]
            and closed["seconds"]<=result["wall"]<=150,"Incorrect attempt shutdown")
    events = rows(path,"events.jsonl")
    def select(kind):
        return [r for r in events if r["kind"]==kind]
    seen, previous, clock = set(),{},0
    for r in events:
        require(r["id"] not in seen and r["after"]==previous.get(r["role"])
                and clock<=r["seconds"]<=result["wall"],"Broken event history")
        previous[r["role"]] = r["id"]
        seen.add(r["id"])
        clock = r["seconds"]
    packets, contexts, requests = trace_packets(path,wire,events)
    require([r["role"] for r in requests]==roles,"Wrong dispatch")
    orders = select("order")
    source = "dialogue_initial.lain" if case=="serial" else "foreground_initial.lain"
    require(orders[0]["ready"]==[roles[0]]
            and orders[0]["source"]==Path(__file__).with_name(source).read_text()
            and [c["request"] for e in orders for c in e["decision"].get("issued",[])]
                ==[q["lease"] for q in requests],"Invalid order or initial policy")
    ledger = rows(path,"leases.jsonl")
    verdict, = select("verified")
    at, = select("at-proof")
    issued = [k for e in ledger for k in e["issued"]]
    require(len(issued)==count and ledger[-1]["sealed"] and ledger[-1]["idle"]==slots
            and ledger[-1]["remaining"]==verdict["remaining"]==5-count
            and verdict["proof"]["premise-count"]==result["support"]==3,"Unsettled proof")
    retired = []
    for req,grant in zip(requests,issued,strict=True):
        uid, role = req["id"],req["role"]
        one, = [e for e in ledger if e.get("receipt")==grant]
        reply, = [e for e in events if e["kind"] in ("model_reply","retired") and e["request"]==uid]
        require(grant==[req["lease"][0],ROLES[role]] and reply["lease"]==req["lease"]
                and reply["role"]==role and req["seconds"]<reply["seconds"]
                and one["action"]==("retired" if reply["kind"]=="retired" else "accepted"),
                "Broken request binding")
        if reply["kind"]=="retired":
            require(reply["seconds"]>=verdict["seconds"],"Unexpected early retirement")
            retired.append(req["lease"])
        ms,text = packets[uid]
        if role=="architect":
            require(req["purpose"]=="author" and "replaces the active policy" in ms[0]["content"]
                    and ms[1]["content"]=="Return the single nonnegative integer n such that 3*n+1=22.",
                    "Missing author contract")
            if reply["kind"]!="retired":
                change, = [e for e in select("order") if e["role"]==role]
                require(change["source"]==text and change["decision"]["status"]==
                        ("invalid" if case=="reject" else "scheduled"),"Wrong strategy receipt")
        else:
            require(ms[0]["content"]=="Return the single nonnegative integer n such that 3*n+1=22."
                    and ms[1]["content"]==role and text==("6" if case=="reject" and req==requests[0] else "7"),
                    "Wrong numeric response")
            if req["purpose"]=="repair":
                require("rejected 6" in str(ms) and contexts[uid]["ids"],"Missing feedback")
    require(retired==verdict["proof"]["cancel"] and
            result["winner"]==("right" if case=="revise" else "left")
            and result["rejected"]==int(case=="reject")
            and result["revisions"]==int(case in ("revise","serial") or case=="parallel" and not retired),
            "Wrong winner, revision or cancellation")
    if case in ("overlap","revise","parallel"):
        require(len(retired)==at["balance"]["active"]==1 and at["balance"]["held"]>0,
                "Missing overlapping charge")
    expected = [sha256(x).hexdigest() for x in ([b"6", b"7"] if case=="reject" else [b"7"])]
    checks = select("checked")
    require([r["digest"] for r in checks]==result["checked"]==expected
            and [r["passed"] for r in checks]==([False,True] if case=="reject" else [True])
            and [r["digest"] for r in select("backjump")]==result["refuted"]==expected[:-1]
            and checks[-1]["role"]==result["winner"],"Invalid DDB history")
    if case=="reject":
        require(requests[-1]["purpose"]=="repair" and select("backjump")[0]["supports"]==1
                and orders[-1]["source"] is None and orders[-1]["decision"]["observations"]["rejected"]==1,
                "Failed to target repair")
    context, = (path/"replay").glob("*/*-context.jsonl")
    public = rows(path,context)
    require(len([e for e in public if e["action"]=="compose"])==count and
            not any(x in json.dumps([public,ledger]) for x in ("rejected 6","architect","3*n+1",
                                                                "(define choose","allocation:workers")),
            "Missing contexts or private data in export")
    start = next(r["seconds"] for r in requests if r["role"]=="left")
    return dict(**usage, calls=count, slots=slots, winner=result["winner"], rejected=result["rejected"],
                revisions=result["revisions"], checks=len(checks), backjumps=len(select("backjump")),
                cancelled=[x[1] for x in retired], first=start, proof=verdict["seconds"],
                atProof=at["balance"]["active"], wall=result["wall"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    root = parser.parse_args().root.resolve()
    data = {n:audit(root/n) for n in CASES}
    for mode, seconds in (("serial",[4,2]),("parallel",[2,4])):
        slots = data[mode]["intervals"]
        require(all(b-a>=s for (a,b),s in zip(slots,seconds,strict=True)) and
                (slots[1][0]<slots[0][1])==(mode=="parallel"), "Unexpected delay or overlap")
    print(json.dumps(data,indent=2))
