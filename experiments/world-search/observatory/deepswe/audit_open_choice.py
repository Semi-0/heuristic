"""Audit actual planner choices, installation, grants and provider usage offline."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit_arrival import verify_repair, interval_time
from audit_concurrent_feedback import clients, streams
from audit_questions import check_trace
from audit_worker import History, grants_and_leases, load
from choose_opening import ARM, CASE, LIMIT, client, goal, options, participants, require, settings
from dialogue import action_body, first_commands, parse
from audit_meter import packet


def command_history(path, history, events, scripts):
    """Match commands to their receipts and distinguish repeats by a fixed worker."""
    calls = {}
    previous = {}
    checked = []
    worker_turns = {}
    pending = {}
    for event in events:
        role = event["role"]
        kind = event["kind"]
        if kind=="model_request" and role!="architect":
            index = worker_turns.get(role,0)
            worker_turns[role] = index+1
            reply = json.loads(scripts[role][index]["text"])
            calls[role] = (event["id"],reply)
        if kind=="launched":
            command = event["operation"]
            pending[role] = command
            item = dict(role=role, launched=event["seconds"], scripted=role in calls)
            if role in calls:
                key,reply = calls[role]
                require(reply.get("command")==command, "Worker script mismatch")
                messages = load(path/(key+".json"))
                prior = previous.get(role)
                if prior:
                    item["priorSeen"] = dict(role="user",content=prior[1]) in messages[3:]
            checked.append(item)
        if kind=="output":
            item = next(i for i in reversed(checked) if i["role"]==role and "output" not in i)
            observed = history.memory.recall(role,event["ref"])
            detail = json.loads(observed)
            require(pending.pop(role)==detail["command"] and detail["worker"]==role and detail["exit"]==event["exit"] and
                    sha256(detail["stdout"].encode()).hexdigest()==event["stdout_hash"]
                    and sha256(detail["stderr"].encode()).hexdigest()==event["stderr_hash"],
                    "Changed tool receipt")
            last = previous.get(role)
            signature = (detail["command"],event["exit"],event["stdout_hash"],event["stderr_hash"])
            item.update(output=event["seconds"], repeated=bool(last and last[0]==signature))
            previous[role] = signature,observed
    return checked


def audit(root):
    path = root/ARM
    agent = client()
    result = load(root/"terminal.json")
    scripts = participants(CASE, ARM, None)
    require(result == load(path/"result.json") and result["case"] == CASE+1
            and result["arm"] == ARM and result["delay"] == 0
            and load(path/"replies.json")==scripts and load(root/"settings.json")==settings(),
            "Terminal, settings or input mismatch")
    history = History(path)
    events = list(history.events.values())

    def get(kind, role=None):
        return [r for r in events if r["kind"]==kind and (role is None or r["role"]==role)]

    grants_and_leases(path, history, get, result, LIMIT)
    checks,jumps,winner,proof = verify_repair(path,CASE,get,result,fixed_first=False)
    orders = get("order")
    first = orders[0]
    require(first["source"]==agent.initial and first["decision"]["alarm"]
            and first["decision"]["wake-ms"]==900000
            and all(o["library_sha256"]==sha256(agent.library.encode()).hexdigest()
                    for o in orders if o.get("source")), "Unexpected profile or opening clock")
    payloads, cost = streams(root,path)
    sent, received = clients(path,"request"), clients(path,"response")
    author = get("model_request","architect")[:2]
    require(author[0]["purpose"]=="author" and 1 <= cost["calls"]==len(author)<=2
            and cost["wall"]>=result["wall"] and set(sent)==set(received)=={r["id"] for r in author},
            "Unexpected model access")
    turns = []
    for index, req in enumerate(author):
        uid = req["id"]
        ctx, = [e for e in get("context","architect") if e["request"] == uid]
        end, = [e for e in events if e["kind"] in ("model_reply","retired","ignored")
                and e["role"]=="architect" and e["request"]==uid]
        body = packet(sent[uid]["request"],LIMIT)
        k, = [k for k,(wire,_) in enumerate(payloads) if wire["body"]==body]
        wire,timing = payloads.pop(k)
        reply = check_trace(sent[uid],received[uid],req,wire,LIMIT)
        messages = load(path/(uid+".json"))
        head = json.loads(messages[2]["content"])
        p = ctx["projection"]
        require(body["messages"]==messages and messages[1]==dict(role="user",content=goal(CASE))
                and req["lease"]==ctx["lease"]==end["lease"]
                and req["seconds"]<=ctx["seconds"]<=end["seconds"]
                and p["status"]=="ready" and p["tokens"]==timing["prompt"]
                and p["reserve"]==LIMIT.output and p["limit"]==LIMIT.context,
                "Grant, counted context or delivered messages differ")
        if not index:
            board = head["board"]
            require(messages[0]["role"]=="system" and messages[0]["content"].startswith(agent.author+"\n\n")
                    and head["active"]==agent.initial and board["remaining"]==LIMIT.calls-1
                    and board["clock"]==first["observations"]["clock"]
                    and board["allocation"]["issued"]==["architect"]
                    and board["allocation"]["capacity"]==LIMIT.slots and not p["ids"],
                    "Changed first planner input")
        feedback = []
        for j in jumps:
            if j["digest"] in p["ids"]:
                receipt = history.memory.recall("architect",j["digest"])
                require(j["seconds"]<=ctx["seconds"] and dict(role="user",content=receipt) in messages[3:],
                        "Missing selected evidence")
                feedback.append(j["role"])
        turn = dict(timing, purpose=req["purpose"], request=req["seconds"], context=ctx["seconds"],
                    at=end["seconds"], terminal=end["kind"], feedback=feedback)
        turns.append(turn)
        if end["kind"]!="model_reply":
            continue
        require(reply["usage"]==end["usage"] and end["status"]=="accepted", "Unexpected reply")
        cutoff = author[index+1]["seconds"] if index+1<len(author) else float("inf")
        later = [e for e in events if end["seconds"]<=e["seconds"]<cutoff]
        body,_ = action_body(reply,True)
        source = None
        if req["purpose"]=="author":
            direct = first_commands(body,head["board"]["roster"]["authors"],assignments=True,proposal=True)
            selected = [e for e in later if e["kind"]=="direct"]
            if direct:
                commands,_,source = direct
                require(len(selected)==1 and selected[0]["workers"]==list(commands), "Direct team mismatch")
                for role, cmd in commands.items():
                    work = [e for e in later if e["kind"]=="launched" and e["role"]==role]
                    require(work and work[0]["operation"]==cmd, "Direct action not applied")
                turn.update(action="start", direct=list(commands))
            else:
                require(not selected, "Unexpected direct action")
                source = reply["text"]
                turn["action"] = "cut" if reply["truncated?"] else "declaration"
        else:
            action = parse(body, ("signal","revise","yield"))
            turn["action"] = action["action"]
            source = action.get("source")
        if source:
            submitted = [e for e in later if e["kind"]=="order" and e["role"]=="architect"
                         and e.get("source")==source]
            turn["digest"] = sha256(source.encode()).hexdigest()
            turn["orders"] = [(e["seconds"],e["decision"]["status"]) for e in submitted]
    require(not payloads, "Unmatched streams")
    for role, cmd in options(CASE).items():
        require(all(e["operation"]==cmd for e in get("launched",role)
                    if any(c["role"]==role and c["seconds"]>e["seconds"] for c in checks)),
                "Unrecognized candidate operation")
    grants = []
    for e in orders:
        d = e["decision"]
        if d["status"]!="scheduled":
            continue
        b = d["observations"]
        brief = d.get("brief",{})
        grants.append(dict(at=e["seconds"], sampled=b["clock"]["elapsed-ms"],
                           running=b["roster"]["running"], team=d["offer"]["team"],
                           granted=[x["role"] for x in d["issued"]], idle=d["idle"],
                           wake=d.get("wake-ms") if d.get("alarm") else None,
                           duties=dict(zip(brief.get("owners",[]),brief.get("save-due-ms",[]),strict=True))))
    before, after = load(root/"before.json"),load(root/"after.json")
    require(before["busy"]==after["busy"]==0 and before["model"]==after["model"],"Provider busy")
    policy = [(e["seconds"]-e["elapsed"],e["seconds"]) for e in orders]
    streams_used = [(t["start"],t["settled"]) for t in turns]
    both = interval_time(policy)+interval_time(streams_used)-interval_time(policy+streams_used)
    return dict(result, proof=proof, winner=winner, turns=turns, provider=cost, decisions=grants,
                commands=command_history(path,history,events,scripts),
                finishedDelta=after["finished"]-before["finished"],orders=interval_time(policy),
                inference=interval_time(streams_used), overlap=both, other=cost["wall"]-interval_time(policy+streams_used),
                checks=[(c["role"],c["seconds"],c["passed"]) for c in checks],
                backjumps=[(j["role"],j["seconds"]) for j in jumps])


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
