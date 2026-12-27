"""Verify byte windows, reader-specific prompts, work and independent grades."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

from audit_dialogue import check_flow, project, ROLES
from audit_meter import rows, require, trace_packets, reconcile_meter
from audit_race import audit, budget, seconds
from dialogue import FORMAT
from dialogue_sample import PRIVATE, COMMIT
from stream_sample import SHORT, LONG, OFFSET, RULE
from fixture import PROMPT

RESULT = b" 00 2a ff\n"
START = b"Result at byte 16384\n".ljust(OFFSET,b" ")
END = b"diagnostic\n"


def check_stream(event, stream, start, spaces, end):
    size = len(start)+spaces+len(end)
    digest = sha256(start)
    while spaces:
        n = min(spaces,65536)
        digest.update(b" "*n)
        spaces -= n
    digest.update(end)
    require(event[stream]==size and event[stream+"_kept"]==min(size,65536)
            and event[stream+"_hash"]==digest.hexdigest(),"Byte count, retention or digest changed")


def check_prompts(path, events, wire, long):
    packets, contexts, requests = trace_packets(path,wire,events)
    require([q["role"] for q in requests]==["architect","left"]+["right"]*(3+long),
            "Unexpected grants")
    turns = [packets[q["id"]] for q in requests]
    require(turns[0][1]==RULE and "replaces the active policy" in turns[0][0][0]["content"],
            "Unexpected allocation policy")
    expected = [[],[],["turn-1","turn-2"]]
    if long:
        expected.append(expected[-1]+["turn-3"])
    expected.append(expected[-1]+[f"turn-{3+long}"])
    actions, observations = [], {}
    for q,(ms,reply),ids in zip(requests[1:],turns[1:],expected,strict=True):
        header = json.loads(ms[2]["content"])
        require(ms[0]["content"]==FORMAT and ms[1]["content"]==PROMPT and header["worker"]==q["role"]
                and header["policy"]==RULE and contexts[q["id"]]["ids"]==ids
                and contexts[q["id"]]["limit"]==15000 and len(ms)==3+len(ids), "Reader scope drift")
        for key,m in zip(ids,ms[3:],strict=True):
            require(observations.setdefault(key,m["content"])==m["content"],"Observation changed")
        actions.append(json.loads(reply))
    lookup = dict(action="inspect",output="turn-1",stream="stdout",offset=OFFSET)
    require(actions==[dict(action="share",command=LONG if long else SHORT),
                      dict(action="inspect",command=PRIVATE)]+([lookup] if long else [])+
                     [dict(action="inspect",command=COMMIT),dict(action="submit")],
            "Unexpected action or repeated work")
    shared,private,*rest = map(json.loads,observations.values())
    require(private==dict(worker="right",command=PRIVATE,exit=0,stdout="private-marker\n",stderr="")
            and rest[-1]==dict(worker="right",command=COMMIT,exit=0,stdout=RESULT.decode(),stderr="")
            and shared["worker"]=="left" and shared["command"]==actions[0]["command"]
            and shared["exit"]==7, "Wrong private or shared observations")
    if long:
        expected_head = START[:1024].decode()+"\n[... 33568778 bytes omitted ...]\n"+" "*1024
        expected_err = " "*512+"\n[... 16776203 bytes omitted ...]\n"+" "*(512-len(END))+END.decode()
        require(shared["stdout"]==expected_head and shared["stderr"]==expected_err
                and shared["read"]==dict(lookup,offset=0)
                and shared["retained"]==dict(stdout=[[0,32768],[33538058,33570826]],
                                             stderr=[[0,32768],[16744459,16777227]])
                and "00 2a ff" not in shared["stdout"]
                and all("text" not in json.loads(m["content"]) for m in turns[3][0][3:])
                and rest[0]==dict(worker="right",output="turn-1",stream="stdout",offset=OFFSET,
                                  size=512,text=RESULT.ljust(512,b" ").decode()), "Page drift")
    else:
        require(shared["stdout"]==RESULT.decode() and shared["stderr"]==END.decode()
                and "read" not in shared, "Unexpected short receipt")
    return requests


def inputs(path, events, wire, long):
    requests = check_prompts(path,events,wire,long)
    shared,private,commit = [e for e in events if e["kind"]=="output"]
    check_stream(shared,"stdout",START+RESULT if long else RESULT,33554432 if long else 0,b"")
    check_stream(shared,"stderr",b"",16777216 if long else 0,END)
    for e,raw in ((private,b"private-marker\n"),(commit,RESULT)):
        check_stream(e,"stdout",raw,0,b"")
        check_stream(e,"stderr",b"",0,b"")
    return requests


def inspect(root, long, *, check_inputs=inputs, tokens=66560, offset=OFFSET):
    trial = root/(root.name+"-race")
    info = audit(trial)
    stored = json.loads((root/"race.json").read_bytes())
    result = json.loads((trial/"result.json").read_bytes())
    require(info==dict(stored,wall=None) and info["passed"] and info["selection"]=="right" and
            info["calls"]==5+long and info["remaining"]==1-long and info["revisions"]==1
            and stored["wall"]>=seconds(result)>0,"Unconfirmed trial")
    path = root/"combined"
    row,balance,wire = reconcile_meter(path,"ddb",info["calls"],stored["wall"],tokens=tokens)
    events = rows(path,"events.jsonl")
    def get(kind):
        return [e for e in events if e["kind"]==kind]
    check_flow(events,"right","left",info["digest"],pages=long)
    requests = check_inputs(path,events,wire,long)
    shared,private,commit = get("output")
    refs = [f"turn-{i}" for i in range(1,4+long)]
    require([e["ref"] for e in get("evidence")]==refs and
            [e["readers"] for e in get("evidence")]==[ROLES]+[["right"]]*(2+long)
            and [e["ref"] for e in get("output")]==[refs[0],refs[1],refs[-1]]
            and [e["role"] for e in get("launched")]==["left","right","right"]
            and [e["exit"] for e in get("arrived")]==[7,0,0] and len(get("page"))==long,
            "Repeated execution or wrong reader")
    if long:
        page, = get("page")
        require(page["available"] and page["role"]=="right" and page["stream"]=="stdout"
                and page["source"]=="turn-1" and page["ref"]=="turn-3" and page["offset"]==offset
                and page["size"]==512 and requests[3]["seconds"]<page["seconds"]<requests[4]["seconds"],
                "Unlinked read")
    proof, = get("verified")
    checked, = get("checked")
    published, = get("promoted")
    snapshot, = get("snapshot")
    ledger = rows(path,"leases.jsonl")
    require(checked["passed"] and published["role"]==checked["role"]==snapshot["role"]=="right"
            and checked["head"]==published["head"]==snapshot["head"]
            and checked["digest"]==published["digest"]==snapshot["digest"]==info["digest"]
            and published["submitted"]==info["receipt"]["head"] and
            proof["proof"]=={"status":"verified","premise-count":3,"cancel":[]}
            and ledger[-1]["sealed"] and ledger[-1]["remaining"]==1-long and not ledger[-1]["busy"]
            and events[-1]["balance"]==dict(balance,closed=False), "Missing proof or stale commit")
    grants = [budget(e) for e in events if "grants" in e]
    require(grants[0]==grants[-1]=={"collector":8} and grants[5]==dict(collector=4,**dict.fromkeys(ROLES,1))
            and all(a["seconds"]<=b["seconds"] for a,b in zip(events,events[1:])), "Grant or clock drift")
    def when(phase,point):
        return datetime.fromisoformat(result[phase][point+"_at"])
    row.update(agent=seconds(result["agent_execution"]),verifier=seconds(result["verifier"]),
               handoff=(when("verifier","started")-when("agent_execution","finished")).total_seconds(),
               selection="right",receipts=len(get("receipt")),launched=len(get("launched")),
               first=requests[0]["seconds"],output=shared["seconds"],proof=proof["seconds"],
               total_bytes=shared["stdout"]+shared["stderr"],kept=shared["stdout_kept"]+shared["stderr_kept"],
               pages=long,page_cost=sum(e["elapsed"] for e in get("page")),
               orders=sum(e["elapsed"] for e in get("order")),resumes=sum(e["elapsed"] for e in get("receipt")),
               contexts=sum(e["elapsed"] for e in get("context")))
    return result["task_checksum"],info["digest"],row


def compare(short, long):
    task,patch,small = inspect(short,0)
    other,digest,large = inspect(long,1)
    require(task==other and patch==digest,"Fixture mismatch")
    return dict(task=task,patch=patch,short=small,long=large)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("short",type=Path)
    parser.add_argument("long",type=Path)
    parser.add_argument("--replay",type=Path)
    opt = parser.parse_args()
    result = compare(opt.short,opt.long)
    if opt.replay:
        opt.replay.mkdir(mode=0o700,parents=True,exist_ok=True)
        for size in ["short","long"]:
            project(getattr(opt,size),result[size],opt.replay/(size+".jsonl"),streams=True)
    print(json.dumps(result,indent=2))
