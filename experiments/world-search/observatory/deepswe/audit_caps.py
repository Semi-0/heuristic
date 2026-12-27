"""Reconcile per-grant Lain allowances, raw Flash calls and observed policy results."""
import argparse
import json
from pathlib import Path
from statistics import mean

from audit_citations import streams
from audit_meter import packet, read, rows
from audit_provider import check_supply, load, require
from journal_tree import History
from pilot_metrics import reservations
from turn_caps import AUTHORS, BUDGET, CASES, PROTOCOL, TASK, experiment, program


def check_result(i, reply, proposals):
    if reply["truncated"] or reply["finish"]=="length":
        return "truncated",0
    source = reply["text"]
    if reply["finish"]!="stop" or not source.strip() or len(source.encode("utf-16-le"))>65534:
        return "invalid",0
    trial = proposals.pop(0)
    require(not trial["observations"] and trial["source"]==experiment(i,source),
            "Proposal differs from the returned source")
    observed = trial["decision"].get("plan")
    vector = observed.get("limits") if isinstance(observed,dict) else None
    small,large = CASES[i]
    reference = [0,small,small,large,large,0,small,0,large]
    if not (isinstance(vector,list) and len(vector)==9 and all(type(n) is int for n in vector)):
        return "invalid",0
    return ("verified" if vector==reference else "wrong"),sum(a==b for a,b in zip(vector,reference))


def review(path, i, charges):
    h = History(path)
    wires,wall,used = streams(path,charges,BUDGET)
    meter = rows(path,"meter.jsonl")
    require(all("cap" in e for e in meter if e["event"]=="reserve"),"Missing per-call limit")
    usage,_ = reservations(meter,BUDGET,load(path/"balance.json")["balance"])
    require(usage["peak"]==2 and usage["tokens"]==used and not usage["cancelled"]
            and not usage["refused"],"Reservation disagreement")
    def events(kind):
        return [r for r in h.events.values() if r["kind"]==kind]
    def by_role(kind):
        batch = events(kind)
        result = {e["role"]:e for e in batch}
        require(len(batch)==2 and set(result)==set(AUTHORS),"Missing author record")
        return result
    order, = events("order")
    decision = order["decision"]
    grants = {AUTHORS[i%2]:BUDGET.minimum_output,AUTHORS[1-i%2]:BUDGET.output}
    require(order["source"]==program(i) and order["ready"]==AUTHORS and not decision["cancel"]
            and decision["outputs"]==[dict(role=k,tokens=v) for k,v in grants.items()]
            and decision["issued"]==[dict(role=k,request=[2,k]) for k in AUTHORS],"Changed allocation")
    for board in (order["observations"],decision["observations"]):
        require(board["output-min"]==BUDGET.minimum_output and board["output-max"]==BUDGET.output
                and board["tokens-free"]==BUDGET.tokens and board["calls-free"]==2,"Changed board")
    ledger = rows(path,"leases.jsonl")
    issued = [[2,"W1"],[2,"W2"]]
    require([e["seq"] for e in ledger]==list(range(5)) and
            [e["action"] for e in ledger]==["open","observed","scheduled","accepted","accepted"]
            and ledger[2]["issued"]==ledger[2]["busy"]==issued and ledger[2]["idle"]==2
            and sorted(e["receipt"] for e in ledger[3:])==issued and ledger[-1]["idle"]==4
            and not any(ledger[-1][k] for k in ["busy","remaining","draining"]),"Unsettled grants")
    records = {}
    for file in (path/"model-traces").glob("*/*.request.json.gz"):
        sent = read(file)
        got = read(file.with_name(file.name.replace(".request.",".response.")))
        key = sent["requestId"]
        require(key==got["requestId"] and key not in records and sent["call"]==got["call"],"Trace drift")
        records[key] = (sent["request"],got["response"])
    require(len(records)==len(list((path/"model-traces").glob("*/*.response.json.gz")))==2,
            "Unexpected model traces")
    asks,contexts,replies,verdicts = map(by_role,["model_request","context","model_reply","verdict"])
    proposals = events("proposal")
    goal = TASK.format(low=CASES[i][0],high=CASES[i][1])
    summary,results = {},{}
    for role,reply in replies.items():
        limit = grants[role]
        ask,ctx,done = asks[role],contexts[role],verdicts[role]
        key = ask["id"]
        require(ask["lease"]==ctx["lease"]==[2,role] and ask["purpose"]=="policy" and
                key==ctx["request"]==reply["request"] and h.owners[key]==h.current[role] and
                order["seconds"]<=ask["seconds"]<=ctx["seconds"]<=reply["seconds"]<=done["seconds"]<=wall,
                "Invalid dispatch")
        raw,answer = records[key]
        call = wires[role]
        wire = call["stream"]
        require(packet(raw,BUDGET)==wire["body"] and wire["body"]["max_tokens"]==limit and
                answer["http-status"]==200 and answer["usage"]==reply["usage"]==wire["usage"] and
                answer["text"]==reply["text"]==wire["text"] and
                answer["finish-reason"]==reply["finish"]==wire["finish"] and
                answer["truncated?"]==reply["truncated"]==(wire["finish"]=="length"),"Trace mismatch")
        header = dict(worker=role,output_tokens=limit,includes_reasoning=True)
        p = ctx["projection"]
        require(p["ids"]==[] and p["status"]=="ready" and p["reserve"]==limit and
                p["tokens"]==call["prompt"] and p["limit"]==BUDGET.context and
                raw["messages"]==[dict(role="system",content=PROTOCOL),dict(role="user",content=goal),
                                  dict(role="user",content=json.dumps(header))],"Unexpected author input")
        status,passed = check_result(i,reply,proposals)
        result = dict(status=status,passed=passed,limit=limit)
        require(all(done[k]==v for k,v in result.items()),"Changed verdict")
        results[role] = result
        reasoning = reply["usage"]["completion_tokens_details"]["reasoning_tokens"]
        require(0<=reasoning<=call["completion"]<=limit,"Changed reasoning count")
        summary[role] = dict(result,seconds=done["seconds"],held=call["end"]-call["start"],
                             prompt=call["prompt"],completion=call["completion"],reasoning=reasoning,
                             characters=len(reply["text"]))
    result = dict(case=i+1,results=results)
    require(not proposals and result==load(path/"result.json"),"Extra trial or changed result")
    start = min(w["start"] for w in wires.values())
    end = max(w["end"] for w in wires.values())
    overlap = min(w["end"] for w in wires.values())-max(w["start"] for w in wires.values())
    require(overlap==usage["overlap"]>0 and start>=0 and end<=wall,"Unexpected reservation timing")
    return result,dict(case=i+1,authors=summary,wall=wall,tokens=used,overlap=overlap,
                       setup=start,cleanup=wall-end,outside=wall-(end-start),allocation=order["elapsed"],
                       context=sum(r["elapsed"] for r in contexts.values()))


def audit(root):
    charges,terminal,pairs = {},[],[]
    for i in range(len(CASES)):
        result,details = review(root/str(i+1)/"ddb",i,charges)
        terminal.append(result)
        pairs.append(details)
    check_supply(root,charges,owners=len(CASES),limits=BUDGET)
    require(terminal==load(root/"terminal.json"),"Terminal differs")
    groups = {}
    for cap in (BUDGET.minimum_output,BUDGET.output):
        arms = [r for p in pairs for r in p["authors"].values() if r["limit"]==cap]
        groups[cap] = dict(verified=sum(r["status"]=="verified" for r in arms),
                           truncated=sum(r["status"]=="truncated" for r in arms),
                           meanHeld=mean(r["held"] for r in arms),meanTime=mean(r["seconds"] for r in arms),
                           **{k:sum(r[k] for r in arms) for k in ("reasoning","characters","prompt","completion")})
    matched = [p for p in pairs if all(r["status"]=="verified" for r in p["authors"].values())]
    return dict(calls=len(charges),matched=len(matched),groups=groups,
                totals={k:sum(p[k] for p in pairs) for k in
                        ("wall","tokens","overlap","setup","cleanup","outside","allocation","context")},
                pairs=pairs)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder.resolve()),indent=2))
