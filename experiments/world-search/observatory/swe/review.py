"""Reconcile a finished graph campaign from immutable journals and provider receipts."""
import gzip
import json
from pathlib import Path
import re


def read(path):
    return json.loads(path.read_text())


def verify(ok, message):
    if not ok:
        raise ValueError(message)


def watch_scope(offer,seen):
    """Freeze the names and publication boundary at callback dispatch."""
    if offer["signal"]["state"]=="evidence":
        return tuple(offer["watch"]["roles"]),seen


def carried_roles(role,state,scope):
    """Resolve local aliases under the preceding activation's authority."""
    if "carry" not in state:
        return []
    names=state["carry"]
    verify(scope is not None and state.get("continuation") is True and state.get("wake")
           and isinstance(names,list) and 1<=len(names)<=8
           and all(isinstance(n,str) and re.fullmatch("[a-z][a-z-]{0,40}",n) for n in names)
           and len(set(names))==len(names),"Invalid continued watch")
    carried=[role+"/"+n for n in names]
    verify(set(carried)<=set(scope[0]),"Continued watch names a job outside the preceding group")
    return carried


def plan_watch(role,state,seen,accepted_ms,scope):
    """Bind the plan's subscription. No grant or job is issued here."""
    prefix=role+"/"
    members=[prefix+j["id"] for w in state["waves"] for j in w]
    carry=carried_roles(role,state,scope)
    watch=dict(roles=members+carry,since=scope[1] if carry else seen,on=state["wake"])
    if carry:
        watch["carried"]=carry
    if "match" in state:
        watch["match"]=state["match"]
    if "deadline" in state:
        limit=state["deadline"]
        watch.update(target=prefix+limit["drop"],
                     **{"limit-ms":limit["limit-ms"],"since-ms":accepted_ms})
    return watch


def guide_lengths(guide):
    """Public sizes of trusted sections. No prompt text crosses this boundary."""
    verify(isinstance(guide,list) and 1<=len(guide)<=32,"Invalid instruction guide")
    lengths={}
    for row in guide:
        verify(isinstance(row,dict) and set(row)=={"id","text"} and
               isinstance(row["id"],str) and re.fullmatch("[a-z][a-z-]{0,40}",row["id"]) and
               row["id"] not in lengths and isinstance(row["text"],str) and
               0<len(row["text"])<=8192,"Invalid instruction section")
        lengths[row["id"]]=len(row["text"])+1
    return lengths


def trial_outcome(fact, report):
    """Only the tool envelope on the first output line supplies a status."""
    if fact["kind"]!="trial":
        return {}
    prefix=fact["source"]+" "+fact.get("subject","")[:12]+"\n"
    verify(report.startswith(prefix),"Changed trial report")
    match=re.match(r"exit (-?[0-9]{1,3})\n",report[len(prefix):])
    if not match or abs(int(match[1]))>255:
        return {}
    return {"exit":int(match[1])}


def check_outcome(fact, report, required):
    if required or "exit" in fact:
        code=trial_outcome(fact,report)
        verify(("exit" not in fact and not code) or
               type(fact.get("exit")) is int and fact["exit"]==code.get("exit"),
               "Changed trial exit")


def event_sample(fact,ms):
    return dict(ms=ms,**{k:fact[k] for k in ("id","kind","source","exit") if k in fact})


def plan_ms(start, end):
    """Measure from planning submission through acceptance, before rounding either clock."""
    verify(end>=start,"Invalid planning interval")
    return max(1,round((end-start)*1000))


def opening_ms(row,runtime):
    """Partition a timed seek. The compiler and journal have separate clocks."""
    data=row["opening"]
    verify(row["kind"]=="policy" and row.get("operation")=="seek" and row.get("index")==1
           and type(data) is dict and set(data)=={"reused","prepare","sample","configure"}
           and type(data["reused"]) is bool and not (runtime and runtime["fresh"] and data["reused"]),
           "Invalid opening clock")
    phases={key:data[key] for key in ("prepare","sample","configure")}
    elapsed=row["elapsed"]
    acquisition=runtime["elapsed"] if runtime else 0
    verify(all(type(n) is int and n>=0 for n in phases.values()) and
           type(elapsed) in (float,int) and 0<=elapsed<=row["seconds"] and
           sum(phases.values())<=(elapsed-acquisition)*1e9,"Invalid opening durations")
    phases["other"]=(elapsed-acquisition)*1e9-sum(phases.values())
    return dict(reused=data["reused"],**{k:round(v/1e6,2) for k,v in phases.items()})


def planner_ms(row,start,prepared):
    """Partition a proposal's elapsed time without adding overlapping preparation."""
    data=row["planner"]
    verify(row["kind"] in ("plan","rejected") and start is not None and
           type(data) is dict and set(data)-{"precompiled"}=={"phases_ns","prepared_ns","queue_ns","polled"},
           "Invalid planner clock")
    phases=data["phases_ns"]
    polled,queue,early=data["polled"],data["queue_ns"],data["prepared_ns"]
    end=row["seconds"]
    use=row.get("sandbox_use")
    verify(type(phases) is dict and set(phases)=={"startup","world","bindings","source","result"}
           and all(type(n) is int and n>=0 for n in (*phases.values(),queue,early))
           and type(use) is int and 1<=use<=8 and (use==1 or phases["startup"]==0)
           and ("precompiled" not in data or (use==1 and data["precompiled"] is True))
           and (early>0)==prepared and early<=end*1e9
           and type(polled) in (float,int) and start<=polled<=end
           and sum(phases.values())+queue<=(polled-start)*1e9,"Invalid planner durations")
    other=(polled-start)*1e9-sum(phases.values())-queue
    amounts=dict(phases,queue=queue,other=other,handling=(end-polled)*1e9)
    return {k:round(v/1e6,2) for k,v in amounts.items()}


def reply_ms(requested,polled):
    """Include the wait to collect this reply, excluding later handling."""
    verify(polled>=requested,"Invalid reply interval")
    return round((polled-requested)*1000)


def delivery_ms(row,requested):
    """Keep the request clock local. The bridge reports a duration only."""
    data=row["delivery"]
    verify(type(data) is dict and set(data) in ({"polled"},{"polled","queue_ns"}),
            "Invalid reply delivery")
    polled=data["polled"]
    age=data.get("queue_ns",0)
    verify(type(polled) in (int,float) and type(age) is int and age>=0 and
            requested<=polled<=row["seconds"] and age<=(polled-requested)*1e9,
            "Invalid reply clock")
    result={"handlingMs":round(1000*(row["seconds"]-polled),2)}
    if "queue_ns" in data:
        result["queueMs"]=round(age/1e6,2)
    return result


def completion(root):
    """Match the watchdog unit and evidence folder, even when terminal.json is missing."""
    task = root / "wake-task.json"
    if not task.exists() or not (root/"protocol.json").exists():
        return None
    data = read(task)
    unit = data["unit"]
    match = re.fullmatch(r"lain-test-([0-9a-f]{32})\.service", unit)
    if not match or Path(data["evidence"]).resolve() != root.resolve():
        return None
    watchdog = Path.home()/".local/state/lain-watchdog"
    receipt = watchdog/"receipts"/(match[1]+".json")
    if not receipt.exists():
        return None
    job = read(receipt)
    verify(job["token"] == match[1], "Different watchdog unit")
    if not job["finished"]:
        return None
    stop = dict(end=job["at"], interrupted=bool(job.get("interrupted")),
                terminalFile=(root/"terminal.json").is_file())
    if stop["interrupted"]:
        for log in sorted(watchdog.glob("events.jsonl*")):
            with log.open() as stream:
                for line in stream:
                    if unit not in line:
                        continue
                    event = json.loads(line)
                    if (abs(event["evaluated"]-job["at"]) < 30 and
                        event["decision"]["reason"] == "thermal-critical" and
                        any(x.get("unit")==unit and x.get("status")=="stop-requested"
                            for x in event.get("receipts",[]))):
                        stop.update(temperature=float(event["telemetry"]["temperature"]),
                                    critical=float(event["limits"]["critical"]))
    return stop


def provider_totals(root):
    totals = {}
    for path in (root/"model-traces").glob("*/*.response.json.gz"):
        with gzip.open(path) as src:
            response = json.load(src)
        key = response["requestId"]
        verify(key not in totals, "Duplicate response ID")
        totals[key] = int(response["response"]["usage"]["total_tokens"])
    return totals


def reconcile(folder, record, stop, totals):
    journal = folder/"events.jsonl"
    if not journal.exists():
        return
    with journal.open() as stream:
        entries = [json.loads(line) for line in stream if line.endswith("\n")]
    calls = [e for e in entries if e["kind"]=="model_request"]
    ids = {e["id"] for e in calls}
    verify(len(ids)==len(calls), "Duplicate call in journal")
    recorded = {e.get("requestId",e["after"]):int(e["usage"].get("total_tokens",0))
                for e in entries if e["kind"]=="model_response"}
    verify(all(totals.get(k, 0)==n for k,n in recorded.items()), "Provider usage mismatch")
    record.update(requests=[e["seconds"] for e in calls],
                  tokens=sum(totals.get(k,0) for k in ids),
                  missingResponses=len(ids-totals.keys()),
                  unconsumedTokens=sum(totals.get(k,0) for k in ids-recorded.keys()))
    if record["status"] in ("running","grading") and stop["interrupted"]:
        start = next(e for e in entries if e["kind"] in ("start","search_start"))
        allowance = read(folder.parents[1]/"protocol.json")["per_agent_seconds"]
        origin = start["deadline"]/1000-allowance-start["seconds"]
        elapsed = stop["end"]-origin
        verify(elapsed>=entries[-1]["seconds"]-0.1, "Watchdog predates journal")
        if record["status"]=="running":
            record["seconds"]=round(elapsed,3)
        record.update(status="stopped",reason="thermal" if "temperature" in stop else "interrupt",
                      cutoffSeconds=round(elapsed,3),lastEventSeconds=round(entries[-1]["seconds"],3))
    if (record["status"]=="stopped" and entries[-1]["kind"]=="stopped" and
        len(entries)>1 and entries[-2].get("finish")=="tool_calls"):
        record["reason"]="tool-calls"
    if record["status"]=="graded":
        grade = read(folder/"grades.json")[-1]
        iid = folder.name.removesuffix("-lain")
        official = folder.parents[1]/"logs/run_evaluation"/f"verified20-lain-{grade['attempt']}"/"lain"/iid/"report.json"
        verify(read(official)[iid] == grade["report"], "Official grader report mismatch")
        tests = grade["report"]["tests_status"]
        record["official"] = {key:len(tests[key]["success"]) for key in ("FAIL_TO_PASS","PASS_TO_PASS")}
