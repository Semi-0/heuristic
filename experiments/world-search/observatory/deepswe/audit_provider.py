"""Read the local protocol diagnostic, including unsuccessful ranking turns.

The default mode never connects to the model. --recount uses only /tokenize.
"""
import argparse
from contextlib import closing
from dataclasses import asdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import uuid

from audit_meter import MODEL, encode, packet, read, require, rows
from meter import count, valid_usage
from provider_control import LIMITS, NATIVE, TASK, passed
from provider_trace import RESPONSE


def load(path):
    return json.loads(path.read_bytes())


def transcript(directory, uid, measured, reserved, paid, receipt, recount, *, limits=LIMITS,
               withdrawn=False):
    require(str(uuid.UUID(uid))==uid, "Invalid archive key")
    with gzip.open(directory/(uid+".stream.gz")) as archive:
        wire = archive.readline(32*1024**2+1)
        require(wire.endswith(b"\n"), "Request missing")
        wire = wire[:-1]
        stream = archive.read(RESPONSE+1)
    body = packet(json.loads(wire), limits)
    require(encode(body)==wire and len(wire)==receipt["request_bytes"]
            and sha256(wire).hexdigest()==measured["digest"]
            and len(body["messages"])==measured["messages"]
            and len(body.get("tools",[]))==measured["tools"], "Changed request")
    require(receipt["terminal"] and not receipt["error"]
            and 0<receipt["first_ns"]<=receipt["elapsed_ns"]
            and 0<len(stream)==receipt["response_bytes"]<=RESPONSE
            and sha256(stream).hexdigest()==receipt["response_sha256"], "Damaged response")
    lines = [s[5:].strip() for s in stream.splitlines() if s.startswith(b"data:")]
    require(stream.endswith(b"\n") and lines.pop()==b"[DONE]", "Missing terminal event")
    text, tool, function = [], {}, {}
    usage = finish = None
    for line in lines:
        event = json.loads(line)
        require(event["id"]=="chatcmpl-"+uid and event["model"]==MODEL and not event.get("error")
                and len(event["choices"])<=1 and usage is None, "Foreign or extra chunk")
        usage = event.get("usage")
        for choice in event["choices"]:
            require(choice["index"]==0 and finish is None, "Duplicate choice")
            finish = choice.get("finish_reason")
            delta = choice["delta"]
            text.append(delta.get("content") or "")
            for part in delta.get("tool_calls") or []:
                require(part["index"]==0, "Extra native command")
                for key in ("id","type"):
                    if part.get(key):
                        require(key not in tool, "Duplicate tool field")
                        tool[key] = part[key]
                for key,value in part.get("function",{}).items():
                    function[key] = function.get(key,"")+(value or "")
    prompt = reserved["prompt"]
    require(finish==paid["finish"] and prompt==paid["prompt"]
            and body["max_tokens"]==reserved.get("cap",limits.output)
            and valid_usage(prompt,body["max_tokens"],usage,finish,withdrawn=withdrawn)
            and usage["completion_tokens"]==paid["completion"], "Usage mismatch")
    if recount:
        require(count(body)==prompt, "Different tokenizer count")
    return dict(body=body, usage=usage, finish=finish, text="".join(text),
                tool=dict(tool,function=function) if tool or function else None)


def leg(root, name, charges, recount, *, limits=LIMITS, review=None, expected_calls=None):
    path = root/name
    owner = load(path/"owner.json")
    archive = path/"meter.streams"
    require(owner["route"]==("unix" if name=="acp" else "http")
            and archive.stat().st_mode & 0o077 == 0, "Wrong route or exposed archive")
    log = rows(path,"meter.jsonl")
    cancelled = name=="cancel"
    count = limits.calls if expected_calls is None else expected_calls
    require(0<count<=limits.calls, "Unexpected number of calls")
    pattern = ["request","count","reserve","settle","trace"]
    kinds = (["request","count","reserve","cancel","close","settle","trace"]
             if cancelled else pattern*count+["close"])
    require([e["event"] for e in log]==["open"]+kinds and log[0]["limits"]==asdict(limits),
            "Unexpected diagnostic sequence")
    balance = load(path/"balance.json")
    state = dict(calls=0,used=0,free=limits.tokens,held=0,active=0,preparing=0,unresolved=0,closed=False)
    calls, messages, files = [], [], set()
    prior = 0
    for seq,e in enumerate(log):
        op, uid = e["event"], e["id"]
        require(e["seq"]==seq and prior<=e["seconds"]<=balance["elapsed"], "Clock or sequence changed")
        prior = e["seconds"]
        if op in ("open","close"):
            require(uid is None, "Invalid scope")
            state["closed"] = op=="close"
        elif op=="request":
            request = e
            state["calls"] += 1
            state["preparing"] = 1
        else:
            require(uid==request["id"], "Crossed requests")
            if op=="count":
                measured = e
            elif op=="reserve":
                reserved = e
                held = e["prompt"]+limits.output
                require(held<=min(state["free"],limits.context),"Admission exceeded budget")
                state.update(preparing=0,active=1,held=held)
            elif op=="cancel":
                state["closed"] = True
            elif op=="settle":
                paid = e
                require(e["cancelled"]==cancelled, "Changed cancellation")
                state.update(held=0,active=0,used=state["used"]+e["prompt"]+e["completion"])
            elif op=="trace":
                require(uid not in charges, "Duplicate request")
                charges[uid] = (owner["owner"],reserved["prompt"],limits.output,paid["completion"],paid["finish"])
                files.add(uid+".stream.gz")
                reply = transcript(archive,uid,measured,reserved,paid,e,recount,limits=limits)
                messages.append(reply)
                use = reply["usage"]
                calls.append(dict(prompt=use["prompt_tokens"],completion=use["completion_tokens"],
                    cached=use["prompt_tokens_details"]["cached_tokens"],
                    reasoning=use["completion_tokens_details"]["reasoning_tokens"],
                    tools=measured["tools"],finish=reply["finish"],countSeconds=measured["cost"],
                    firstSeconds=e["first_ns"]/1e9,reservedSeconds=paid["seconds"]-reserved["seconds"]))
        state["free"] = limits.tokens-state["used"]-state["held"]
        require(all(e[k]==v for k,v in state.items()), "Inconsistent meter")
    require({item.name for item in archive.iterdir()}==files and balance["balance"]==state and
            balance["charges"]==dict(calls=len(calls),used=state["used"],busy=0,held=0),
            "Incomplete archive or unresolved balance")
    result = load(path/"result.json")
    if cancelled:
        status = load(path/"cancel.json")
        require(status["id"]==uid and status["before"]=={k:reserved[k] for k in state}
                and status["after"]=={k:log[5][k] for k in state}
                and result==dict(cancelled=True), "Early release")
        outcome = dict(result,heldAtClose=reserved["held"],drainSeconds=paid["seconds"]-log[5]["seconds"])
    elif review is not None:
        outcome = review(path,messages,result)
    elif name=="ddb":
        outcome = ranking(path,messages,result)
    else:
        outcome = native(path,messages,result)
    return dict(wall=balance["elapsed"],tokens=state["used"],calls=calls,outcome=outcome,
                outsideReservations=balance["elapsed"]-sum(c["reservedSeconds"] for c in calls))


def ranking_trace(path, messages, limits, *, observed, exits):
    """Reconstruct role-local history and compare every projection with the transmitted request."""
    events = rows(path,"events.jsonl")
    previous, seen = {}, set()
    elapsed = 0
    for event in events:
        require(event["after"]==previous.get(event["role"]) and event["id"] not in seen
                and elapsed<=event["seconds"],"Broken journal order")
        previous[event["role"]] = event["id"]
        seen.add(event["id"])
        elapsed = event["seconds"]
    def get(kind):
        return [r for r in events if r["kind"]==kind]
    leases = rows(path,"leases.jsonl")
    proof = get("verified")
    expected = ["open"]+["observed","scheduled","accepted"]*limits.calls
    require(len(proof)<=1 and [e["action"] for e in leases]==expected+["verified"]*len(proof)
            and bool(leases[-1].get("sealed"))==bool(proof)
            and (not proof or leases[-1]["premise-count"]==proof[0]["proof"]["premise-count"])
            and not leases[-1]["busy"] and leases[-1]["remaining"]==0, "Unexpected grants")
    file, = path.glob("replay/*/*-context.jsonl")
    public = rows(file.parent,file.name)
    bundle = (file.parent/"replay.html").read_text().split('id="data">',1)[1].split('</script>',1)[0]
    require(json.loads(bundle)==[dict(name=file.name,events=public)] and
            [e["seq"] for e in public]==list(range(len(public))), "Changed replay")
    traces = [read(f) for f in (path/"model-traces").rglob("*.json.gz")]
    require(len(traces)==2*limits.calls and len(get("order"))==len(messages)==limits.calls,
            "Unaccounted model traffic")
    obs = get("observation")
    require([(r["ref"],r["exit"]) for r in obs]==exits,"Changed observations")
    markers = [row["text"].split()[1] for row in obs if row["exit"]]
    require(not any(term in bundle for term in (*markers,"prioritize","Decision","writer",TASK)),
            "Private data published")
    labels = {e["ref"]:f"E{i+1}" for i,e in enumerate(obs)}
    for row,entry,pub in zip(obs,get("archive"),[p for p in public if p["action"]=="remember"],strict=True):
        require(entry["receipt"]==dict(id=row["ref"],tokens=pub["tokens"])
                and pub["id"]==labels[row["ref"]] and pub["needs"]==[],"Changed archive")
    spent, mixed = 0, False
    reviews = [e for e in public if e["action"]=="compose"]
    for i,(reply,request,context,receipt,shown) in enumerate(zip(
            messages,get("model_request"),get("context"),get("receipt"),reviews,strict=True)):
        uid = request["id"]
        projection = context["projection"]
        index = 2+3*i
        require(request["lease"]==context["lease"]==[index,"writer"] and
                leases[index]["issued"]==[leases[index+1]["receipt"]]==[[index,"W1"]]
                and leases[index]["idle"]==3 and leases[index]["signals"]=={
                    "tokens-held":0,"tokens-spent":spent,"tokens-free":limits.tokens-spent,"calls-free":limits.calls-i},
                "Unlinked grant")
        spent += reply["usage"]["total_tokens"]
        sent, = [e for e in traces if e["requestId"]==uid and "request" in e]
        got, = [e for e in traces if e["requestId"]==uid and "response" in e]
        answer = got["response"]
        require(uid==context["request"]==receipt["request"] and sent["call"]==got["call"]
                and encode(packet(sent["request"],limits))==encode(reply["body"])
                and answer["usage"]==reply["usage"] and answer["http-status"]==200
                and answer["finish-reason"]==reply["finish"] and reply["finish"] in ("stop","length")
                and bool(answer["truncated?"])==(reply["finish"]=="length")
                and answer["text"]==receipt["text"]==reply["text"] and not reply["tool"],
                "Client and gateway disagree")
        p = shown["packet"]
        require(all(p[k]==projection[k] for k in ("limit","reserve","tokens","available","path","status"))
                and p["status"]=="ready" and p["tokens"]==reply["usage"]["prompt_tokens"]
                and p["tokens"]+p["reserve"]<=p["limit"]==13888 and p["reserve"]==limits.output
                and receipt["author"]==projection["author"]==shown["author"]==(projection["review"]=="revise")
                and shown.get("rescue")==projection.get("rescue")
                and projection["version"]==shown["version"] and projection["review"]==shown["review"]
                and projection["observed"]==[observed[i]] and shown["observed"]==[labels[observed[i]]]
                and p["ids"]==[labels[x] for x in projection["ids"]], "Selection drift")
        ms = reply["body"]["messages"]
        ref, = projection["ids"]
        source, = [r for r in obs if r["ref"]==ref and r["seconds"]<request["seconds"]]
        left = limits.calls-i-1
        require(ms[3]["content"]==source["text"]+" x"*950 and ms[2]["content"]==f"Turns left {left}"
                and not any(re.search(r"\b"+re.escape(marker)+r"\b",str(ms[:3])) for marker in markers)
                and all(m["role"]=="user" for m in ms[1:]),
                "Wrong evidence or budget")
        if projection["author"]:
            brief = json.loads(ms[-1]["content"])
            target, = [e for e in obs if e["ref"]==observed[i]]
            missing, = [e["receipt"] for e in get("archive") if e["receipt"]["id"]==observed[i]]
            require(ref!=observed[i] and len(ms)==5
                    and "Revise your evidence ranking" in ms[0]["content"] and brief["remaining"]==left
                    and brief["missed"]==[dict(kind="shell",tokens=missing["tokens"],exit=target["exit"])]
                    and brief["version"]==0 and "prioritize" in brief["active"], "Missing challenge")
            mixed |= ms[1]["content"]==TASK
            require(ms[1]["content"]==TASK or (TASK not in str(ms) and "(define prioritize ...)" in ms[0]["content"]
                    and ms[1]["content"]=="Write the Lain ranking rule for the missed evidence in the final record."),
                    "Unrecognized author assignment")
        else:
            require(ms[1]["content"]==TASK and len(ms)==4 and ms[0]["content"]=="Return only the code word.",
                    "Lost solver task")
    return get,public,labels,mixed


def ranking(path, messages, result):
    get,public,labels,mixed = ranking_trace(path,messages,LIMITS,observed=["first","second"],
        exits=[("first",7),("noise",0),("second",9),("later",0)])
    require(all(r["finish"]=="stop" for r in messages) and get("archive")[0]["receipt"]["tokens"]==1004
            and [r["author"] for r in get("receipt")]==[True,False],
            "Unexpected original prompt or stop")
    marker = get("observation")[2]["text"].split()[1]
    reply = messages[-1]
    projection = get("context")[-1]["projection"]
    ref, = projection["ids"]
    p = next(e["packet"] for e in reversed(public) if e["action"]=="compose")
    trials = projection["trials"]
    require(not get("context")[0]["projection"]["trials"] and
            [e["status"] for e in public if e["action"]=="offer"]==["proposed"], "Missing offer")
    for test,event in zip(trials,[e for e in public if e["action"]=="trial"],strict=True):
        require(all(test.get(k)==event.get(k) for k in ("phase","cursor","status","version","error","elapsed-ns")),
                "Contradictory trial")
    retained = projection["review"]=="retain"
    if retained:
        require([t["status"] for t in trials]==["validate","retain"] and
                projection["version"]==1 and ref=="second", "Unproven retention")
    else:
        require(projection["version"]==0 and ref=="later", "Unexpected fallback")
    correct = reply["text"].strip()==marker
    require(result==dict(correct=correct,retained=retained,verified=correct)
            and sum(e["action"]=="verified" for e in public)==int(correct)
            and public[-1]["action"]==("verified" if correct else "closed"), "Wrong verdict")
    return dict(result,taskInAuthor=mixed,authorAnsweredUnknown=messages[0]["text"].strip()=="unknown",
                trial=[t.get("error",t["status"]) for t in trials],solverEvidence=p["ids"],
                coldRuntime=get("runtime")[0]["elapsed"],contextSeconds=sum(c["elapsed"] for c in get("context")),
                allocationSeconds=sum(e["elapsed"] for e in get("order")))


def native(path, messages, result):
    work = load(path/"workspace.json")
    marker = work["marker"]
    require(load(path/"removed.json")==dict(id=work["id"]), "Missing container retirement")
    first,last = messages
    command = first["tool"]
    body = last["body"]
    require(first["finish"]=="tool_calls" and command["function"]["name"].endswith("shell__run")
            and json.loads(command["function"]["arguments"])["command"]=="cat /app/marker"
            and body["tools"]==first["body"]["tools"] and not last["tool"], "Wrong tool")
    ms = body["messages"]
    require(first["body"]["messages"][:2]==ms[:2] and ms[1]["content"][0]["text"]==NATIVE
            and ms[2]["tool_calls"]==[command] and ms[3]["tool_call_id"]==command["id"]
            and ms[3]["role"]=="tool" and ms[3]["content"].splitlines()[0]==marker
            and ":EXIT-CODE 0 " in ms[3]["content"], "Broken tool exchange")
    log = rows(path,"events.jsonl")
    tool = [e["fields"] for e in log if e["kind"]=="acp-tool"]
    require([e["status"] for e in tool]==["in_progress","completed"]
            and all(command["id"] in e["id"] for e in tool)
            and log[-1]["fields"]["method"]=="session/close" and log[-1]["kind"]=="acp-end"
            and last["finish"]=="stop" and load(path/"answer.json")==dict(stop="end_turn",text=last["text"].strip())
            and result==dict(correct=last["text"].strip()==marker,stop="end_turn"), "Native receipt drift")
    return result


def check_supply(root, charges, *, owners, limits, accounts=None):
    paying={c[0] for c in charges.values()}
    # A matched control can own an account without ever reserving inference.
    expected=paying if accounts is None else set(accounts)
    with closing(sqlite3.connect((root/"supply/supply.db").resolve().as_uri()+"?mode=ro",uri=True)) as db:
        require(list(db.execute("select slots from provider"))==[(limits.slots,)]
                and set(db.execute("select id, detached from owners"))=={(owner,1) for owner in expected}
                and paying<=expected and len(expected)==owners and
                set(db.execute("select id,owner,prompt,cap,completion,finish from calls"))
                =={(uid,*c) for uid,c in charges.items()}, "Supply mismatch")
    before, after = load(root/"before.json"),load(root/"after.json")
    require(before==dict(model=MODEL,context=limits.context,busy=0,finished=before["finished"])
            and after==dict(before,finished=before["finished"]+len(charges)), "Other provider activity")


def audit(root, recount=False):
    charges = {}
    report = {name:leg(root,name,charges,recount) for name in ("cancel","ddb","acp")}
    check_supply(root,charges,owners=3,limits=LIMITS)
    outcomes = {name:load(root/name/"result.json") for name in report}
    report["total"] = dict(passed=passed(outcomes),calls=len(charges),tokens=sum(l["tokens"] for l in report.values()),
                           wall=sum(l["wall"] for l in report.values()))
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--recount",action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.directory,args.recount),indent=2))
