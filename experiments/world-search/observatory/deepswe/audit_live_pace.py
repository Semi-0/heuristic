"""Audit an unscripted local repair from the first decision through release."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit_arrival import verify_repair
from audit_concurrent_feedback import clients, streams
from audit_questions import check_trace
from audit_worker import History, grants_and_leases, load
from live_pace import CASE, LIMITS, PROFILE, prepare, require
from meter import packet
from observe_pilot import project, feedback
from pilot_metrics import occupancy


def audit(target):
    agent, spec = prepare()
    root = target/"live"
    path = root/PROFILE
    result = load(root/"terminal.json")
    require(result==load(path/"result.json") and result["case"]==CASE+1 and result["arm"]==PROFILE
            and result["delay"]==0 and load(path/"replies.json")=={}
            and spec==load(root/"settings.json")==load(target/"inputs.json"), "Changed local inputs")
    history = History(path)
    events = list(history.events.values())

    def get(kind, role=None):
        return [r for r in events if r["kind"]==kind and (role is None or r["role"]==role)]

    grants_and_leases(path, history, get, result, LIMITS)
    checks, jumps, winner, proof = verify_repair(path, CASE, get, result, fixed_first=False)
    orders = get("order")
    opening = orders[0]
    decision = opening["decision"]
    deadline = decision["observations"]["clock"]["elapsed-ms"] + decision["wake-ms"]
    require(opening["source"]==agent.initial and decision["alarm"] and decision["from-sample"]
            and decision["wake-ms"]==900000 and decision["outputs"]==[
                dict(role="architect",tokens=24576,thinking=20480)]
            and all(e["library_sha256"]==sha256(agent.library.encode()).hexdigest()
                    for e in orders if e.get("source")), "Changed opening or library")

    wire, account = streams(root, path, limits=LIMITS)
    sent, received = clients(path, "request"), clients(path, "response")
    requests = get("model_request")
    require(set(sent)==set(received)=={e["id"] for e in requests} and len(requests)==account["calls"]
            and result["wall"]<=account["wall"], "Untraced grant or incomplete accounting")
    turns = []
    for req in requests:
        role, uid = req["role"], req["id"]
        offer, = [e["decision"] for e in orders if any(
            x["request"]==req["lease"] for x in e["decision"].get("issued",()))]
        ctx, = [e for e in get("context",role) if e["request"]==uid]
        end, = [e for k in ("model_reply","retired","ignored")
                for e in get(k,role) if e["request"]==uid]
        body = packet(sent[uid]["request"],LIMITS)
        idx, = [i for i,(w,_) in enumerate(wire) if w["body"]==body]
        stream, timing = wire.pop(idx)
        reply = check_trace(sent[uid],received[uid],req,stream,LIMITS)
        if end["kind"]=="model_reply":
            require(reply["usage"]==end["usage"] and end["status"]=="accepted", "Wrong reply")
        messages = body["messages"]
        p = ctx["projection"]
        require(messages[1]==dict(role="user",content=spec["goal"])
                and req["lease"]==ctx["lease"]==end["lease"]
                and req["seconds"]<=ctx["seconds"]<=end["seconds"] and p["status"]=="ready"
                and p["tokens"]==timing["prompt"] and p["limit"]==LIMITS.context
                and p["reserve"]==body["max_tokens"], "Context does not match granted call")
        outputs = [e for e in offer.get("outputs",()) if e["role"]==role]
        output = outputs[0] if outputs else {}
        require(len(outputs)<=1 and output.get("tokens",LIMITS.output)==body["max_tokens"]
                and output.get("thinking")==body.get("thinking_token_budget")
                and body.get("response_format")==({"type":"json_object"} if output.get("json-object") else None),
                "Request differs from Lain grant")
        header = json.loads(messages[2]["content"])
        if req["purpose"]=="author":
            require(header["active"]==agent.initial and messages[0]["content"].startswith(agent.author+"\n\n")
                    and header["board"]["clock"]==offer["observations"]["clock"], "Wrong opening prompt")
        else:
            require(header["worker"]==role and header["clock"]==offer["observations"]["clock"],
                    "Wrong role or clock")
        selected = []
        for ref in p["ids"]:
            item = history.memory.recall(role,ref)
            require(dict(role="user",content=item) in messages[3:], "Missing selected evidence")
            selected.append(history.memory.entries[ref]["kind"])
        turns.append(dict(timing, role=role, purpose=req["purpose"], request=req["seconds"],
                          context=ctx["seconds"], end=end["seconds"], status=end["kind"],
                          cap=body["max_tokens"], thinking=body.get("thinking_token_budget"),
                          evidence=selected))

    require(not wire and turns[0]["purpose"]=="author", "Missing opening or extra calls")
    active = occupancy([(e["start"],e["settled"]) for e in turns])
    scheduling = occupancy([(e["seconds"]-e["elapsed"],e["seconds"]) for e in orders])
    require(account["peak"]==active["peak"], "Slot occupancy changed")
    return dict(verified=result["verified"], winner=winner, proof=proof, wall=result["wall"],
                account=account, inference=active, outside=account["wall"]-active["union"],
                orders=scheduling, turns=turns, openingDeadlineMs=deadline,
                firstReplyWithin=turns[0]["end"]*1000<=deadline,
                directWithin=(get("direct")[0]["seconds"]*1000<=deadline if get("direct") else None),
                direct=[dict(at=e["seconds"], workers=e["workers"]) for e in get("direct")],
                proposals=[dict(at=e["seconds"], role=e["role"], status=e["decision"]["status"])
                           for e in orders[1:] if e.get("source")],
                intents=[dict(at=e["seconds"], role=e["role"], action=e["action"]) for e in get("intent")],
                commands=len(get("launched")), checks=len(checks), backjumps=len(jumps),
                feedback=feedback(project(events,0)))


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2,allow_nan=False))
