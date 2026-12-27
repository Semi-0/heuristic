"""Verify the paired hidden-value control from stored evidence, with no tool launches."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from audit_stream import (check_stream, inspect as inspect_ddb, project, RULE, FORMAT,
                          trace_packets, rows, require)
from audit_native_output import inspect as inspect_native, PROFILE
from retained_sample import COMMAND, HEADER, GOAL, PRIVATE, OFFSET, END, CAP, commit, verifier

STDOUT = 2*OFFSET+19
TOTAL = STDOUT+len(END)
STORED = STDOUT-65536
TOKENS = 131072


def absent(packet, target):
    text = json.dumps(packet)
    octal = commit(target+"\n").split("'")[1]
    require(target not in text and json.dumps(octal)[1:-1] not in text,"Witness exposed before read")


def check_ddb(target, path, events, wire, long):
    packets,contexts,requests = trace_packets(path,wire,events)
    require(long and [q["role"] for q in requests]==["architect","left"]+["right"]*4,
            "Unexpected DDB requests")
    actions,observations = [],{}
    for i,req in enumerate(requests):
        key = req["id"]
        ms,text = packets[key]
        require(ms[1]["content"]==GOAL,"Goal changed")
        if i<4:
            absent(ms,target)
        if i==0:
            require(text==RULE and "replaces the active policy" in ms[0]["content"],"Not a Lain author")
            continue
        header = json.loads(ms[2]["content"])
        ids = [] if i<3 else [f"turn-{k}" for k in range(1,i)]
        used = STORED if ids else 0
        require(ms[0]["content"]==FORMAT and header["worker"]==req["role"] and header["policy"]==RULE
                and header["log_bytes"]==dict(limit=CAP,used=used,remaining=CAP-used)
                and "retain" in header["retention"] and contexts[key]["ids"]==ids
                and contexts[key]["limit"]==15000 and len(ms)==3+len(ids),"Worker view mismatch")
        for ref,m in zip(ids,ms[3:],strict=True):
            require(observations.setdefault(ref,m["content"])==m["content"],"Changed evidence")
        actions.append(json.loads(text))
    shared,private,page,edit = map(json.loads,observations.values())
    lookup = dict(action="inspect",output="turn-1",stream="stdout",offset=OFFSET)
    require(actions==[dict(action="share",command=COMMAND,retain=CAP),
                      dict(action="inspect",command=PRIVATE),lookup,
                      dict(action="inspect",command=commit(target+"\n")),dict(action="submit")],
            "Unexpected action or repeated command")
    preview = HEADER.ljust(1024)+f"\n[... {STDOUT-2048} bytes omitted ...]\n"+" "*1024
    require(shared["command"]==COMMAND and shared["worker"]=="left" and shared["exit"]==7
            and shared["stdout"]==preview and shared["stderr"]==END and shared["stored"]==STORED
            and shared["retained"]==dict(stdout=[[0,STDOUT]]) and shared["read"]==dict(lookup,offset=0)
            and private==dict(worker="right",command=PRIVATE,exit=0,stdout="private-marker\n",stderr="")
            and page==dict(worker="right",output="turn-1",stream="stdout",offset=OFFSET,size=512,
                           text=(target+"\n").ljust(512))
            and edit==dict(worker="right",command=commit(page["text"]),exit=0,stdout="committed\n",stderr=""),
            "Unexpected excerpt, page or edit")
    first,second,last = [e for e in events if e["kind"]=="output"]
    require(first["requested"]==CAP and first["stdout_stored"]==STORED and first["stderr_stored"]==0
            and first["storage"]==dict(limit=CAP,used=STORED,remaining=CAP-STORED)
            and "storage" not in second and "storage" not in last, "Wrong storage charge")
    # Hash the complete expected stream in bounded pieces, including the hidden middle.
    h = sha256(HEADER.encode())
    for count,suffix in ((OFFSET-len(HEADER),target+"\n"),(OFFSET,"")):
        while count:
            chunk = min(count,65536)
            h.update(b" "*chunk)
            count -= chunk
        h.update(suffix.encode())
    require(first["stdout_hash"]==h.hexdigest() and first["stdout"]==STDOUT and
            first["stdout_kept"]==65536,"Incomplete source")
    check_stream(first,"stderr",END.encode(),0,b"")
    for e,raw in ((second,b"private-marker\n"),(last,b"committed\n")):
        check_stream(e,"stdout",raw,0,b"")
        check_stream(e,"stderr",b"",0,b"")
    return requests


def check_native(target, path, case, wire):
    require(case=="page" and len(list(path.glob("request-*.json")))==len(wire)==5,"Missing requests")
    history = []
    for i,rec in enumerate(wire.values()):
        data = (path/f"request-{i}.json").read_bytes()
        body = json.loads(data)
        ms = body["messages"]
        if i<3:
            absent(body,target)
        require(sha256(data).hexdigest()==rec["digest"] and
                {k:v for k,v in body.items() if k not in ("tools","tool_choice","messages")}==PROFILE
                and body["tool_choice"]=="auto" and len(body["tools"])==rec["tools"]==73
                and ms[1]==dict(role="user",content=[dict(type="text",text=GOAL)]) and
                len(ms)==rec["messages"]==3+2*i and ms[2:2+len(history)]==history,
                "Native packet drift")
        history = ms[2:-1]
    ref = None
    for i,command in enumerate((COMMAND,PRIVATE,None,commit(target+"\n"))):
        reply,feedback = history[i*2:i*2+2]
        call, = reply["tool_calls"]
        require(reply["role"]=="assistant" and feedback["role"]=="tool" and
                call["id"]==feedback["tool_call_id"]==f"tool-call-{i}","Crossed tool references")
        output = feedback["content"]
        fn = call["function"]
        args = json.loads(fn["arguments"])
        if command is None:
            prefix = (f"URI: {ref}\nCapture status: COMPLETE; complete: T; truncated: NIL\n"
                      f"Total retained bytes: {TOTAL}; observed bytes: {TOTAL}\n"
                      f"Byte offset: {OFFSET}; returned bytes: 512\nNext byte offset: {OFFSET+512}\nContent:\n")
            require(fn["name"]=="t_8_resource__read" and
                    args=={"uri":ref,"byte-offset":OFFSET,"byte-count":512} and
                    output==prefix+(target+"\n").ljust(512),"Invalid native range or witness")
            continue
        require(fn["name"]=="t_5_shell__run" and args==dict(command=command),"Wrong native command")
        preview,meta = output.split("\n\nShell result metadata: ")
        expected = {0:HEADER.ljust(6000-len(END))+END,1:"private-marker\n",3:"committed\n"}[i]
        size = len(expected) if i else TOTAL
        require(preview==expected and f":EXIT-CODE {0 if i else 7} :EXECUTION-STATUS :EXITED" in meta
                and f":STREAM :COMBINED :OMITTED-BYTES {size-len(expected)} " in meta
                and f":BYTE-COUNT {size} :OBSERVED-BYTE-COUNT {size} :COMPLETE-P T :TRUNCATED-P NIL" in meta
                and f":CAPTURE-BYTE-LIMIT {CAP} " in meta,"Native visibility drift")
        if not i:
            ref, = re.findall(r':REFERENCE "(shell-log:[A-Za-z0-9/_-]+/output)"',meta)


def startup(path, *, fresh=True):
    """Partition the solver clock until dispatch. Include setup and inter-event gaps."""
    events = rows(path,"events.jsonl")
    points = {}
    for event in events:
        if event["kind"]=="runtime":
            require(event["fresh"] is fresh,"Interpreter start mode changed")
        kind = event["kind"]
        if kind=="effect":
            kind = event["instruction"]["op"]
        points.setdefault(kind,event["seconds"])
        if kind=="model_request":
            break
    result = {}
    before = 0
    for key in ("resize","runtime","opening","base","split","order","model_request"):
        require(points[key]>=before,"Startup clock drift")
        result[key] = points[key]-before
        before = points[key]
    return result


def compare(pair, replay=None):
    target = (pair/"ddb/target").read_text()
    for arm in ("ddb","native"):
        root = pair/arm
        require((root/"target").read_text()==target and (root/"sample/instruction.md").read_text()==GOAL
                and (root/"sample/tests/test.sh").read_text()==verifier(target),"Changed input or grader")
    task,digest,ddb = inspect_ddb(pair/"ddb",1,tokens=TOKENS,offset=OFFSET,
        check_inputs=lambda *args:check_ddb(target,*args))
    require(ddb["total_bytes"]==TOTAL and ddb["kept"]==65536+len(END),"Inconsistent retention")
    ddb.update(resident=ddb["kept"],stored=STORED,kept=TOTAL)
    ddb["startup"] = startup(pair/"ddb/combined")
    require(abs(sum(ddb["startup"].values())-ddb["first"])<1e-6,"Startup accounting")
    patch = Path("artifacts/logs/artifacts/model.patch")
    raw = (pair/"ddb/ddb-race"/patch).read_bytes()
    require(raw==(pair/"native/native-autolith"/patch).read_bytes() and
            sha256(raw).hexdigest()==digest,"Different patches")
    result = dict(task=task,patch=digest,bytes=len(raw),offset=OFFSET,ddb=ddb)
    if replay:
        replay.mkdir(mode=0o700,parents=True,exist_ok=True)
    result["native"] = inspect_native(pair/"native","page",result,replay,size=TOTAL,offset=OFFSET,
        check_inputs=lambda *args:check_native(target,*args))
    if replay:
        project(pair/"ddb",ddb,replay/"ddb.jsonl",streams=True)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair",type=Path)
    parser.add_argument("--replay",type=Path)
    opt = parser.parse_args()
    print(json.dumps(compare(opt.pair,opt.replay),indent=2))
