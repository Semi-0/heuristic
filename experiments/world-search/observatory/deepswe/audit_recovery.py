"""Audit an interrupted two-owner fixture from private records only."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from audit_meter import LIMITS, PROFILE, packet, encode, read, require, rows, trace_packets
from audit_race import budget
from fixture import COMMANDS
from race_control import TOOLS

RULE = (Path(__file__).parent/"guarded.lain").read_text()


def by_id(records):
    result = {r["id"]:r for r in records}
    require(len(result)==len(records), "Duplicate record")
    return result


def meter(root, wire, lost=None, provider=False):
    """The interrupted client ends with a reservation. Only the provider sees its release."""
    events = rows(root,"meter.jsonl")
    limits = dict(vars(LIMITS),slots=2)
    if provider:
        limits.update(tokens=133120,calls=12)
    require(events[0]["event"]=="open" and events[0]["limits"]==limits, "Limits changed")
    states, held, used, clock = {}, {}, 0, 0
    for i,e in enumerate(events):
        uid, kind = e["id"],e["event"]
        require(i==e["seq"] and clock<=e["seconds"], "Meter chronology")
        clock = e["seconds"]
        if kind=="close":
            require(i==len(events)-1 and not held, "Early close")
        elif i:
            states.setdefault(uid,[]).append(kind)
            w = wire[uid]
            if kind=="count":
                require(all(w[k]==e[k] for k in ("digest","messages","tools")), "Packet changed")
            if kind=="reserve":
                require(w["prompt"]==e["prompt"], "Count changed")
                held[uid] = w["prompt"]+limits["output"]
            if kind=="settle":
                require(e["prompt"]==w["prompt"] and e["completion"]==40 and
                        e["finish"]=="stop" and e["cancelled"]==(uid==lost), "Usage changed")
                used += w["prompt"]+40
                held.pop(uid)
        require(e["calls"]==len(states)<=limits["calls"] and e["active"]==len(held)<=2
                and e["used"]==used and e["held"]==sum(held.values())
                and e["free"]==limits["tokens"]-used-e["held"]>=0 and not e["unresolved"]
                and e["preparing"]==sum(s[-1] in ("request","count") for s in states.values())
                and e["closed"]==(kind=="close"), "Unbalanced meter")
    for uid in wire:
        tail = ["settle"] if uid!=lost else (["cancel","settle"] if provider else [])
        require(states[uid]==["request","count","reserve"]+tail, "Missing receipt")
    require(states.keys()==wire.keys() and events[-1]["closed"]==(provider or lost is None),
            "Wrong terminal state")
    return events


def interrupted(root, journal, wire, lost):
    """The normal trace reader requires a response even for the disconnected peer."""
    requests = [r for r in journal if r["kind"]=="model_request"]
    require([r["role"] for r in requests]==["architect","tool","late"]
            and journal[-1]["kind"]=="launched" and journal[-1]["role"]=="tool"
            and not any(r["kind"] in ("verified","promoted","settled") for r in journal),
            "Unexpected interrupted search")
    traces = list((root/"model-traces").glob("*/*.request.json.gz"))
    delivered = [e["request"] for e in journal if e["kind"]=="model_reply"]
    require(len(traces)==3 and len(delivered)==len(set(delivered))==2, "Missing interrupted traces")
    seen = set()
    for path in traces:
        sent = read(path)
        key = sent["requestId"]
        q, = [e for e in requests if e["id"]==key]
        context, = [e["projection"] for e in journal if e["kind"]=="context" and e["request"]==key]
        digest = sha256(encode(packet(sent["request"],LIMITS))).hexdigest()
        w, = [row for row in wire.values() if row["digest"]==digest]
        require(w["id"] not in seen, "Repeated interrupted trace")
        seen.add(w["id"])
        require(w["prompt"]==context["tokens"] and context["reserve"]==LIMITS.output
                and context["status"]=="ready" and (q["role"]=="late")==(w["id"]==lost),
                "Mismatched interruption")
        replies = [e for e in journal if e["kind"]=="model_reply" and e["request"]==key]
        response = path.with_name(path.name.replace(".request.",".response."))
        if w["id"]==lost:
            require(not replies and not response.exists(), "Lost peer delivered evidence")
        else:
            reply = read(response)
            text = RULE if q["role"]=="architect" else json.dumps(dict(command=TOOLS["left"]))
            require(len(replies)==1 and reply["requestId"]==key and reply["response"]["text"]==text
                    and reply["response"]["usage"]==replies[0]["usage"]==
                    dict(prompt_tokens=w["prompt"],completion_tokens=40,total_tokens=w["prompt"]+40),
                    "Unexpected interrupted response")


def replacement(root, journal, wire, patch):
    packets, _, qs = trace_packets(root, wire, journal)
    def of(kind):
        return [r for r in journal if r["kind"]==kind]
    bad, good = of("checked")
    jump, = of("backjump")
    promoted, = of("promoted")
    proof, = of("verified")
    retired, = of("retired")
    require([q["lease"] for q in qs]==[[2,"architect"],[5,"tool"],[8,"tool"],[8,"late"]]
            and [r["request"] for r in of("model_reply")]==[q["id"] for q in qs[:3]]
            and [packets[q["id"]][1] for q in qs]==[RULE,json.dumps(dict(command=COMMANDS["bad"])),
                json.dumps(dict(command=COMMANDS["good"])),"obsolete"], "Reply drift")
    require(all(packets[q["id"]][0][-1]["content"]=="Public check rejected committed patch "+bad["digest"]
                for q in qs[2:]) and jump["supports"]==1 and jump["digest"]==bad["digest"]!=patch
            and not bad["passed"] and good["passed"] and of("archive")[0]["receipt"]["id"]==jump["digest"]
            and good["digest"]==promoted["digest"]==patch and good["head"]==promoted["head"]
            and [(r["head"],r["digest"],r["exit"]) for r in of("snapshot")]==
                [(r["head"],r["digest"],0) for r in (bad,good)], "Refutation or candidate drift")
    require(bad["seconds"]<jump["seconds"]<min(q["seconds"] for q in qs[2:])
            and max(q["seconds"] for q in qs[2:])<good["seconds"]<promoted["seconds"]<
            proof["seconds"]<retired["seconds"]<=journal[-1]["seconds"]
            and proof["proof"]=={"status":"verified","premise-count":3,"cancel":[[8,"late"]]}
            and retired["request"]==qs[-1]["id"] and retired["lease"]==[8,"late"]
            and of("balance")[0]["balance"]["held"]==12438 and journal[-1]["kind"]=="settled"
            and not journal[-1]["balance"]["held"], "Early verification or stale evidence")
    return dict(patch=patch,refuted=bad["digest"],verification=proof["seconds"],
                retirement=retired["seconds"],first_request=qs[0]["seconds"])


def grants(root, journal, first):
    ledger = rows(root,"leases.jsonl")
    orders = [e for e in journal if e["kind"]=="order"]
    plans = [e for e in ledger if e["action"]=="scheduled"]
    expected = [[[2,"W1"]],[[5,"W4"],[5,"W5"]]] if first else [
        [[2,"W1"]],[[5,"W4"]],[[8,"W4"],[8,"W5"]]]
    require([e["seq"] for e in ledger]==list(range(7 if first else 12))
            and [e["issued"] for e in plans]==expected and orders[1]["source"]==RULE,
            "Grant drift")
    for order, plan, capacity in zip(orders,plans,[2,2] if first else [1,1,2],strict=True):
        outside = 2-capacity
        seen = order["decision"]["observations"]
        require(plan["provider"]==dict(limit=2,outside=outside,unresolved=outside)
                and seen["outside"]==seen["unresolved"]==outside and
                seen["capacity"]==plan["capacity"]==capacity, "Provider observation drift")
    if first:
        require(ledger[-1]["busy"]==[[5,"W5"]] and not ledger[-1].get("sealed"), "Premature release")
    else:
        require(orders[1]["decision"]["waiting"]==["late"] and plans[1]["waiting"]==["W5"]
                and orders[2]["source"] is None and orders[2]["decision"]["reused"]
                and orders[2]["decision"]["offer"]==orders[1]["decision"]["offer"]
                and ledger[-2]["action"]=="verified" and ledger[-2]["busy"]==[[8,"W5"]]
                and ledger[-1]["action"]=="retired" and ledger[-1]["receipt"]==[8,"W5"]
                and ledger[-1]["sealed"] and not ledger[-1]["busy"], "Wrong callback or release")


def audit(root, patch):
    life = rows(root,"lifecycle.jsonl")
    require([e["kind"] for e in life]==["owner-exit","reaped","opened","independent-backjump",
            "confirmed","proved","closed","complete"] and
            all(0<a["seconds"]<b["seconds"] for a,b in zip(life,life[1:])), "Lifecycle drift")
    lost, reaped, opened, jump, confirmed, proved, closed, end = life
    require(lost["code"]==73 and reaped["tools"]==closed["tools"]==5
            and lost["balance"]==reaped["balance"]==dict(calls=3,used=540,held=12367,busy=1)
            and opened["supply"]==jump["supply"]==dict(limit=2,outside=1,unresolved=1)
            and confirmed["supply"]==dict(limit=2,outside=0,unresolved=0)
            and confirmed["balance"]==dict(calls=3,used=659,held=0,busy=0)
            and proved["balance"]==closed["balance"]==dict(calls=4,used=920,held=0,busy=0)
            and sorted(end["children"])==[0,137], "Unreconciled owner")
    receipt = confirmed["receipt"]
    uid = receipt["request-id"]
    require(receipt=={"request-id":uid,"state":"released","finish":"stop",
                     "usage":dict(prompt_tokens=79,completion_tokens=40,total_tokens=119)}, "Wrong release")
    provider = root/"provider"
    wire = by_id(rows(provider,"wire.jsonl"))
    require(len(wire)==7 and all(w["profile"]==PROFILE and w["tools"]==0 for w in wire.values()),
            "Profile changed")
    events = meter(provider,wire,uid,True)
    require(end["provider"]=={k:events[-1][k] for k in ("calls","used","held","free","active",
            "preparing","unresolved","closed")} and end["provider"]["used"]==1579, "Provider totals")
    with closing(sqlite3.connect((root/"store/supply.db").resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.row_factory = sqlite3.Row
        owners = by_id(list(db.execute("SELECT * FROM owners")))
        calls = by_id(list(db.execute("SELECT * FROM calls")))
        tools = list(db.execute("SELECT * FROM tools"))
        require([r[0] for r in db.execute("SELECT slots FROM provider")]==[2]
                and len(owners)==2 and all(r["detached"] for r in owners.values())
                and len(tools)==len({t["cid"] for t in tools})==10 and all(t["removed"] for t in tools)
                and calls.keys()==wire.keys() and all(r["prompt"]==wire[k]["prompt"] and
                r["cap"]==LIMITS.output and r["completion"]==40 and r["finish"]=="stop"
                for k,r in calls.items()), "Store mismatch")
    old = (root/"token").read_text()
    new, = owners.keys()-{old}
    require(calls[uid]["owner"]==old, "Wrong release owner")
    split = next(r["seq"] for r in events if r["event"]=="settle" and r["id"]==uid)
    require([r["active"] for r in events if r["event"]=="reserve" and calls[r["id"]]["owner"]==new]
            ==[2,2,1,2] and sum(r["event"]=="reserve" and calls[r["id"]]["owner"]==new
            for r in events[:split])==2 and sum(r["event"]=="settle" and calls[r["id"]]["owner"]==new
            for r in events[:split])==2, "Overlapping grants changed")
    for name,owner in [("first",old),("next",new)]:
        path = root/name
        first = owner==old
        local = {k:w for k,w in wire.items() if calls[k]["owner"]==owner}
        meter(path,local,uid if first else None)
        attempt = rows(path,"attempt.jsonl")
        require([r["action"] for r in attempt]==(["opened","overlap"] if first else
                ["opened","session-closed","exit"]) and attempt[-1]["balance"]["held"]==
                (12367 if first else 0), "Attempt drift")
        journal = rows(path,"events.jsonl")
        handles = set()
        for e in journal:
            if "containers" in e:
                budget(e)
                handles.update(e["containers"].values())
        require(len(handles)==5 and handles=={t["cid"] for t in tools if t["owner"]==owner},
                "Unowned container")
        grants(path,journal,first)
        if first:
            interrupted(path,journal,local,uid)
        else:
            report = replacement(path,journal,local,patch)
    require(proved["result"]==dict(selection="tool",refused=[report["refuted"]],calls=4,
                                  revisions=1,remaining=2), "Unverified choice")
    return dict(wall=end["seconds"],cleanup=reaped["seconds"]-lost["seconds"],
                until_backjump=jump["seconds"]-opened["seconds"],held=lost["balance"]["held"],
                calls=len(wire),used=end["provider"]["used"],removed=len(tools),**report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("combined_audit",type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.root,json.loads(args.combined_audit.read_text())["patch"]),indent=2))
