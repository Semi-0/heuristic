"""Check the frozen prefix, grants, final-hop packets and outcomes without inference."""
import argparse
import json
from pathlib import Path
from statistics import mean, median

from audit_citations import streams
from audit_meter import packet, read, rows
from audit_provider import check_supply, load, require
from dialogue import parse
from journal_tree import History
from partial_control import BUDGET, CASES, DELAY, NAMES, READERS, check_cases, program, report, task


def review(path, i, charges):
    case = CASES[i]
    early,late = READERS[i%2],READERS[1-i%2]
    h = History(path)
    wires,wall,usage = streams(path,charges,BUDGET)
    def events(kind):
        return [r for r in h.events.values() if r["kind"]==kind]
    def by_role(kind):
        group = events(kind)
        result = {r["role"]:r for r in group}
        require(len(group)==len(result)==2 and set(result)==set(READERS),"Missing reviewer")
        return result
    begin, = events("launched")
    end, = events("arrived")
    available = end["available"]
    require(begin["role"]==end["role"]=="left" and begin["interval"]==DELAY and
            begin["seconds"]+DELAY<=available<=end["seconds"] and end["exit"]==1,
            "Inconsistent fixture clock")
    require(len(h.nodes)==3 and list(h.memory.entries)==["turn-1","turn-2"] and
            h.memory.entries["turn-2"]["needs"]==["turn-1"] and not h.memory.withdrawn,
            "Missing progress history")
    first,second = events("order")
    require(first["source"]==program(i) and second["source"] is None and
            first["seconds"]<available<=second["seconds"],"Unexpected plan or order time")
    ledger = rows(path,"leases.jsonl")
    issued = [k for e in ledger for k in e["issued"]]
    accepted = [e["receipt"] for e in ledger if e["action"]=="accepted"]
    require([e["seq"] for e in ledger]==list(range(7)) and
            sorted(e["action"] for e in ledger)==sorted(["open"]+["observed","scheduled","accepted"]*2)
            and sorted(issued)==sorted(accepted) and not ledger[-1]["busy"] and
            ledger[-1]["idle"]==4 and not ledger[-1]["remaining"] and not ledger[-1]["draining"],
            "Unsettled grants")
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
    require(contexts[early]["seconds"]<available<=asks[late]["seconds"],"Missing early dispatch")
    expected = [dict(worker="left",ref="turn-1",state="running",examples=report(case[1][:1])),
                dict(worker="left",ref="turn-2",state="complete",examples=report(case[1][1:]))]
    names = [name for name,(_,fn) in zip(NAMES,case[2],strict=True) if all(fn(x)==y for x,y in case[1])]
    solution, = names
    options = [name for name,(_,fn) in zip(NAMES,case[2],strict=True) if fn(case[1][0][0])==case[1][0][1]]
    summary,results = {},{}
    for n,(role,order) in enumerate([(early,first),(late,second)]):
        request,ctx,reply,done = asks[role],contexts[role],replies[role],verdicts[role]
        key = request["id"]
        decision = order["decision"]
        require(decision["alarm"] and 0<decision["wake-ms"]<=300000 and not decision["cancel"] and
                decision["issued"]==[dict(role=role,request=request["lease"])] and
                request["lease"]==ctx["lease"]==[issued[n][0],role] and
                key==ctx["request"]==reply["request"] and h.owners[key]==h.current[role] and
                order["seconds"]<=request["seconds"]<=ctx["seconds"]<=reply["seconds"]<=done["seconds"]<=wall,
                "Invalid dispatch")
        raw,answer = records[key]
        call = wires[role]
        wire = call.pop("stream")
        require(packet(raw,BUDGET)==wire["body"] and answer["http-status"]==200 and
                answer["usage"]==reply["usage"]==wire["usage"] and
                answer["text"]==reply["text"]==wire["text"] and
                answer["finish-reason"]==reply["finish"]==wire["finish"] and
                answer["truncated?"]==reply["truncated"],"Trace mismatch")
        _,problem,update,*seen = raw["messages"]
        header = json.loads(update["content"])
        p = ctx["projection"]
        ids = ["turn-1","turn-2"][:n+1]
        timeline = order["observations"]["timeline"]
        require(p["ids"]==ids and p["status"]=="ready" and p["reserve"]==BUDGET.output and
                p["tokens"]==call["prompt"]<=12000 and p["limit"]==12000+BUDGET.output and
                [m["content"] for m in seen]==[h.memory.recall(role,k) for k in ids] and
                [json.loads(m["content"]) for m in seen]==expected[:n+1] and
                problem["content"]==task(case) and header["worker"]==role and header["policy"]==program(i) and
                header["history"]["recent"]==h.memory.refs(role)[:n+1] and
                header["experiment"]["events"]==timeline==decision["observations"]["timeline"] and
                [r["kind"] for r in timeline]==["open","signal-progress","trial"][:n+2] and
                header["clock"]==order["observations"]["clock"] and
                ("last-tool-ms" if n else "tool-ms") in header["clock"]["workers"]["left"],
                "Unexpected input or future information")
        action = parse({"text":reply["text"],"truncated?":reply["truncated"]},["signal"])
        choice = action.get("name")
        if choice not in [*NAMES,"wait"] or action!=dict(action="signal",name=choice):
            choice = "invalid"
        ok = choice==solution
        require(choice==done["choice"] and ok==done["verified"],"Changed result")
        results[role] = dict(choice=choice,verified=ok)
        summary["full" if n else "early"] = dict(role=role,**results[role],seconds=done["seconds"],
            result="verified" if ok else choice if choice in ("wait","invalid") else "wrong",
            reservation=call["end"]-call["start"],prompt=call["prompt"],completion=call["completion"])
    result = dict(case=i+1,early=early,results=results)
    require(result==load(path/"result.json"),"Receipt disagreement")
    overlap = max(0,min(w["end"] for w in wires.values())-max(w["start"] for w in wires.values()))
    outside = wall+overlap-sum(w["end"]-w["start"] for w in wires.values())
    require(outside>=0,"Reservation exceeds session")
    return result,dict(case=i+1,title=case[0],options=options,solution=solution,**summary,
        launched=begin["seconds"],available=available,overlap=overlap,outside=outside,
        before=summary["early"]["seconds"]<available,wall=wall,tokens=usage,
        allocation=sum(e["elapsed"] for e in events("order")),context=sum(e["elapsed"] for e in events("context")))


def describe(items):
    return dict(mean=mean(items),median=median(items),low=min(items),high=max(items)) if items else None


def audit(root):
    check_cases()
    charges,terminal,records = {},[],[]
    for i in range(len(CASES)):
        result,details = review(root/str(i+1)/"ddb",i,charges)
        terminal.append(result)
        records.append(details)
    check_supply(root,charges,owners=5,limits=BUDGET)
    require(terminal==load(root/"terminal.json"),"Terminal differs")
    matched = [r for r in records if r["early"]["verified"] and r["full"]["verified"]]
    arms = {}
    for name in ("early","full"):
        group = [r[name] for r in records]
        arms[name] = dict(outcomes={k:sum(r["result"]==k for r in group)
            for k in ("verified","wait","wrong","invalid")},all=describe([r["seconds"] for r in group]),
            matched=describe([r[name]["seconds"] for r in matched]),
            meanHeld=mean(r["reservation"] for r in group))
    return dict(arms=arms,matched=len(matched),calls=len(charges),wall=sum(r["wall"] for r in records),
                ahead=sum(r["before"] and r["early"]["verified"] for r in records),
                timings={key:describe([r[key] for r in records]) for key in
                         ["launched","overlap","outside","wall","allocation","context"]},
                differences=describe([r["full"]["seconds"]-r["early"]["seconds"] for r in matched]),
                records=records)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder.resolve()),indent=2))
