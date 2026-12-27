"""Audit planner answers and subsequent Lain allocations from a private archive only."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
from statistics import mean, median

from audit_meter import packet, read, rows
from audit_provider import check_supply, load, require
from audit_review import account
from dialogue import QUESTION as PROTOCOL, action_body, parse
from journal_tree import History
from question_control import (CASES, CANDIDATES, DELAY, LIMIT, NAMES, QUESTION,
                              body, check_cases, note, program, script, task)


def grants(path, h, get, total):
    journal = list(h.events.values())
    require(all(a["seconds"]<=b["seconds"] for a,b in zip(journal,journal[1:]))
            and journal[-1]["seconds"]<=total, "Journal time mismatch")
    requests = get("model_request")
    issues = [g for e in get("order") for g in e["decision"].get("issued",[])]
    require(issues==[dict(role=r["role"],request=r["lease"]) for r in requests] and
            len(issues)<=LIMIT.calls and all(r["role"]==h.nodes[h.owners[r["id"]]].role
            for r in requests), "Missing grant or journal")
    ledger = rows(path,"leases.jsonl")
    issued = [k for e in ledger for k in e["issued"]]
    settled = [e["receipt"] for e in ledger if e["action"] in ("accepted","retired")]
    require([e["seq"] for e in ledger]==list(range(len(ledger))) and
            len(issued)==len(set(map(tuple,issued)))==len(requests) and sorted(issued)==sorted(settled)
            and [k[0] for k in issued]==[r["lease"][0] for r in requests]
            and ledger[-1]["remaining"]==LIMIT.calls-len(issued) and not ledger[-1]["busy"]
            and ledger[-1]["idle"]==LIMIT.slots and not ledger[-1]["draining"],"Unsettled grants")
    first,review = get("model_request","architect")
    require(first["purpose"]=="author" and review["purpose"]=="consult"
            and h.owners[first["id"]]==h.owners[review["id"]] and not get("launched","architect"),
            "Unexpected planner activity")
    return review


def trace(path, request, wire, *, limits=LIMIT):
    sent, = (path/"traces").glob("*/*.request.json.gz")
    received, = (path/"traces").glob("*/*.response.json.gz")
    return check_trace(read(sent),read(received),request,wire,limits)


def check_trace(client,server,request,wire,limits):
    reply = server["response"]
    require(client["requestId"]==server["requestId"]==request["id"] and
            client["call"]==server["call"] and packet(client["request"],limits)==wire["body"] and
            reply["http-status"]==200 and reply["usage"]==wire["usage"] and
            reply["text"]==wire["text"] and reply["finish-reason"]==wire["finish"] and
            reply["truncated?"]==(wire["finish"]=="length"),"Provider trace mismatch")
    return reply


def inputs(path,h,get,i,arm,request,wire,delay,*,goal=task,source=program,question=QUESTION,partial=None):
    early = arm=="early" if partial is None else partial
    first,rest = get("launched","left")
    require(first["operation"]=="first" and rest["operation"]=="rest","Reporter changed")
    tests = CASES[i][1]
    observed = get("output","left")
    require(1<=len(observed)<=2 and first["seconds"]<=observed[0]["seconds"]<=rest["seconds"]
            and (len(observed)==1 or rest["seconds"]+delay<=observed[1]["seconds"]),
            "Unexpected test timing")
    for e,command,samples in zip(observed,["first","rest"],[tests[:1],tests[1:]]):
        data = note(samples)
        require(e["exit"]==0 and sha256(data.encode()).hexdigest()==e["stdout_hash"]
                and json.loads(h.memory.recall("left",e["ref"]))["stdout"]==data
                and h.memory.entries[e["ref"]]["readers"]==["left"],"Invalid reporter output")
    order, = [e for e in get("order")
              if any(x["request"]==request["lease"] for x in e["decision"].get("issued",[]))]
    dec = order["decision"]
    messages = load(path/(request["id"]+".json"))
    header = json.loads(messages[2]["content"])
    require(messages==wire["body"]["messages"] and messages[:2]==[dict(role="system",content=PROTOCOL),
            dict(role="user",content=goal(i))] and messages[2]["role"]=="user" and
            header["worker"]=="architect" and header["purpose"]=="consult" and
            header["policy"]==source(arm) and header["revisions"]==1 and
            header["experiment"]["events"]==order["observations"]["timeline"]==dec["observations"]["timeline"]
            and header["experiment"]["brief"]==dec["brief"]==dict(question=question)
            and header["clock"]==order["observations"]["clock"] and
            header["allocation"]["issued"]==[x["role"] for x in dec["issued"]]
            and dec["alarm"] and 0<dec["wake-ms"]<=90000,"Changed consultation")
    notes = [e for e in get("evidence","left") if e["category"]=="peer" and e["seconds"]<=request["seconds"]]
    ids = [e["ref"] for e in notes]
    ctx, = [e for e in get("context","architect") if e["request"]==request["id"]]
    p = ctx["projection"]
    require(ids==(["turn-2"] if early else ["turn-2","turn-4"]) and
            p["ids"]==ids and p["status"]=="ready" and p["reserve"]==LIMIT.output
            and p["tokens"]==wire["usage"]["prompt_tokens"] and p["limit"]==LIMIT.context
            and header["history"]["recent"]==[dict(id=k,kind="peer") for k in ids]
            and len(messages)==3+len(ids) and notes[0]["seconds"]<=rest["seconds"]<=request["seconds"]
            and (request["seconds"]<rest["seconds"]+delay if early
                 else observed[1]["seconds"]<=notes[1]["seconds"]<=request["seconds"]),
            "Incorrect observation prefix")
    for j,(e,msg) in enumerate(zip(notes,messages[3:],strict=True)):
        require(e["readers"]==["left","architect"] and msg["role"]=="user"
                and msg["content"]==h.memory.recall("architect",ids[j])
                and json.loads(msg["content"])==dict(worker="left",ref=ids[j],
                    label=("early","full")[j],unverified_message=note(tests if j else tests[:1])),
                "Wrong handoff or disclosure")
    require([r["kind"] for r in header["experiment"]["events"]]==["open","signal-early","signal-full"][:len(ids)+1],
            "Unexpected timeline")
    return dict(note=notes[0]["seconds"],rest=rest["seconds"],expected=rest["seconds"]+delay,
                delivered=observed[1]["seconds"] if len(observed)==2 else None,
                request=request["seconds"],context=ctx["seconds"],records=len(ids))


def decision(get,req,reply):
    raw,_ = action_body(reply,True)
    action = parse(raw,["signal","yield","revise","invalid"])
    responses = [r for r in get("model_reply","architect") if r["request"]==req["id"]]
    if not responses:
        require(any(r["request"]==req["id"] for r in get("retired","architect")) and
                not get("intent","architect"),"Missing retirement")
        return dict(action="retired",choice=None,reply=None,decision=None)
    response, = responses
    intent, = get("intent","architect")
    require(response["usage"]==reply["usage"] and response["seconds"]<=intent["seconds"] and
            intent["action"]==action["action"],"Wrong author decision")
    kind = action["action"]
    choice = None
    if kind=="signal":
        signal, = get("signal","architect")
        effect, = [e for e in get("effect","architect") if e["after"]==response["id"]]
        require(signal["after"]==effect["id"] and intent["after"]==signal["id"] and
                signal["name"]==action["name"],"Unbound answer")
        if action["name"] in NAMES:
            choice = CANDIDATES[NAMES.index(action["name"])]
        else:
            kind = "unknown"
    elif kind=="revise":
        revision, = get("order","architect")[1:]
        require(revision["source"]==action["source"],"Changed policy revision")
    elif reply["truncated?"]:
        kind = "truncated"
    return dict(action=kind,choice=choice,reply=response["seconds"],decision=intent["seconds"])


def patch_bytes(expr):
    def blob(data):
        return sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()[:7]
    return (f"diff --git a/answer.py b/answer.py\nindex {blob(body('None'))}..{blob(body(expr))} 100644\n"
            f"--- a/answer.py\n+++ b/answer.py\n@@ -1,2 +1,2 @@\n def solve(x):\n-    return None\n"
            f"+    return {expr}\n").encode()


def selection(get,info,issued,jumps,expected):
    first = info["choice"]
    if first:
        require(issued and issued[0]["role"]==first and info["decision"]<=issued[0]["seconds"],
                "Planner choice did not reach a worker")
        d = next(e["decision"] for e in get("order") if e["seconds"]>=info["decision"]
                 and any(x["role"] in CANDIDATES for x in e["decision"].get("issued",[])))
        require([x["role"] for x in d["issued"] if x["role"] in CANDIDATES]==[first]
                and any(x["source"]=="architect" and x["kind"]=="signal-"+NAMES[CANDIDATES.index(first)]
                        for x in d["observations"]["timeline"]),"Missing decision edge")
    elif info["action"]!="revise":
        require(not issued,"An abstention granted candidate work")
    if first and first!=expected and jumps:
        after = next(o for o in get("order") if o["seconds"]>jumps[0]["seconds"]
                     and o["decision"].get("issued"))
        require({x["role"] for x in after["decision"]["issued"]}==set(CANDIDATES)-{first}
                and any(r["kind"]=="refutation" and r["source"]==first
                        for r in after["observations"]["timeline"]),"Missing parallel alternatives")


def outcomes(path,h,get,i,info,result,*,verify_selection=selection):
    # Independent reference per case, in candidate order. No model text executes.
    expected = ("tool","right","late","late","right")[i]
    patches = {r:patch_bytes(expr) for r,(expr,_) in zip(CANDIDATES,CASES[i][2],strict=True)}
    issued = [r for r in get("model_request") if r["role"] in CANDIDATES]
    checks = get("checked")
    jumps = get("backjump")
    verify_selection(get,info,issued,jumps,expected)
    first = info["choice"]
    require(len({c["role"] for c in checks})==len(checks)
            and [e["digest"] for e in checks if not e["passed"]]==[j["digest"] for j in jumps],
            "Repeated check or missing backjump")
    for c in checks:
        role = c["role"]
        launched, = get("launched",role)
        snap, = get("snapshot",role)
        require(launched["operation"]=="apply" and launched["seconds"]<=snap["seconds"]<=c["seconds"]
                and c["head"]==snap["head"] and
                c["digest"]==snap["digest"]==sha256(patches[role]).hexdigest()
                and c["passed"]==(role==expected),"Incorrect candidate check")
    for j in jumps:
        require(j["supports"]==1 and h.memory.entries[j["digest"]]["kind"]=="refutation"
                and not any(r["role"]==j["role"] and r["seconds"]>j["seconds"] for r in issued),
                "Refuted branch repeated or unexplained")
    proof = winner = None
    if result["verified"]:
        verify, = get("verified")
        promote, = get("promoted")
        proof,winner = verify["seconds"],promote["role"]
        require([c["role"] for c in checks if c["passed"]]==[winner]==[expected]
                and verify["proof"]["premise-count"]==3 and verify["proof"]["status"]=="verified"
                and promote["seconds"]<=proof and
                {e["role"] for e in get("released")}=={"left",*CANDIDATES}
                and (path/"model.patch").read_bytes()==patches[winner] and
                promote["digest"]==result["patch"]==sha256(patches[winner]).hexdigest(),
                "Unverified promotion")
    else:
        require(get("unverified") and not get("promoted") and not get("verified")
                and not (path/"model.patch").exists(),"Unaccounted result")
    return dict(winner=winner,proof=proof,verified=result["verified"],firstCorrect=first==expected,
                grants=result["grants"],checked=len(checks),backjumps=len(jumps),
                dispatch=issued[0]["seconds"] if issued else None,
                earlyProof=proof is not None and proof<info["expected"],
                withdrawn=bool(get("withdraw","left")))


def session(path,i,arm,result,wire,reply,delay=DELAY):
    h = History(path)
    journal = list(h.events.values())
    def get(kind,role=None):
        return [r for r in journal if r["kind"]==kind and (role is None or r["role"]==role)]
    require(result==load(path/"result.json") and result["case"]==i+1 and result["arm"]==arm
            and result["delay"]==delay and result["grants"]==len(get("model_request"))
            and get("order")[1]["source"]==program(arm)
            and get("order")[1]["decision"]["status"]=="scheduled","Result or program differs")
    review = grants(path,h,get,result["wall"])
    details = inputs(path,h,get,i,arm,review,wire,delay)
    details.update(decision(get,review,reply))
    details.update(outcomes(path,h,get,i,details,result))
    orders = get("order")
    waits = [e["decision"]["preparation"]["restore-wait-ns"]/1e9 for e in orders
             if "restore-wait-ns" in e["decision"].get("preparation",{})]
    decision_at, dispatch_at, proof_at = (details[k] for k in ("decision","dispatch","proof"))
    details.update(firstReport=details["note"]-get("model_request","left")[0]["seconds"],
                   toRequest=details["request"]-details["note"],
                   toAnswer=decision_at-details["request"] if decision_at else None,
                   toGrant=dispatch_at-decision_at if dispatch_at and decision_at else None,
                   toProof=proof_at-dispatch_at if proof_at and dispatch_at else None,
                   restores=len(waits),restoreWait=sum(waits),orders=len(orders))
    require(all(t is None or t>=0 for t in (details[k] for k in
            ("firstReport","toRequest","toAnswer","toGrant","toProof"))),"Out-of-order feedback")
    return dict(details,wall=result["wall"],allocation=sum(e["elapsed"] for e in orders),
                projection=sum(e["elapsed"] for e in get("context")))


def audit_arm(path,i,arm,result,owners,charges):
    a,wire = account(path,True,owners,charges,limits=LIMIT)
    require(not a["cancelled"] and result["wall"]<=a["total"] and
            load(path/"replies.json")==script(i,arm),"Unexpected fixture or release")
    req, = [r for r in rows(path,"events.jsonl") if r.get("purpose")=="consult"]
    reply = trace(path,req,wire)
    details = session(path,i,arm,result,wire,reply)
    if details["verified"]:
        details["afterProof"] = a["total"]-details["proof"]
    return dict(a,**details,reasoning=wire["usage"]["completion_tokens_details"]["reasoning_tokens"])


def describe(items):
    return dict(mean=mean(items),median=median(items),low=min(items),high=max(items)) if items else None


def scripted(path):
    """Audit the fixed counterexample separately. It has no provider stream."""
    plan = script(0,"full","amber")
    require(load(path/"replies.json")==plan,"Different counterexample")
    journal = rows(path,"events.jsonl")
    request, = [e for e in journal if e.get("purpose")=="consult"]
    uid = request["id"]
    usage, = [e["usage"] for e in journal if e["kind"]=="model_reply" and e["request"]==uid]
    reply = dict(plan["architect"][1],usage=usage,**{"truncated?":False,"finish-reason":"stop"})
    wire = dict(body=dict(messages=load(path/(uid+".json"))),usage=usage)
    record = session(path,0,"full",load(path/"result.json"),wire,reply,delay=2)
    require(record["backjumps"] and record["verified"],"Expected recovery")
    return record


def audit(root):
    check_cases()
    terminal = load(root/"terminal.json")
    require(len(terminal)==len(CASES),"Incomplete pairs")
    owners,charges,pairs = set(),{},[]
    for i,rec in enumerate(terminal):
        order = ["early","full"] if i%2==0 else ["full","early"]
        require(list(rec)==order,"Changed pair order")
        arms = {arm:audit_arm(root/str(i+1)/arm,i,arm,rec[arm],owners,charges) for arm in order}
        pairs.append(dict(case=i+1,**arms))
    check_supply(root,charges,owners=2*len(CASES),limits=LIMIT)
    matched = [p for p in pairs if p["early"]["verified"] and p["full"]["verified"]]
    groups = {}
    for arm in ("early","full"):
        group = [p[arm] for p in pairs]
        groups[arm] = dict(counts={k:sum(r[k] for r in group) for k in
            ("verified","firstCorrect","withdrawn","backjumps","earlyProof","grants","calls","tokens",
             "reasoning","prompt","completion","checked","orders","restores")},
            timings={k:describe([r[k] for r in group if r.get(k) is not None])
            for k in ("note","request","decision","dispatch","allocation","projection","inference","wall","total",
                      "firstReport","toRequest","toAnswer","toGrant","toProof","afterProof","restoreWait")},
            matched={k:describe([p[arm][k] for p in matched]) for k in ("proof","total")})
    return dict(groups=groups,matched=len(matched),calls=len(charges),pairs=pairs,
                total=sum(p[a]["total"] for p in pairs for a in ("early","full")),
                differences={k:describe([p["full"][k]-p["early"][k] for p in matched])
                             for k in ("proof","total")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder.resolve()),indent=2))
