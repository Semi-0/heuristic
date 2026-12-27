"""Audit an existing five-pair citation test without contacting the provider."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from statistics import mean, median

from audit_meter import packet, read, rows
from audit_provider import check_supply, load, require, transcript
from citation_control import COMPONENTS, LIMITS, READER, READERS, ROOM, WRITER, program
from dialogue import parse
from journal_tree import History
from task_owner import reconcile


def streams(folder, charges, limits=LIMITS):
    """Allow interleaved calls. Verify each balance and join on IDs, never arrival order."""
    owner = load(folder/"owner.json")
    balance = load(folder/"balance.json")
    path = folder/"meter.jsonl"
    reconcile(balance["balance"],balance["charges"],path)
    meter = rows(folder,path.name)
    require(owner["route"]=="http" and meter[0]["event"]=="open" and
            meter[0]["limits"]==asdict(limits) and meter[-1]["event"]=="close","Wrong budget")
    calls, held, preparing = {}, {}, set()
    prior = used = 0
    for i,e in enumerate(meter):
        uid, kind = e["id"],e["event"]
        require(e["seq"]==i and prior<=e["seconds"]<=balance["elapsed"],"Clock or sequence")
        prior = e["seconds"]
        if 0<i<len(meter)-1:
            call = calls.setdefault(uid,{})
            require(kind==["request","count","reserve","settle","trace"][len(call)],"Call state")
            call[kind] = e
            if kind=="request":
                preparing.add(uid)
            if kind=="reserve":
                preparing.remove(uid)
                cap = e.get("cap",limits.output)
                require(limits.permits(cap),"Unpermitted output allowance")
                held[uid] = e["prompt"]+cap
                require(held[uid]<=limits.context,"Oversize packet")
            if kind=="settle":
                require(not e["cancelled"] and held.pop(uid)==e["prompt"]+call["reserve"].get("cap",limits.output),
                        "Changed reservation")
                used += e["prompt"]+e["completion"]
        require(e["active"]==len(held)<=limits.slots and e["held"]==sum(held.values()) and
                e["preparing"]==len(preparing) and e["calls"]==len(calls)<=limits.calls and
                e["used"]==used and e["free"]==limits.tokens-used-e["held"]>=0 and
                not e["unresolved"] and e["closed"]==(i==len(meter)-1),"Meter drift")
    require(len(calls)==limits.calls and all(meter[-1][k]==v for k,v in balance["balance"].items()),
            "Balance disagreement")
    archive = folder/"meter.streams"
    require(archive.stat().st_mode & 0o077==0 and
            {f.name for f in archive.iterdir()}=={k+".stream.gz" for k in calls},"Changed archive")
    result = {}
    for uid,call in calls.items():
        reserved, paid = call["reserve"],call["settle"]
        stream = transcript(archive,uid,call["count"],reserved,paid,call["trace"],False,limits=limits)
        role = json.loads(stream["body"]["messages"][2]["content"])["worker"]
        require(role not in result and uid not in charges and not stream["tool"] and
                not stream["body"].get("tools"),"Unexpected provider action")
        charges[uid] = (owner["owner"],reserved["prompt"],reserved.get("cap",limits.output),
                        paid["completion"],paid["finish"])
        result[role] = dict(stream=stream,start=reserved["seconds"],end=paid["seconds"],
                            prompt=reserved["prompt"],completion=paid["completion"])
    return result,balance["elapsed"],used


def review(folder, case, preferred, charges):
    wires,wall,used = streams(folder,charges)
    h = History(folder)
    def events(kind):
        return [r for r in h.events.values() if r["kind"]==kind]
    def by_role(kind):
        seq = events(kind)
        group = {e["role"]:e for e in seq}
        require(len(group)==len(seq),"Duplicate role")
        return group
    require(len(h.nodes)==4 and not events("launched") and not events("page"),"Unexpected action")
    orders = events("order")
    first,second = orders
    require(first["source"]==program(preferred) and second["source"] is None,"Policy changed")
    for e,n,names in [(first,2,["left"]),(second,5,READERS)]:
        d = e["decision"]
        b = d["brief"]
        require(d["issued"]==[dict(role=r,request=[n,r]) for r in names] and
                b["jobs"]==b["owners"]==names and b["estimates-ms"]==[300000]*len(names)
                and d["alarm"] and 0<d["wake-ms"]<=300000 and "recall" not in b and
                "catalog" not in b and "prefer-labels" not in b,"Unexpected dispatch")
    brief = second["decision"]["brief"]
    require(brief["kinds-for"]==[preferred] and brief["prefer-kinds"]==["citation"],
            "Preference drift")
    leases = rows(folder,"leases.jsonl")
    require([e["action"] for e in leases]==["open"]+["observed","scheduled","accepted"]*2+["accepted"]
            and leases[2]["issued"]==[leases[3]["receipt"]]
            and sorted(leases[5]["issued"])==sorted(e["receipt"] for e in leases[6:])
            and leases[-1]["idle"]==4 and not leases[-1]["draining"] and not leases[-1]["busy"]
            and leases[-1]["remaining"]==0,"Missing or unsettled lease")
    mem = h.memory
    position = case["order"].index(case["component"])
    target,answer = "turn-"+str(position+1),case["codes"][position]
    original = ["turn-"+str(i) for i in range(1,6)]
    for i,key in enumerate(original):
        item = mem.entries[key]
        body = json.loads(item["text"])
        require(body["worker"]==item["worker"]=="left" and body["ref"]==key and
                "unverified_label" not in item and item["exit"]==body["exit"]==1 and
                body["command"]=="check "+case["order"][i] and
                'File "'+case["order"][i]+'.py"' in body["stderr"] and
                body["stderr"].rstrip().endswith("ModuleNotFoundError: No module named '"+case["codes"][i]+"'"),
                "Unexpected diagnostic")
    require(all(json.loads(e["text"])["stdout"].startswith("inventory complete")
                for e in list(mem.entries.values())[-2:]),"Missing context pressure")
    requests,contexts,replies = map(by_role,["model_request","context","model_reply"])
    roles = {"left",*READERS}
    require(set(requests)==set(contexts)==set(replies)==set(wires)==roles,"Wrong workers")
    traces = {}
    for file in (folder/"model-traces").glob("*/*.request.json.gz"):
        sent = read(file)
        got = read(file.with_name(file.name.replace(".request.",".response.")))
        key = sent["requestId"]
        require(key==got["requestId"] and sent["call"]==got["call"] and key not in traces,"Trace mismatch")
        traces[key] = (sent["request"],got["response"])
    require(len(traces)==len(list((folder/"model-traces").glob("*/*.response.json.gz")))==3,
            "Missing provider trace")
    delivered,disclosed = {},{}
    for r in roles:
        writer = r=="left"
        req,ctx,reply = requests[r],contexts[r],replies[r]
        key = req["id"]
        raw,res = traces[key]
        wire = wires[r].pop("stream")
        require(ctx["request"]==reply["request"]==key and req["lease"]==ctx["lease"]==[2 if writer else 5,r]
                and h.owners[key]==h.current[r] and packet(raw,LIMITS)==wire["body"] and
                res["http-status"]==200 and res["text"]==reply["text"]==wire["text"] and
                res["usage"]==reply["usage"]==wire["usage"] and
                res["finish-reason"]==reply["finish"]==wire["finish"] and
                res["truncated?"]==reply["truncated"],"Worker and provider disagree")
        _,task,update,*seen = raw["messages"]
        p = ctx["projection"]
        room = 12000 if writer else ROOM
        header = json.loads(update["content"])
        require(task["content"]==(WRITER if writer else READER).format(**case)
                and header["worker"]==r and header["policy"]==program(preferred)
                and header["experiment"]["brief"]==(first if writer else second)["decision"]["brief"]
                and p["status"]=="ready" and p["reserve"]==LIMITS.output
                and p["limit"]==room+LIMITS.output and p["tokens"]==wires[r]["prompt"]<=room
                and [m["content"] for m in seen]==[mem.recall(r,k) for k in p["ids"]]
                and all(set(mem.entries[k]["needs"])<=set(p["ids"][:i]) for i,k in enumerate(p["ids"])),
                "Unsupported or changed context")
        refs = mem.refs(r)[:5] if writer else mem.refs(r)
        require(header["history"]["recent"]==refs[-8:] and header["history"]["count"]==len(refs),
                "Inconsistent history")
        delivered[r] = p["ids"]
        disclosed[r] = any(answer in m["content"] for m in raw["messages"] if not
                           (target in p["ids"] and m["content"]==mem.entries[target]["text"]))
    require(delivered["left"]==original,"Writer lacked source data")
    def parsed(r):
        return parse({"text":replies[r]["text"],"truncated?":replies[r]["truncated"]},
                     ["signal","yield"] if r=="left" else ["signal"],peers=READERS if r=="left" else ())
    note = parsed("left")
    cites = note.get("cite",[])
    accepted = note["action"]
    if cites and not set(cites)<=set(original):
        accepted = "invalid"
    handoff, = events("handoff")
    require(handoff["action"]==accepted,"Changed handoff")
    if accepted=="signal" and "message" in note:
        stored = mem.entries["turn-6"]
        body = json.loads(stored["text"])
        require(body["unverified_message"]==note["message"] and body["label"]==note["name"] and
                stored["readers"]==["left",*note["to"]] and stored["needs"]==body.get("cite",[])==cites
                and stored["kind"]==("citation" if cites else "peer"),"Note drift")
    else:
        require(not any(e["kind"] in ("citation","peer") for e in mem.entries.values()),"Spurious note")
    verdicts = by_role("verdict")
    results,summary = {},{}
    for r in READERS:
        report = parsed(r)
        ok = target in delivered[r] and report==dict(action="signal",name=answer)
        results[r] = dict(verified=ok,ids=delivered[r])
        require(ok==verdicts[r]["verified"] and replies[r]["seconds"]<=verdicts[r]["seconds"]<=wall,
                "Incorrect reader verdict")
        summary["preferred" if r==preferred else "recent"] = dict(
            role=r,verified=ok,ids=delivered[r],disclosed=disclosed[r],
            outcome=("correct" if ok else "unknown" if report.get("name")=="unknown" else
                     "invalid" if report["action"]=="invalid" else "unsupported-or-wrong"),
            verdict=verdicts[r]["seconds"],fromWriter=verdicts[r]["seconds"]-handoff["seconds"])
    result = dict(preferred=preferred,action=accepted,readers=results)
    require(load(folder/"result.json")==result,"Wrong local receipt")
    overlap = max(0,min(wires[r]["end"] for r in READERS)-max(wires[r]["start"] for r in READERS))
    require(wires["left"]["end"]<=min(wires[r]["start"] for r in READERS),"Reader preceded handoff")
    overhead = wall+overlap-sum(c["end"]-c["start"] for c in wires.values())
    require(0<=overhead<=wall and used==sum(c["prompt"]+c["completion"] for c in wires.values()),
            "Inconsistent cost")
    return result,dict(target=target,action=accepted,cites=cites if accepted=="signal" else [],
        cited=accepted=="signal" and target in cites,writer=handoff["seconds"],
        writerLeak=any(code in json.dumps(note) for code in case["codes"][:5]),
        allocation=sum(e["elapsed"] for e in orders),context=sum(e["elapsed"] for e in contexts.values()),
        calls=wires,overlap=overlap,wall=wall,outside=overhead,tokens=used,readers=summary)


def describe(items):
    return dict(mean=mean(items),median=median(items),low=min(items),high=max(items))


def audit(root):
    pairs = load(root/"pairs.json")
    require([c["component"] for c in pairs]==list(COMPONENTS)
            and all(sorted(c["order"])==sorted(COMPONENTS) and len(set(c["codes"]))==7 for c in pairs)
            and sorted(c["order"].index(c["component"]) for c in pairs)==list(range(5)),
            "Unbalanced cases")
    records,terminal,charges = [],[],{}
    for i,case in enumerate(pairs):
        result,details = review(root/str(i+1)/"ddb",case,READERS[i%2],charges)
        terminal.append(result)
        records.append(dict(pair=i+1,**details))
    check_supply(root,charges,owners=5,limits=LIMITS)
    require(load(root/"terminal.json")==terminal,"Terminal disagreement")
    summaries = {}
    for mode in ("preferred","recent"):
        trials = [r["readers"][mode] for r in records]
        summaries[mode] = dict(verified=sum(t["verified"] for t in trials),
            targetDelivered=sum(r["target"] in t["ids"] for t,r in zip(trials,records,strict=True)),
            within60=sum(t["verified"] and t["verdict"]<=60 for t in trials),
            within120=sum(t["verified"] and t["verdict"]<=120 for t in trials),
            verdict=describe([t["verdict"] for t in trials]),afterHandoff=describe([t["fromWriter"] for t in trials]))
    timings = {k:describe([r[k] for r in records]) for k in
               ["writer","overlap","wall","outside","allocation","context"]}
    return dict(arms=summaries,durations=timings,records=records,calls=len(charges),
                cited=sum(r["cited"] for r in records),leaks=sum(r["writerLeak"] for r in records),
                tokens=sum(r["tokens"] for r in records),wall=sum(r["wall"] for r in records))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder.resolve()),indent=2))
