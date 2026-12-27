"""Reconcile stopped scripted portfolios without accessing a provider or the daemon."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_meter import LIMITS, PROFILE, read, rows, packet, encode, require
from audit_race import budget
from race_control import TOOLS

HERE = Path(__file__).parent
ROLES = ["left","right","tool","late"]
MODES = ("timeout","disconnect","tokens","calls")
BALANCE = ("calls","used","held","free","active","preparing","unresolved","closed")


def balance(row):
    return {k:row[k] for k in BALANCE}


def check_meter(root, mode, journal, wall):
    events, wire = rows(root,"meter.jsonl"), rows(root,"wire.jsonl")
    limits = dict(vars(LIMITS),tokens=15000 if mode=="tokens" else LIMITS.tokens,
                  calls=1 if mode=="calls" else LIMITS.calls)
    requests = [r for r in journal if r["kind"]=="model_request"]
    contexts = {r["request"]:r["projection"] for r in journal if r["kind"]=="context"}
    active = mode in ("timeout","disconnect")
    require([r["role"] for r in requests]==(["architect","tool","late"] if active else ["architect"])
            and len(requests)==len(contexts)==len(wire) and events[0]["limits"]==limits, "Request drift")
    by_id = {w["id"]:w for w in wire}
    sent = [read(f) for f in (root/"model-traces").glob("*/*.request.json.gz")]
    replies = [read(f) for f in (root/"model-traces").glob("*/*.response.json.gz")]
    delivered = {r["request"]:r for r in journal if r["kind"]=="model_reply"}
    require(len(sent)==len(wire)==len(by_id) and len({w["digest"] for w in wire})==len(sent),
            "Missing or duplicate wire packet")
    actors = {}
    for q in requests:
        body, = [r for r in sent if r["requestId"]==q["id"]]
        digest = sha256(encode(packet(body["request"],LIMITS))).hexdigest()
        w, = [w for w in wire if w["digest"]==digest]
        context = contexts[q["id"]]
        require(w["profile"]==PROFILE and w["tools"]==0 and w["prompt"]==context["tokens"]
                and context["status"]=="ready" and context["reserve"]==limits["output"]
                and w["prompt"]+limits["output"]<=context["limit"], "Context mismatch")
        actors[w["id"]] = q["role"]
        if q["role"]!="late":
            reply, = [r["response"] for r in replies if r["requestId"]==q["id"]]
            usage = dict(prompt_tokens=w["prompt"],completion_tokens=40,total_tokens=w["prompt"]+40)
            expected = ((HERE/"guarded.lain").read_text() if q["role"]=="architect" else
                        json.dumps(dict(command=TOOLS["left"])))
            arrival = delivered[q["id"]]
            require(reply["kind"]=="reply" and reply["finish-reason"]=="stop"
                    and reply["text"]==expected and reply["usage"]==arrival["usage"]==usage
                    and arrival["lease"]==q["lease"] and arrival["role"]==q["role"],
                    "Unmatched author or tool response")
    require(len(actors)==len(requests) and len(replies)==len(delivered)==len(requests)-int(active),
            "Duplicated request or obsolete response")
    holds, pending, sequence = {}, set(), {k:[] for k in by_id}
    closed, calls, spent, missing, clock = False, 0, 0, 0, 0
    for i,r in enumerate(events):
        uid, kind = r["id"],r["event"]
        require(r["seq"]==i and clock<=r["seconds"]<=wall, "Meter clock")
        clock = r["seconds"]
        if kind=="close":
            closed = True
        elif kind=="open":
            require(i==0,"Multiple opens")
        else:
            w = by_id[uid]
            sequence[uid].append(kind)
            if kind=="request":
                require(not closed,"Late call")
                pending.add(uid)
                calls += 1
            if kind=="count":
                require(all(w[k]==r[k] for k in ("digest","messages","tools")), "Wrong count")
            if kind=="reserve":
                require(not closed and w["prompt"]==r["prompt"],"Wrong reservation")
                pending.remove(uid)
                holds[uid] = w["prompt"]+limits["output"]
            if kind=="unconfirmed":
                missing += 1
                closed = True
            if kind=="cancel":
                # Meter.stop closes admission before marking active calls.
                closed = True
            if kind=="settle":
                require(r["completion"]==40 and r["finish"]=="stop" and r["prompt"]==w["prompt"]
                        and r["cancelled"]==(actors[uid]=="late") and closed==r["cancelled"],
                        "Wrong settlement")
                spent += holds.pop(uid)-limits["output"]+40
        held = sum(holds.values())
        expected = dict(calls=calls,used=spent,held=held,free=limits["tokens"]-spent-held,
                        active=len(holds),preparing=len(pending),unresolved=missing,closed=closed)
        require(balance(r)==expected and expected["free"]>=0 and calls<=limits["calls"]
                and len(holds)<=limits["slots"], "Balance mismatch")
    for uid,role in actors.items():
        tail = (["unconfirmed","cancel"] if mode=="disconnect" else ["cancel","settle"])
        require(sequence[uid]==["request","count","reserve"]+(tail if role=="late" else ["settle"]),
                "Missing, late or duplicate charge")
    close, = [r for r in events if r["event"]=="close"]
    require(events[0]["event"]=="open" and close["active"]==int(active)
            and missing==len(holds)==int(mode=="disconnect"), "Unsafe release")
    return balance(close),balance(events[-1])


def inspect(root, mode):
    result = json.loads((root/"result.json").read_text())
    owner = rows(root,"attempt.jsonl")
    journal = rows(root,"events.jsonl")
    leases = rows(root,"leases.jsonl")
    active = mode in ("timeout","disconnect")
    reason = {"timeout":"timeout","disconnect":"unconfirmed"}.get(mode,"unverified")
    require(result["mode"]==mode and result["exception"]==
            {"timeout":"TimeoutError","disconnect":"ConnectionError"}.get(mode,"Unverified")
            and result["retired"] is True and result["total"]>=result["stopped"]>=owner[-1]["seconds"],
            "Wrong terminal receipt")
    require([r["action"] for r in owner]==["opened"]+(["overlap"] if active else [])
            +["cutoff","session-closed","exit"] and all(r["reason"]==reason for r in owner[-3:])
            and all(a["seconds"]<=b["seconds"] for a,b in zip(owner,owner[1:])), "Owner clock")
    close,last = check_meter(root,mode,journal,result["total"])
    cutoff = owner[-3]
    require(cutoff["balance"]==close and last==owner[-1]["balance"]
            and ((cutoff["seconds"]>=cutoff["limit"])==(mode=="timeout")), "Late admission")
    if active:
        require(owner[1]["balance"]["active"]==1 and owner[1]["balance"]["held"]==close["held"]>0
                and not owner[1]["balance"]["closed"], "No concurrent work")
    def get(kind):
        return [r for r in journal if r["kind"]==kind]
    require(not any(get(k) for k in ("verified","promoted","settled","snapshot","checked"))
            and len(get("unverified"))==int(not active)
            and [r["role"] for r in get("model_reply")]==(["architect","tool"] if active else ["architect"])
            and all(a["seconds"]<=b["seconds"] for a,b in zip(journal,journal[1:])),
            "False proof or late payload")
    require([(r["op"],r["value"]) for r in get("receipt")]==
            [("base",True),("split",True),("order",1),("arrival","architect")]+
            ([("order",2),("arrival","tool")] if active else [("order",0)]), "Receipt drift")
    first,second = get("order")
    decision = second["decision"]
    require(first["source"]==(HERE/"author.lain").read_text()
            and second["source"]==(HERE/"guarded.lain").read_text()
            and decision["status"]==("exhausted" if mode=="calls" else "scheduled")
            and [r["role"] for r in decision.get("issued",[])]==(["tool","late"] if active else [])
            and decision.get("offer",{}).get("credits",[])==(["tool","late"] if active else [])
            and second["observations"]["tokens-free"]==close["free"]+close["held"]+
                (get("model_reply")[1]["usage"]["total_tokens"] if active else 0)
            and second["observations"]["calls-free"]==(0 if mode=="calls" else 5),
            "Policy or allowance drift")
    require([r["seq"] for r in leases]==list(range(len(leases))) and
            [r["action"] for r in leases]==["open","observed","scheduled","accepted","observed"]+
            (["scheduled","accepted"] if active else ["scheduled"] if mode=="tokens" else [])
            and leases[-1]["busy"]==([[5,"W5"]] if active else []), "Lease drift")
    shares = [budget(r) for r in journal if "grants" in r]
    require(shares==[{"collector":8}]+
            [dict(collector=4,**dict.fromkeys(ROLES[:i],1)) for i in range(5)]+
            [dict(collector=4,**dict.fromkeys(ROLES[i:],1)) for i in range(1,5)],
            "Unexpected physical credits")
    ids = get("opened")[-1]["containers"]
    require(ids["collector"]==result["collector"] and
            [r["role"] for r in get("opened")]==[r["role"] for r in get("released")]==ROLES
            and all(a["seconds"]<b["seconds"] for a,b in
                    zip(get("release-requested"),get("released"),strict=True))
            and [(r["role"],r["busy"],r["container"]) for r in get("release-requested")]==
                [(role,active and role=="tool",ids[role]) for role in ROLES]
            and all(all(ids[k]==v for k,v in r["containers"].items()) for r in journal if "grants" in r)
            and [r["role"] for r in get("launched")]==(["tool"] if active else [])
            and [(r["role"],r["exit"]) for r in get("arrived")]==([("tool",137)] if active else []),
            "Unconfirmed cleanup")
    if active:
        require(get("release-requested")[2]["seconds"]<=get("arrived")[0]["seconds"]
                <=get("released")[2]["seconds"],"Tool outlived its release")
    return dict(seconds=result["total"],reason=reason,cutoff=cutoff["seconds"],
                shutdown=owner[-1]["seconds"]-cutoff["seconds"],calls=last["calls"],used=last["used"],
                held_at_stop=close["held"],held=last["held"],unresolved=last["unresolved"],
                branches=len(get("released")),busy=int(active))


def project(root, mode, report, output):
    """Project only fixed labels, checked-in policy text and measured counters."""
    data = []
    def add(ms, role, action, **fields):
        require(role in ROLES+["goal","architect","collector"] and
                (not data or ms>=data[-1]["ms"]), "Unsafe replay field or clock")
        data.append(dict(type="workspace",seq=len(data),ms=ms,role=role,action=action,**fields))
    for event in rows(root,"events.jsonl"):
        kind = event["kind"]
        if kind not in {"resize","runtime","opened","order","model_request","launched","arrived",
                        "release-requested","released"}:
            continue
        fields = {}
        if not data:
            fields.update(title={"timeout":"Deadline", "disconnect":"Lost stream",
                                 "tokens":"Token limit", "calls":"Call limit"}[mode],
                          mode="Scripted",roles=ROLES)
        if "grants" in event:
            units = budget(event)
            require(set(units)<=set(ROLES+["collector"]), "Unexpected grant")
            fields["units"] = units
        if kind=="order":
            fields.update(granted=len(event["decision"].get("issued",[])),
                          held=int(event["observations"]["tokens-held"]),cost=round(event["elapsed"]*1000))
            if event["role"]=="architect" and mode!="calls":
                fields["source"] = (HERE/"guarded.lain").read_text()
        if kind=="release-requested":
            fields["busy"] = bool(event["busy"])
            if event["role"]=="left":
                add(round(report["cutoff"]*1000),"goal","cutoff",
                    cause=mode,held=report["held_at_stop"],calls=report["calls"])
        if kind=="arrived":
            fields["exit"] = int(event["exit"])
        add(round(event["seconds"]*1000),event["role"],kind,**fields)
    add(round(report["seconds"]*1000),"collector","removed",units={},calls=report["calls"],
        held=report["held"],used=report["used"],unresolved=report["unresolved"])
    output.write_text("".join(json.dumps(row,allow_nan=False)+"\n" for row in data))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for mode in MODES:
        parser.add_argument(mode,type=Path)
    parser.add_argument("--view",type=Path)
    opt = parser.parse_args()
    report = {mode:inspect(getattr(opt,mode),mode) for mode in MODES}
    if opt.view:
        opt.view.mkdir(mode=0o700,parents=True,exist_ok=True)
        for i,mode in enumerate(MODES,1):
            project(getattr(opt,mode),mode,report[mode],opt.view/f"{i}-workspace.jsonl")
    print(json.dumps(report,indent=2))
