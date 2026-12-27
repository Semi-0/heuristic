"""Audit local worker choices from frozen journals, streams, grants and patches."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

from audit_meter import packet, read, rows
from audit_provider import check_supply, load, transcript
from audit_questions import patch_bytes
from dialogue import action_body, parse
from journal_tree import History
from task_owner import reconcile
from worker_control import ARMS, LIMIT, PLAN, SIBLING, goal, q, replies, require


def ledger(path, history, get, result, limits, plan, team):
    grants_and_leases(path,history,get,result,limits)
    opening=get("order")[1]
    require(opening["source"]==plan and opening["decision"]["status"]=="scheduled"
            and [r["role"] for r in opening["decision"]["issued"]]==team,"Unexpected initial plan")


def grants_and_leases(path, history, get, result, limits):
    events = list(history.events.values())
    require(all(a["seconds"] <= b["seconds"] for a,b in zip(events,events[1:]))
            and events[-1]["seconds"] <= result["wall"], "Journal clock")
    effects = [r["ticket"] for r in get("effect")]
    require(len(effects) == len(set(effects)) and sorted(effects) ==
            sorted(r["ticket"] for r in get("receipt")+get("withdraw")), "Outstanding ticket")
    requests = get("model_request")
    orders = get("order")
    issued = [item for o in orders for item in o["decision"].get("issued", [])]
    require(len(requests) == result["grants"] <= limits.calls
            and issued == [dict(role=r["role"], request=r["lease"]) for r in requests]
            and all(history.nodes[history.owners[r["id"]]].role == r["role"] for r in requests),
            "Unexpected plan or missing role")
    leases = rows(path, "leases.jsonl")
    keys = [k for e in leases for k in e["issued"]]
    done = [e["receipt"] for e in leases if e["action"] in ("accepted","retired")]
    last = leases[-1]
    require([e["seq"] for e in leases] == list(range(len(leases)))
            and len(keys) == len(set(map(tuple, keys))) == len(requests)
            and [k[0] for k in keys] == [r["lease"][0] for r in requests]
            and sorted(keys) == sorted(done) and last["remaining"] == limits.calls-len(keys)
            and last["idle"] == limits.slots and not last["busy"] and not last["draining"],
            "Unsettled grants")


def regression_notice(ref,worker):
    """Expected wire value for the public regression fixture."""
    return dict(ref=ref,worker=worker,refuted="candidate",reason="Regression failed.",
                scope="Only this candidate was rejected. Other changes need their own check.")


def calls(path, get, charges, i, memory, limits, goal):
    owner = load(path/"owner.json")
    balance = load(path/"balance.json")
    reconcile(balance["balance"], balance["charges"], path/"meter.jsonl")
    meter = rows(path,"meter.jsonl")
    work = get("model_request","tool")
    kinds = ["request","count","reserve","settle","trace"]
    require(owner["route"] == "http" and 0 < len(work) <= limits.calls
            and [r["event"] for r in meter] == ["open"]+kinds*len(work)+["close"]
            and [r["seq"] for r in meter] == list(range(len(meter)))
            and meter[0]["limits"] == asdict(limits)
            and all(meter[-1][k] == v for k,v in balance["balance"].items())
            and all(e["used"]+e["held"]+e["free"] == limits.tokens for e in meter)
            and all(a["seconds"] <= b["seconds"] for a,b in zip(meter,meter[1:]))
            and meter[-1]["seconds"] <= balance["elapsed"], "Unexpected provider activity")
    archive = path/"meter.streams"
    require(archive.stat().st_mode & 0o077 == 0 and
            {f.name for f in archive.iterdir()} ==
            {e["id"]+".stream.gz" for e in meter if e["event"]=="request"}, "Archive mismatch")
    def traces(suffix):
        items = [read(f) for f in (path/"traces").glob("*/*."+suffix+".json.gz")]
        require(len(items) == len(work) and {e["requestId"] for e in items} ==
                {r["id"] for r in work}, "Missing or unexpected real call")
        return {r["requestId"]:r for r in items}
    clients, servers = traces("request"), traces("response")
    intents = [e["instruction"] for e in get("effect","tool") if e["instruction"]["op"]=="intent"]
    turns = []
    for n,(r,context,reply,ins,intent) in enumerate(zip(
            work,get("context","tool"),get("model_reply","tool"),intents,get("intent","tool"),strict=True)):
        request,count,res,paid,trace = meter[1+n*5:6+n*5]
        uid = request["id"]
        cap = res.get("cap",limits.output)
        require(uid not in charges and all(e["id"]==uid for e in (count,res,paid,trace))
                and limits.permits(cap) and context["projection"]["reserve"]==cap
                and not paid["cancelled"] and res["held"]==res["prompt"]+cap
                and not paid["held"], "Provider receipt mismatch")
        wire = transcript(archive,uid,count,res,paid,trace,False,limits=limits)
        charges[uid] = (owner["owner"],res["prompt"],cap,paid["completion"],paid["finish"])
        # The proxy assigns its own ID. Match the complete packet and reply
        # on each sequential request, independently of the journal ID.
        key = r["id"]
        sent, received = clients[key],servers[key]
        body = received["response"]
        messages = wire["body"]["messages"]
        header = json.loads(messages[2]["content"])
        require(sent["call"] == received["call"] and packet(sent["request"],limits) == wire["body"]
                and messages == load(path/(key+".json")) and messages[1]["content"]==goal(i)
                and header["worker"]=="tool" and header["purpose"]==r["purpose"]
                and body["http-status"] == 200 and body["text"]==wire["text"]
                and body["finish-reason"]==wire["finish"] and not wire["tool"]
                and body["truncated?"] == (wire["finish"]=="length")
                and context["request"] == reply["request"] == key
                and reply["lease"] == r["lease"] and reply["status"]=="accepted"
                and r["seconds"] <= context["seconds"] <= reply["seconds"] <= intent["seconds"]
                and body["usage"] == wire["usage"] == reply["usage"], "Response or context mismatch")
        payload,_ = action_body(body, True)
        action = parse(payload,ins["choices"],peers=ins.get("peers",()),reports=ins.get("reports",()))
        require(action["action"]==intent["action"], "Action differs from model reply")
        selected = action.get("command")
        if selected is not None:
            require(any(e["operation"]==selected and e["seconds"]>=intent["seconds"]
                        for e in get("launched","tool")), "Model command missing")
        ids = context["projection"]["ids"]
        feedback = []
        delivered = {}
        # Older refutations were plain text. A scoped receipt also names
        # the worker whose candidate failed. Check the original binding.
        for ref,msg in zip(ids,messages[3:],strict=True):
            raw = memory.recall("tool",ref)
            if memory.entries[ref]["kind"]=="refutation":
                jump, = [e for e in get("backjump") if e["digest"]==ref and e["seconds"]<=r["seconds"]]
                expected=regression_notice(ref,jump["role"])
                require(raw==msg["content"] and memory.entries[ref]["worker"]==jump["role"] and
                        (raw=="Regression failed for "+ref or json.loads(raw)==expected),
                        "Missing or changed refutation")
            else:
                value = json.loads(msg["content"])
                require(value==dict(json.loads(raw),ref=ref),"Edited observation")
                delivered[ref] = value
        for e in get("output","tool"):
            if e["ref"] in ids:
                require(e["seconds"] <= r["seconds"] and any(
                    d.get("ref")==e["ref"] and d["exit"]==e["exit"]
                    and sha256(d["stdout"].encode()).hexdigest()==e["stdout_hash"]
                    and sha256(d["stderr"].encode()).hexdigest()==e["stderr_hash"]
                    for d in delivered.values()), "Feedback not delivered")
                feedback.append(e["ref"])
        turns.append(dict(action=intent["action"], command=selected if selected in q.NAMES else None,
                          prompt=res["prompt"],completion=paid["completion"],finish=paid["finish"],
                          refutations=len(ids)-len(delivered),
                          reasoning=wire["usage"]["completion_tokens_details"]["reasoning_tokens"],
                          held=paid["seconds"]-res["seconds"],feedback=feedback))
    require(sum(t["prompt"]+t["completion"] for t in turns)==balance["charges"]["used"],
            "Wrong billed usage")
    return turns,balance["elapsed"]

def gate(path, request, label):
    record = load(path/(request["id"]+".gate.json"))
    require(record["marker"]==label and record["end"]>=record["start"], "Wrong delivery gate")
    return dict(observed=record["observed"],wait=(record["end"]-record["start"])/1000)


def trial(path,i,arm,result,charges,*,limits,plan,team,goal,replies,cases=q.CASES,
          answers=("blue","amber","coral","coral","amber")):
    h = History(path)
    def get(kind,role=None):
        return [r for r in h.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    require(result == load(path/"result.json") and result["case"]==i+1 and result["arm"]==arm
            and load(path/"replies.json")==replies(i,arm,None), "Wrong case or scripted action")
    ledger(path,h,get,result,limits,plan,team)
    turns,total = calls(path,get,charges,i,h.memory,limits,goal)
    require(result["wall"] <= total, "Wall accounting")
    choices = cases[i][2]
    patches = {name:patch_bytes(expr) for name,(expr,_) in zip(q.NAMES,choices,strict=True)}
    expected = answers[i]
    checks,jumps,orders = get("checked"),get("backjump"),get("order")
    require([e["digest"] for e in checks if not e["passed"]] == [e["digest"] for e in jumps]
            and len({c["digest"] for c in checks})==len(checks)
            and all(j["supports"]==1 and h.memory.entries[j["digest"]]["kind"]=="refutation"
                    for j in jumps), "Missing learning or redundant check")
    for role in team:
        for launched,out in zip(get("launched",role),get("output",role),strict=True):
            cmd = launched["operation"]
            data = json.loads(h.memory.recall(role,out["ref"]))
            require(data["command"]==cmd and data["exit"]==out["exit"] and
                    (out["exit"]!=0 if cmd not in patches else
                     out["exit"]==0 and data["stdout"].encode()==q.body(choices[q.NAMES.index(cmd)][0])),
                    "Recorded checkout differs from the requested edit")
    for c in checks:
        role = c["role"]
        edits = [r for r in get("launched",role) if r["seconds"]<c["seconds"] and r["operation"] in patches]
        name = edits[-1]["operation"]
        require(c["digest"]==sha256(patches[name]).hexdigest()
                and c["passed"]==(name==expected)
                and any(s["head"]==c["head"] and s["digest"]==c["digest"] and
                        edits[-1]["seconds"]<=s["seconds"]<=c["seconds"] for s in get("snapshot",role)),
                "Wrong patch or verdict")
    proof = None
    if result["verified"]:
        ok, = get("verified")
        saved, = get("promoted")
        proof = ok["seconds"]
        require([e["role"] for e in checks if e["passed"]]==["tool"] and saved["role"]=="tool"
                and saved["digest"]==result["patch"]==sha256(patches[expected]).hexdigest()
                and (path/"model.patch").read_bytes()==patches[expected]
                and ok["proof"]["status"]=="verified" and ok["proof"]["premise-count"]==3
                and saved["seconds"]<=proof and {e["role"] for e in get("released")}==
                {"left","right","late","tool"}, "Incomplete proof")
    else:
        require(get("unverified") and not get("verified") and not get("promoted")
                and not (path/"model.patch").exists(), "Missing failure receipt")

    return dict(arm=arm,case=i+1,turns=turns,verified=result["verified"],proof=proof,
                wall=total,solver=result["wall"],grants=result["grants"],backjumps=len(jumps),
                orders=len(orders),allocation=sum(e["elapsed"] for e in orders),
                projection=sum(e["elapsed"] for e in get("context")),calls=len(turns),
                model=sum(t["held"] for t in turns),tokens=sum(t["prompt"]+t["completion"] for t in turns),
                reasoning=sum(t["reasoning"] for t in turns),
                feedback=sum(bool(t["feedback"]) for t in turns)),get


def session(path,i,arm,result,charges):
    stats,get = trial(path,i,arm,result,charges,limits=LIMIT,plan=PLAN,team=["tool","right"],
                      goal=goal,replies=replies)
    turns = stats["turns"]
    checks,jumps,orders = get("checked"),get("backjump"),get("order")
    require(get("launched","right")[0]["operation"]==SIBLING[i] and
            checks[0]["role"]=="right" and not checks[0]["passed"], "Missing scripted rejection")
    right = gate(path,get("model_request","right")[1],"decision-ready")
    worker = None
    queued = False
    wait = delay = decision = None
    if len(turns)>=2:
        worker = gate(path,get("model_request","tool")[1],"sibling-read")
        received = get("model_reply","tool")[1]["seconds"]
        intent = get("intent","tool")[1]
        deferred = [e for e in orders if jumps[0]["seconds"]<e["seconds"]<received]
        queued = (right["observed"] and worker["observed"] and len(deferred)==1
                  and deferred[0]["decision"]["status"]=="consume")
        if queued and intent["action"]=="submit" and get("checked","tool"):
            checked = get("checked","tool")[0]["seconds"]
            between = [e for e in orders if received<e["seconds"]<checked]
            require(len(between)==int(arm=="default") and all(
                    e["decision"].get("issued")==[] and e["seconds"]<intent["seconds"] for e in between),
                    "Unexpected work after queued submission")
            if turns[0]["command"] is not None:
                require(get("output","tool")[0]["ref"] in turns[1]["feedback"], "Missing edit feedback")
            wait = sum(e["elapsed"] for e in between)
            delay = checked-received
            decision = intent["seconds"]-received
    return dict(stats,siblingGate=right,workerGate=worker,queued=queued,intervening=wait,
                replyToCheck=delay,replyToIntent=decision)


def audit(root):
    terminal = load(root/"terminal.json")
    require(len(terminal)==len(q.CASES)==5,"Missing trials")
    charges,pairs = {},[]
    for i,rec in enumerate(terminal):
        require(tuple(rec)==(ARMS if i%2==0 else ARMS[::-1]),"Incorrect trial order")
        pairs.append({arm:session(root/str(i+1)/arm,i,arm,rec[arm],charges) for arm in rec})
    check_supply(root,charges,owners=2*len(pairs),limits=LIMIT)
    match = [pair for pair in pairs if all(a["verified"] for a in pair.values())]
    timing = [pair for pair in match if all(a["replyToCheck"] is not None for a in pair.values())]
    totals = {}
    for arm in ARMS:
        totals[arm] = {k:sum(p[arm][k] for p in pairs)
                       for k in ("verified","calls","grants","queued","tokens","reasoning","feedback","backjumps")}
    def stats(subset,keys):
        result = {}
        for k in keys:
            if subset:
                delta = [p["default"][k]-p["priority"][k] for p in subset]
                result[k] = dict(default=mean(p["default"][k] for p in subset),
                                 priority=mean(p["priority"][k] for p in subset),
                                 meanSaved=mean(delta),medianSaved=median(delta),wins=sum(d>0 for d in delta))
        return result
    return dict(pairs=pairs,totals=totals,matched=len(match),timed=len(timing),
                success=stats(match,("proof","wall","model","allocation","projection")),
                delivery=stats(timing,("replyToIntent","replyToCheck","intervening")))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder.resolve()),indent=2))
