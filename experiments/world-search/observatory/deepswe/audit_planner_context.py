"""Audit one fresh review, separating a model edit from a timed fallback."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit_arrival import verify_repair
from audit_concurrent_feedback import clients, streams
from audit_questions import check_trace
from audit_worker import History, grants_and_leases, load, regression_notice
from consult_planner import CASE, LIMIT, OPEN, PROFILE, client, goal, participants, require
from dialogue import QUESTION, action_body, unique


def audit(root):
    path = root / PROFILE
    agent = client()
    result = load(root/"terminal.json")
    require(result == load(path/"result.json") and result["case"] == CASE+1
            and result["arm"] == PROFILE and result["delay"] == 0
            and load(path/"replies.json") == participants(CASE, PROFILE, None),
            "Different exercise or incomplete receipt")
    history = History(path)
    events = list(history.events.values())

    def get(kind, role=None):
        return [r for r in events if r["kind"] == kind and (role is None or r["role"] == role)]

    grants_and_leases(path, history, get, result, LIMIT)
    checks, jumps, winner, proof = verify_repair(path, CASE, get, result)
    orders = get("order")
    opening, review, *_ = get("model_request","architect")
    key = review["id"]
    require(review["purpose"] == "consult" and history.owners[key] == history.owners[opening["id"]]
            and orders[0]["source"] == agent.initial and orders[1]["source"] == OPEN
            and all(o["library_sha256"] == sha256(agent.library.encode()).hexdigest()
                    for o in orders if o.get("source")), "Changed program or owner")
    invitation, = [e for e in orders if any(g["request"] == review["lease"]
                   for g in e["decision"].get("issued",[]))]
    dec = invitation["decision"]
    require([g["role"] for g in dec["issued"]] == ["architect"] and dec["from-sample"]
            and dec["brief"]["states"] == ["paused","idle"] and dec["wake-ms"] == 120000
            and not any(e["seconds"] <= review["seconds"] for e in get("signal")),
            "Missing automatic review")
    wires, provider = streams(root,path)
    (wire, timing), = wires
    sent, received = clients(path,"request"), clients(path,"response")
    require(set(sent) == set(received) == {key} and provider["calls"] == 1
            and provider["wall"] >= result["wall"], "Unmatched streams")
    reply = check_trace(sent[key], received[key], review, wire, LIMIT)
    messages = load(path/(key+".json"))
    header = json.loads(messages[2]["content"])
    jump = jumps[0]
    ctx, = [e for e in get("context") if e["request"] == key]
    ref = jump["digest"]
    notice = history.memory.recall("architect",ref)
    require(messages == wire["body"]["messages"] and
            messages[:2] == [dict(role="system",content=QUESTION),dict(role="user",content=goal(CASE))]
            and header["plan_reference"] == agent.assembly["review"] and header["policy"] == OPEN
            and header["experiment"]["brief"] == dec["brief"]
            and header["experiment"]["events"] == dec["observations"]["timeline"]
            and header["clock"] == dec["observations"]["clock"]
            and ctx["projection"]["tokens"] == timing["prompt"]
            and ctx["projection"]["reserve"] == LIMIT.output and ctx["projection"]["limit"] == LIMIT.context
            and dict(role="user",content=notice) in messages[3:] and ref in ctx["projection"]["ids"]
            and json.loads(notice) == regression_notice(ref,"right"), "Wrong review response basis")
    end, = [e for e in events if e.get("request") == key and
            e["kind"] in ("model_reply","retired","ignored")]
    require(jump["seconds"] < invitation["seconds"] <= review["seconds"] <= ctx["seconds"]
            <= end["seconds"] and end["lease"] == ctx["lease"] == review["lease"], "Wrong chronology")
    until = dec["brief"]["planner-until-ms"]/1000
    require(until == (dec["observations"]["clock"]["elapsed-ms"]+dec["wake-ms"])/1000,
            "Inconsistent planner clock")
    withdrawn = [o["seconds"] for o in orders if review["lease"] in o["decision"].get("cancel",[])]
    if withdrawn:
        require(end["kind"] == "retired" and withdrawn[0] <= end["seconds"], "Withdrawal not retired")
    action, change = None, None
    if end["kind"] == "model_reply":
        require(end["usage"] == reply["usage"], "Planner usage mismatch")
        following = [e for e in events if e["seconds"] >= end["seconds"] and e["role"] == "architect"
                     and e["kind"] in ("intent","model_request")]
        if following and following[0]["kind"] == "intent":
            action = following[0]["action"]
            if action != "invalid":
                parsed = json.loads(action_body(reply,True)[0]["text"], object_pairs_hook=unique)
                require(action == parsed["action"], "Planner intent differs from returned action")
                if action == "revise":
                    change = next((e for e in orders if e["seconds"] >= following[0]["seconds"]
                                   and e["role"] == "architect" and e.get("source") == parsed["source"]
                                   and e["decision"]["status"] == "scheduled"),None)
    next_workers = []
    for req in get("model_request"):
        if req["role"] == "architect":
            continue
        msgs = load(path/(req["id"]+".json"))
        head = json.loads(msgs[2]["content"])
        require("plan_reference" not in head, "Planner reference leaked")
        if req["seconds"] <= jump["seconds"]:
            continue
        turn, = [e for e in get("context") if e["request"] == req["id"]]
        order, = [o for o in orders if any(g["request"] == req["lease"]
                  for g in o["decision"].get("issued",[]))]
        if not any(w["role"] == req["role"] for w in next_workers):
            require(dict(role="user",content=history.memory.recall(req["role"],ref)) in msgs[3:]
                    and ref in turn["projection"]["ids"], "Worker did not receive the refutation")
        next_workers.append(dict(role=req["role"], grant=order["seconds"], context=turn["seconds"],
                                 revised=order is change))
    states = load(root/"before.json"),load(root/"after.json")
    require(all(s["busy"]==0 for s in states), "Provider still occupied")
    return dict(result, proof=proof, winner=winner, provider=provider, timing=timing,
                orders=sum(o["elapsed"] for o in orders), plannerDelay=ctx["seconds"]-jump["seconds"],
                backjump=jump["seconds"], context=ctx["seconds"], until=until, terminal=end["kind"],
                end=end["seconds"], action=action, withdrawn=withdrawn, revised=change is not None,
                workers=next_workers, checks=[(c["role"],c["passed"]) for c in checks],
                finishedDelta=states[1]["finished"]-states[0]["finished"])


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
