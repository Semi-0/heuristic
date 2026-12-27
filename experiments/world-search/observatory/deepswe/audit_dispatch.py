"""Audit one delayed opening using the request trace and journal, without inference."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit_arrival import interval_time, verify_repair
from audit_concurrent_feedback import clients, streams
from audit_meter import packet
from audit_questions import check_trace
from audit_worker import History, grants_and_leases, load
from dialogue import action_body, unique
from dispatch_flash import CASE, DELAY, LIMIT, PROFILE, goal, participants, prepare, require, settings


def first_review(path, history, agent):
    events = list(history.events.values())

    def items(kind):
        return [r for r in events if r["kind"] == kind]

    entry, = [e for e in items("evidence") if e["category"] == "dispatch"]
    ref = entry["ref"]
    author = "architect"
    memory = history.memory
    raw = memory.recall(author,ref)
    require(entry["readers"] == [author] and entry["role"] == author and
            memory.entries[ref]["readers"] == [author] and
            json.loads(raw) == dict(ref=ref, worker=author,
                                    requested=[dict(destination="late",command="coral")]) and
            all(ref not in memory.visible(r) for r in ("late","tool","right","left")),
            "Missing, different or shared dispatch")
    opening, review = items("model_request")[:2]
    uid = review["id"]
    context, = [r for r in items("context") if r["request"] == uid]
    sent = clients(path,"request")[uid]
    body = packet(sent["request"],LIMIT)
    messages = body["messages"]
    header = json.loads(messages[2]["content"])
    board = header["experiment"]
    clock = header["clock"]
    launch = items("launched")[0]
    direct, = items("direct")
    timer = items("timer")[0]
    origin, arm, consultation = items("order")[:3]
    decision = arm["decision"]
    sample = decision["observations"]["clock"]
    started = int(launch["seconds"]*1000)
    due = started+900000
    require(origin["source"] == agent.initial and
            direct["workers"] == ["late"] and launch["role"] == "late" and launch["operation"] == "coral"
            and decision["alarm"] and decision["await-idle"] and decision["from-sample"] and
            not decision["issued"] and decision["wake-ms"] == timer["delay"] == 60000 and
            sample["elapsed-ms"] - sample["workers"]["late"]["tool-ms"] == started and
            sample["elapsed-ms"]+59999 <= 1000*timer["seconds"] and
            decision["brief"]["save-due-ms"] == [0,0,0,due] and
            board["brief"]["save-due-ms"] == [0,0,0,due] and
            clock["workers"]["late"]["tool-ms"] == clock["elapsed-ms"]-started and
            not any(r["seconds"] < context["seconds"] for r in items("arrived")+items("signal")),
            "Wrong deadline or a result or signal preceded the timer")
    require(opening["purpose"] == "author" and review["purpose"] == "consult" and
            history.owners[opening["id"]] == history.owners[uid] == history.owners[entry["id"]] and
            header["worker"] == review["role"] == author and header["policy"] == agent.initial and
            clock == consultation["decision"]["observations"]["clock"] and
            board["brief"]["question"] and header["plan_reference"] == agent.assembly["review"] and
            messages == load(path/(uid+".json")) and messages[1] == dict(role="user",content=goal(CASE))
            and messages[3:] == [dict(role="user",content=raw)] and context["projection"]["ids"] == [ref],
            "Dispatch, prompt, sampled board or reader differs")
    return dict(ref=ref, launched=launch["seconds"], recorded=entry["seconds"], dueMs=due,
                sampleMs=sample["elapsed-ms"], timer=timer["seconds"], request=review["seconds"],
                context=context["seconds"], ageMs=clock["workers"]["late"]["tool-ms"],
                untilMs=board["brief"]["planner-until-ms"], prompt=context["projection"]["tokens"],
                temperature=body["temperature"], template=body["chat_template_kwargs"], cap=body["max_tokens"])

def audit(prior, target):
    answer,agent = prepare(prior)
    root = target/"live"
    path = root/PROFILE
    scripts = participants(CASE,PROFILE,answer)
    result = load(root/"terminal.json")
    require(result == load(path/"result.json") and result["case"] == CASE+1 and
            result["arm"] == PROFILE and result["delay"] == DELAY and
            load(path/"replies.json") == scripts and load(root/"settings.json") == settings(agent),
            "Changed terminal, settings or scripts")
    history = History(path)
    events = list(history.events.values())

    def get(kind,role=None):
        return [r for r in events if r["kind"]==kind and (role is None or r["role"]==role)]

    first = first_review(path,history,agent)
    grants_and_leases(path,history,get,result,LIMIT)
    checks,jumps,winner,proof = verify_repair(path,CASE,get,result,fixed_first=False)
    orders = get("order")
    orders_used = [(o["seconds"]-o["elapsed"],o["seconds"]) for o in orders]
    sent,received = clients(path,"request"),clients(path,"response")
    payloads,cost = streams(root,path)
    counts = Counter()
    turns = []
    grants = get("model_request")
    dispatch = history.memory.recall("architect",first["ref"])
    outputs = get("output","late")
    delivery = get("arrived","late")
    if delivery:
        require(delivery[0]["seconds"] >= first["launched"]+DELAY,"Premature receipt")
    for n,req in enumerate(grants):
        role,key = req["role"],req["id"]
        fixture = scripts[role][counts[role]]
        counts[role] += 1
        ctx, = [e for e in get("context",role) if e["request"] == key]
        messages = load(path/(key+".json"))
        if role != "architect":
            require(first["ref"] not in ctx["projection"]["ids"] and
                    all(m["content"] != dispatch for m in messages), "Private request in worker input")
        if fixture != {"live":True}:
            continue
        trace = sent.pop(key)
        body = packet(trace["request"],LIMIT)
        k, = [k for k,(w,_) in enumerate(payloads) if w["body"] == body]
        wire,timing = payloads.pop(k)
        reply = check_trace(trace,received.pop(key),req,wire,LIMIT)
        terminal, = [e for e in events if e["role"]==role and
                     e["kind"] in ("model_reply","retired","ignored") and e["request"] == key]
        p = ctx["projection"]
        require(messages == body["messages"] and messages[1] == dict(role="user",content=goal(CASE))
                and req["lease"] == ctx["lease"] == terminal["lease"] and
                req["seconds"] <= ctx["seconds"] <= terminal["seconds"] and
                p["status"]=="ready" and p["tokens"]==timing["prompt"] and
                p["limit"]==LIMIT.context and p["reserve"]==LIMIT.output, "Context or grant mismatch")
        header = json.loads(messages[2]["content"])
        seen = []
        for output in outputs:
            if output["ref"] in p["ids"]:
                receipt = history.memory.recall(role,output["ref"])
                require(dict(role="user",content=receipt) in messages[3:] and
                        output["seconds"] <= ctx["seconds"],"Worker output mismatch")
                seen.append(output["ref"])
        turn = dict(timing,role=role,request=req["seconds"],context=ctx["seconds"],
                    at=terminal["seconds"],status=terminal["kind"],received=seen,
                    signals=[e["kind"] for e in header["experiment"]["events"]
                             if e["kind"].startswith("signal-")])
        turns.append(turn)
        if terminal["kind"] != "model_reply":
            continue
        require(reply["usage"] == terminal["usage"], "Wrong provider usage")
        until = next((r["seconds"] for r in grants[n+1:] if r["role"]==role),float("inf"))
        later = [e for e in events if e["role"]==role and terminal["seconds"] <= e["seconds"] < until]
        actions = [e for e in later if e["kind"]=="intent"]
        if not actions:
            continue
        action, = actions
        turn.update(action=action["action"],acted=action["seconds"])
        if action["action"]=="invalid":
            # Never include arbitrary reply text in the report.
            try:
                raw = json.loads(action_body(reply,True)[0]["text"],object_pairs_hook=unique)
            except ValueError:
                raw = None
            if (role=="architect" and isinstance(raw,dict) and
                    raw.get("action") in ("submit","inspect","share","inspect+submit","share+submit")):
                turn["unavailable"] = raw["action"]
            continue
        parsed = json.loads(action_body(reply,True)[0]["text"],object_pairs_hook=unique)
        require(parsed["action"]==action["action"],"Changed model decision")
        if "command" in parsed:
            launch, = [e for e in later if e["kind"]=="launched"]
            require(launch["operation"]==parsed["command"], "Command differs from response")
        if "source" in parsed:
            change, = [e for e in later if e["kind"]=="order" and e["source"]==parsed["source"]]
            turn.update(revision=change["decision"]["status"],digest=sha256(change["source"].encode()).hexdigest())
        if action["action"]=="signal" or "signal" in parsed:
            signal, = [e for e in later if e["kind"]=="signal"]
            require(signal["name"]==parsed.get("signal",parsed)["name"],"Changed signal")
            turn["signal"] = signal["name"]
    require(not sent and not received and not payloads and cost["wall"] >= result["wall"]
            and len(turns)==cost["calls"], "Unmatched request, reply or charge")
    before, after = load(root/"before.json"),load(root/"after.json")
    require(before["busy"]==after["busy"]==0 and before["model"]==after["model"],"Provider busy")
    if outputs:
        initial = json.loads(history.memory.recall("late",outputs[0]["ref"]))
        require(initial["command"]=="coral" and initial["exit"]==outputs[0]["exit"] and
                all(sha256(initial[channel].encode()).hexdigest()==outputs[0][channel+"_hash"]
                    for channel in ("stdout","stderr")), "Direct command output differs")
    allocations = []
    for order in orders:
        d=order["decision"]
        b=d.get("brief",{})
        allocations.append(dict(at=order["seconds"],status=d["status"],cost=order["elapsed"],
            granted=[item["role"] for item in d.get("issued",[])],
            states=b.get("states"),replies=b.get("replies"),due=b.get("save-due-ms")))
    inference = [(t["start"],t["settled"]) for t in turns]
    total = interval_time(inference+orders_used)
    return dict(result,provider=cost,turns=turns,first=first,decisions=allocations,proof=proof,
                winner=winner,commands=len(get("launched")),finishedDelta=after["finished"]-before["finished"],
                arrival=delivery[0]["seconds"] if delivery else None,output=outputs[0]["seconds"] if outputs else None,
                checks=[(c["role"],c["seconds"],c["passed"]) for c in checks],
                backjumps=[(j["role"],j["seconds"]) for j in jumps],orders=interval_time(orders_used),
                inference=interval_time(inference),overlap=interval_time(inference)+interval_time(orders_used)-total,
                other=cost["wall"]-total)


if __name__=="__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2))
