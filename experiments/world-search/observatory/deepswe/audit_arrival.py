"""Audit stored Flash competition traces without an endpoint or a new solve."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

from arrival_control import q, ARMS, LIMIT, goal, program, responses, worker
from audit_worker import (History, check_supply, ledger, load, read, reconcile, regression_notice,
                          rows, packet, patch_bytes, require, transcript)
from journal_replay import trace


def interval_time(intervals):
    end = total = 0
    for start, finish in sorted(intervals):
        require(0<=start<=finish, "Clock went backwards")
        total += max(0,finish-max(start,end))
        end = max(end,finish)
    return total


def account(path,h,get,i,arm,charges):
    owner = load(path/"owner.json")
    balance = load(path/"balance.json")
    reconcile(balance["balance"],balance["charges"],path/"meter.jsonl")
    meter = rows(path,"meter.jsonl")
    require(owner["route"]=="http" and meter[0]["event"]=="open"
            and meter[0]["limits"]==asdict(LIMIT)
            and sum(m["event"]=="close" for m in meter)==1
            and [m["seq"] for m in meter]==list(range(len(meter)))
            and all(a["seconds"]<=b["seconds"] for a,b in zip(meter,meter[1:]))
            and meter[-1]["seconds"]<=balance["elapsed"]
            and all(m["used"]+m["held"]+m["free"]==LIMIT.tokens for m in meter),
            "Owner, budget or clock mismatch")
    archive = path/"meter.streams"
    ids = [m["id"] for m in meter if m["event"]=="request"]
    require(len(ids)==len(set(ids))==balance["charges"]["calls"] and
            {m["id"] for m in meter if m["id"]}==set(ids) and
            archive.stat().st_mode & 0o077==0 and
            {f.name for f in archive.iterdir()}=={k+".stream.gz" for k in ids},"Incomplete archive")
    payloads=[]
    for uid in ids:
        records = [m for m in meter if m["id"]==uid]
        require([m["event"] for m in records]==["request","count","reserve","settle","trace"],
                "Unexpected provider receipt")
        req,count,res,paid,done = records
        wire = transcript(archive,uid,count,res,paid,done,False,limits=LIMIT)
        cap=res.get("cap",LIMIT.output)
        require(uid not in charges and LIMIT.permits(cap) and not wire["tool"],"Invalid charge")
        charges[uid]=(owner["owner"],res["prompt"],cap,paid["completion"],paid["finish"])
        payloads.append((wire,req,res,paid))
    def collect(suffix):
        items = [read(f) for f in (path/"traces").glob("*/*."+suffix+".json.gz")]
        unique={r["requestId"]:r for r in items}
        require(len(unique)==len(items),"Duplicate trace")
        return unique
    requests=[r for r in get("model_request") if r["role"] in ("tool","late")]
    clients,servers=collect("request"),collect("response")
    require(set(clients)==set(servers)=={r["id"] for r in requests} and len(requests)==len(ids),
            "Unexpected or missing trace")
    turns=[]
    for r in requests:
        key,role=r["id"],r["role"]
        sent,received=clients[key],servers[key]
        body=packet(sent["request"],LIMIT)
        # Match complete packets across both concurrent streams, regardless of arrival order.
        index,=[j for j,(wire,_,_,_) in enumerate(payloads) if wire["body"]==body]
        wire,req,res,paid=payloads.pop(index)
        ans=received["response"]
        msg=body["messages"]
        header=json.loads(msg[2]["content"])
        ctx,=[e for e in get("context",role) if e["request"]==key]
        view=ctx["projection"]
        require(sent["call"]==received["call"] and msg==load(path/(key+".json"))
                and msg[1]["content"]==goal(i) and header["worker"]==role
                and header["purpose"]==r["purpose"] and header["policy"]==program(arm)
                and view["reserve"]==LIMIT.output and view["tokens"]==res["prompt"]
                and view["status"]=="ready" and view["tokens"]+view["reserve"]<=view["limit"]
                and ctx["lease"]==r["lease"] and ctx["seconds"]>=r["seconds"],"Input mismatch")
        terminal,=[e for kind in ("retired","ignored","model_reply") for e in get(kind,role)
                   if e["request"]==key]
        accepted=terminal["kind"]=="model_reply"
        require(terminal["lease"]==r["lease"] and ctx["seconds"]<=terminal["seconds"],"Wrong lease")
        if accepted:
            require(terminal["status"]=="accepted" and terminal["usage"]==wire["usage"],
                    "Accepted response mismatch")
        require(ans["http-status"]==200 and ans["text"]==wire["text"] and
                ans["usage"]==wire["usage"] and ans["finish-reason"]==wire["finish"] and
                ans["truncated?"]==(wire["finish"]=="length"),"Provider reply mismatch")
        evidence=[]
        for ref,line in zip(view["ids"],msg[3:],strict=True):
            raw=h.memory.recall(role,ref)
            entry=h.memory.entries[ref]
            if entry["kind"]=="refutation":
                jump,=[j for j in get("backjump") if j["digest"]==ref and j["seconds"]<=r["seconds"]]
                require(raw==line["content"] and entry["worker"]==jump["role"] and
                        json.loads(raw)==regression_notice(ref,jump["role"]),"Altered rejection")
                evidence.append(jump["role"])
            else:
                require(raw==line["content"] or dict(json.loads(raw),ref=ref)==json.loads(line["content"]),
                        "Altered observation")
        try:
            choice=json.loads(wire["text"])
            choice=choice if isinstance(choice,dict) else {}
        except json.JSONDecodeError:
            choice={}
        command=choice.get("command")
        turns.append(dict(role=role,dispatch=r["seconds"],prepared=ctx["seconds"],
                          request=req["seconds"],reserve=res["seconds"],settle=paid["seconds"],
                          duration=paid["seconds"]-res["seconds"],delivered=terminal["seconds"],
                          status=terminal["kind"],cancelled=paid["cancelled"],finish=wire["finish"],
                          prompt=paid["prompt"],completion=paid["completion"],
                          reasoning=wire["usage"]["completion_tokens_details"]["reasoning_tokens"],
                          feedback=evidence,refs=len(view["ids"]),
                          proposed=command if command in q.NAMES else None))
    require(sum(t["prompt"]+t["completion"] for t in turns)==balance["charges"]["used"],
            "Charges do not match token use")
    return turns,balance


def verify_repair(path,i,get,result,*,fixed_first=True):
    """Reconcile known expressions, scoped failures and an independent clean patch."""
    patches={n:patch_bytes(expr) for n,(expr,_) in zip(q.NAMES,q.CASES[i][2],strict=True)}
    correct,=[name for name,(expr,_) in zip(q.NAMES,q.CASES[i][2],strict=True)
              if q.valid(i,q.body(expr))]
    checks,jumps=get("checked"),get("backjump")
    if fixed_first:
        require(checks and not checks[0]["passed"] and checks[0]["role"]=="right" and
                checks[0]["digest"]==sha256(patches[worker.SIBLING[i]]).hexdigest(),
                "Unexpected first check")
    require([e["digest"] for e in checks if not e["passed"]]==[j["digest"] for j in jumps] and
            len(set(e["digest"] for e in checks))==len(checks)
            and all(j["supports"]==1 for j in jumps),"Unexpected candidate or backjump")
    for e in checks:
        role=e["role"]
        edits=[m for m in get("launched",role) if m["seconds"]<e["seconds"] and m["operation"] in patches]
        selected=edits[-1]["operation"]
        require(sha256(patches[selected]).hexdigest()==e["digest"] and
                e["passed"]==(selected==correct) and
                any(s["head"]==e["head"] and s["digest"]==e["digest"] and
                    edits[-1]["seconds"]<=s["seconds"]<=e["seconds"] for s in get("snapshot",role)),
                "Patch bytes or result differ")
    winner=proof=None
    if result["verified"]:
        ok,=get("verified")
        saved,=get("promoted")
        proof=ok["seconds"]
        winner=saved["role"]
        require(winner in ("tool","late") and [e["role"] for e in checks if e["passed"]]==[winner]
                and saved["digest"]==result["patch"]==sha256(patches[correct]).hexdigest()
                and (path/"model.patch").read_bytes()==patches[correct]
                and ok["proof"]["status"]=="verified" and ok["proof"]["premise-count"]==3
                and saved["seconds"]<=proof and {e["role"] for e in get("released")}==
                {"left","right","late","tool"}, "Incomplete proof")
    else:
        require(get("unverified") and not get("verified") and not get("promoted")
                and not (path/"model.patch").exists(),"Unverified run has proof")
    return checks,jumps,winner,proof


def trial(path,i,arm,charges):
    history=History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    result=load(path/"result.json")
    require(result["arm"]==arm and result["case"]==i+1 and result["delay"]==0 and
            load(path/"replies.json")==responses(i,arm,None) and not list(path.glob("*.gate.json")),
            "Different fixture")
    ledger(path,history,get,result,LIMIT,program(arm),["right","tool"])
    orders=get("order")
    first=orders[1]["decision"]
    origin=first["observations"]["clock"]["elapsed-ms"]
    deadline=(origin+20000)/1000
    require(first["brief"]["owners"]==["right","tool"] and first["brief"]["jobs"]==["test","independent"] and
            first["brief"]["due-ms"]==[origin+20000,origin+120000],"Wrong opening")
    for event in orders[1:]:
        d=event["decision"]
        if d["status"]=="consume":
            continue
        require(d["status"] in ("scheduled","exhausted"),"Invalid plan")
        if d["status"]=="exhausted":
            require(d=={"status":"exhausted","remaining":0},"Unexpected exhaustion")
        if not d.get("alarm"):
            continue
        brief=d["brief"]
        due=dict(zip(brief["jobs"],brief["due-ms"],strict=True))
        now=d["observations"]["clock"]["elapsed-ms"]
        require(("independent" in due or now>=origin+120000) and
                d["from-sample"] and d["wake-ms"]==min(due.values())-now and
                d.get("await-idle",False)==("test" in due) and
                ("independent" not in due or due["independent"]==origin+120000) and
                ("test" not in due or due["test"]==origin+20000),"Clock or pending worker changed")
        for entry in d["issued"]:
            m,=[e for e in get("model_request") if e["lease"]==entry["request"]]
            header=json.loads(load(path/(m["id"]+".json"))[2]["content"])
            require(header["experiment"]["brief"]==brief,"Wrong worker dispatch")
    turns,balance=account(path,history,get,i,arm,charges)
    wall=balance["elapsed"]
    require(result["wall"]<=wall,"Missing settlement")
    checks,jumps,winner,proof=verify_repair(path,i,get,result)
    first_jump=jumps[0]["seconds"]
    late=next((t for t in turns if t["role"]=="late"),None)
    if late:
        order,=[e["decision"] for e in orders if any(
                x["request"]==get("model_request","late")[0]["lease"] for x in e["decision"].get("issued",[]))]
        require("tool" in order["observations"]["roster"]["running"]
                and order["brief"]["owners"]==["tool","late"]
                and order["brief"]["due-ms"]==[origin+120000,order["observations"]["clock"]["elapsed-ms"]+60000]
                and "right" in late["feedback"] and turns[0]["role"]=="tool" and
                turns[0]["delivered"]>late["dispatch"], "Independent grant or rejection lost")
        require(late["dispatch"]>first_jump and
                (arm=="event" or late["dispatch"]>=deadline),"Wrong dispatch trigger")
    overlap=interval_time([(t["reserve"],t["settle"]) for t in turns])
    total=sum(t["duration"] for t in turns)
    trace(path,scripts=(program(arm),),scripted=True)
    return dict(case=i+1,arm=arm,verified=result["verified"],winner=winner,
                proof=proof,solver=result["wall"],wall=wall,patch=result.get("patch"),
                afterProof=wall-proof if proof else None,release=wall-result["wall"],
                grants=result["grants"],calls=len(turns),tokens=balance["charges"]["used"],
                reasoning=sum(t["reasoning"] for t in turns),
                firstCheck=checks[0]["seconds"],jump=first_jump,due=deadline,
                replacement=late and late["dispatch"],gap=late and late["dispatch"]-first_jump,
                early=bool(late and late["dispatch"]<deadline),timers=[e["seconds"] for e in get("timer")],
                deadlinePreserved=True,backjumps=len(jumps),
                orders=len(orders),policy=sum(e["elapsed"] for e in orders),
                slots=total,model=overlap,overlap=total-overlap,outsideReservations=wall-overlap,
                retired=sum(t["status"]!="model_reply" for t in turns),
                informed=sum("right" in t["feedback"] for t in turns),
                issued=[[e["role"],e["operation"]] for e in get("launched")],turns=turns)


def summarize(pairs):
    matched=[p for p in pairs if all(t["verified"] for t in p.values())]
    require(all(p["event"]["patch"]==p["deadline"]["patch"] for p in matched),"Different verified edits")
    totals={}
    for arm in ARMS:
        sessions=[p[arm] for p in pairs]
        sums={key:sum(t[key] for t in sessions) for key in
              ("verified","grants","calls","tokens","reasoning","backjumps","retired","informed","early")}
        totals[arm]=dict(sums,means={key:mean(t[key] for t in sessions) for key in
                       ("wall","model","overlap","policy","outsideReservations","release","slots")})
    def spread(vals):
        if not vals:
            return None
        return dict(values=vals,mean=mean(vals),median=median(vals),low=min(vals),high=max(vals))
    times={}
    for key in ("proof","wall"):
        vals={arm:[p[arm][key] for p in matched] for arm in ARMS}
        diffs=[a-b for a,b in zip(vals["deadline"],vals["event"],strict=True)]
        times[key]=dict({arm:spread(v) for arm,v in vals.items()},gain=spread(diffs),
                        earlyWins=sum(x>0 for x in diffs))
    return dict(pairs=pairs,totals=totals,matched=len(matched),times=times)


def audit(root):
    terminal=load(root/"terminal.json")
    require(len(terminal)==len(q.CASES)==5,"Missing trials")
    charges,pairs={},[]
    for i,rec in enumerate(terminal):
        require(tuple(rec)==(ARMS if i%2==0 else ARMS[::-1]),"Incorrect trial order")
        pair={}
        for arm in rec:
            path=root/str(i+1)/arm
            require(rec[arm]==load(path/"result.json"),"Terminal differs from session")
            pair[arm]=trial(path,i,arm,charges)
        pairs.append(pair)
    check_supply(root,charges,owners=2*len(pairs),limits=LIMIT)
    return summarize(pairs)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--case",type=int,choices=range(1,6))
    parser.add_argument("--arm",choices=ARMS)
    opts=parser.parse_args()
    require(bool(opts.arm)==bool(opts.case),"Specify both case and arm for a single session")
    root=opts.root.resolve()
    data=trial(root/str(opts.case)/opts.arm,opts.case-1,opts.arm,{}) if opts.case else audit(root)
    print(json.dumps(data,indent=2))
