"""Read-only checks on known native log captures and paired DDB fixture receipts."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from audit_stream import compare, PRIVATE, COMMIT, SHORT, LONG, OFFSET, RESULT, PROMPT
from audit_meter import audit as check_stop, rows, reconcile_meter, PROFILE, require
from audit_race import audit, budget, seconds
from acp_stdio import FRAME, FRAMES, WIRE, CHUNK

SIZE = 50348053


def prompts(private, case, wire):
    require(len(list(private.glob("request-*.json")))==len(wire), "Unexpected packet count")
    history = []
    for i,rec in enumerate(wire.values()):
        data = (private/f"request-{i}.json").read_bytes()
        body = json.loads(data)
        messages = body["messages"]
        require(sha256(data).hexdigest()==rec["digest"] and
                len(body["tools"])==rec["tools"] and body["tool_choice"]=="auto" and
                {k:v for k,v in body.items() if k not in ("tools","tool_choice","messages")}==PROFILE
                and len(messages)==rec["messages"]==3+2*i and
                messages[1]==dict(role="user",content=[dict(type="text",text=PROMPT)])
                and messages[0]["role"]=="system" and messages[-1]["role"]=="user" and
                messages[2:2+len(history)]==history, "Changed prompt or wire receipt")
        history = messages[2:-1]
    require(len(history)==2*(len(wire)-1), "Incomplete feedback")
    ref = None
    commands = [SHORT if case=="short" else LONG, PRIVATE, COMMIT]
    if case=="page":
        commands.insert(2,None)
    for i,command in enumerate(commands):
        response,feedback = history[i*2:i*2+2]
        call, = response["tool_calls"]
        require(response["role"]=="assistant" and call["id"]==feedback["tool_call_id"]==f"tool-call-{i}"
                and feedback["role"]=="tool", "Tool link mismatch")
        tool = call["function"]
        args = json.loads(tool["arguments"])
        output = feedback["content"]
        if command is None:
            prefix = (f"URI: {ref}\nCapture status: COMPLETE; complete: T; truncated: NIL\n"
                      f"Total retained bytes: {SIZE}; observed bytes: {SIZE}\n"
                      f"Byte offset: {OFFSET}; returned bytes: 512\nNext byte offset: {OFFSET+512}\nContent:\n")
            require(tool["name"]=="t_8_resource__read" and
                    args=={"uri":ref,"byte-offset":OFFSET,"byte-count":512} and
                    output==prefix+RESULT.ljust(512,b" ").decode(), "Wrong range, source or bytes")
            continue
        require(tool["name"]=="t_5_shell__run" and args==dict(command=command), "Changed shell call")
        preview,meta = output.split("\n\nShell result metadata: ")
        expected = {SHORT:RESULT.decode()+"diagnostic\n",LONG:"Result at byte 16384\n".ljust(5989)+"diagnostic\n",
                    PRIVATE:"private-marker\n",COMMIT:RESULT.decode()}[command]
        size = SIZE if command==LONG else len(expected)
        code = 7 if i==0 else 0
        require(preview==expected and f":EXIT-CODE {code} :EXECUTION-STATUS :EXITED" in meta and
                f":STREAM :COMBINED :OMITTED-BYTES {size-len(expected)} " in meta and
                f":BYTE-COUNT {size} :OBSERVED-BYTE-COUNT {size} :COMPLETE-P T :TRUNCATED-P NIL" in meta
                and ":CAPTURE-BYTE-LIMIT 67108864 " in meta,"Incorrect shell feedback")
        if i==0:
            ref, = re.findall(r':REFERENCE "(shell-log:[A-Za-z0-9/_-]+/output)"',meta)


def transport(events, log):
    io, = [v for k,v in events if k=="acp-io"]
    require(0<io["frames"]<=FRAMES and 0<io["peak"]<=FRAME+CHUNK and
            0<io["stdin"]+io["stdout"]+io["stderr"]<=WIRE and
            io["kept"]==min(io["stderr"],65536)==log.stat().st_size and
            (io["kept"]<io["stderr"] or sha256(log.read_bytes()).hexdigest()==io["digest"]),
            "ACP stream mismatch")
    return io


def inspect(root, case, ddb, replay, *, check_inputs=prompts, size=SIZE, offset=OFFSET):
    trial = root/(root.name+"-autolith")
    info = audit(trial)
    stored = json.loads((root/"autolith.json").read_bytes())
    result = json.loads((trial/"result.json").read_bytes())
    require(info==dict(stored,wall=None) and info["case"]=="autolith" and info["passed"] and
            info["bytes"]==ddb.get("bytes",215) and info["digest"]==ddb["patch"] and result["task_checksum"]==ddb["task"]
            and [budget(e) for e in info["resources"]]==[{"collector":8}]*2,
            "Unmatched Harbor checks or resource limits")
    private = root/"combined"
    meter = rows(private,"meter.jsonl")
    end = meter[-1]["seconds"]
    n = 5 if case=="page" else 4
    stats,balance,wire = reconcile_meter(private,"acp",n,end,tokens=131072)
    opened,closed = rows(private,"attempt.jsonl")
    require(opened["action"]=="opened" and closed["action"]=="exit" and closed["balance"]==balance
            and 0<seconds(result)<=stored["wall"]<=end<=closed["seconds"]<=120, "Attempt clock or balance")
    check_inputs(private,case,wire)
    acp = info["acp"]
    io = transport(acp,trial/"agent/acp.log")
    require(io["drained"] and io["exit"]==0 and
            [(v["method"],v["stop"]) for k,v in acp if k=="acp-end"]==[
                ("initialize",None),("session/new",None),("_autolith/state",None),
                ("session/prompt","end_turn"),("session/close",None)], "Missing native close")
    tools = [v for k,v in acp if k=="acp-tool"]
    require(len(tools)==2*(n-1), "Unexpected tool count")
    for i in range(n-1):
        a,b = tools[i*2:i*2+2]
        require(a["id"]==b["id"] and a["id"].endswith(f'"tool-call-{i}")') and
                a["status"]=="in_progress" and b["status"]==("completed" if i else "failed"),
                "Unexpected tool status")
    requests = [e for e in meter if e["event"]=="request"]
    settled = [e for e in meter if e["event"]=="settle"]
    require([e["id"] for e in requests]==[e["id"] for e in settled]==list(wire)
            and all(a["seconds"]<=b["seconds"] for a,b in zip(settled,requests[1:])), "Turn order")
    def gap(i):
        return requests[i+1]["seconds"]-settled[i]["seconds"]
    handoff = (datetime.fromisoformat(result["verifier"]["started_at"])-
               datetime.fromisoformat(result["agent_execution"]["finished_at"])).total_seconds()
    stats.update(wall=stored["wall"],agent=seconds(result["agent_execution"]),handoff=handoff,
                 verifier=seconds(result["verifier"]),preview=21 if case=="short" else 6000,
                 kept=21 if case=="short" else size,launched=3,pages=n-4,first=requests[0]["seconds"],
                 feedback=gap(0),page_gap=gap(2) if n==5 else None,
                 frames=io["frames"],stdout=io["stdout"],peak=io["peak"])
    if replay:
        project(replay,case,requests,end,stats,wire,offset)
    return stats


def project(path, case, requests, end, row, wire, offset):
    """Timestamp feedback when first seen in a provider request. Export no payloads."""
    history = []
    def add(at,action,**fields):
        history.append(dict(type="workspace",seq=len(history),ms=round(at*1000),
                            role="collector",action=action,**fields))
    label = {"short":"Short","long":"Long without read","page":"Long with read"}[case]
    add(requests[0]["seconds"],"resize",title="Autolith · "+label,mode="Scripted",native=True,
        roles=[],units=dict(collector=8))
    ids = []
    for i,req in enumerate(requests):
        at = req["seconds"]
        if i:
            ref = f"E{i}"
            ids.append(ref)
            if case=="page" and i==3:
                add(at,"page",ref=ref,parent="E1",stream="log",offset=offset,size=512,
                    gap=round(row["page_gap"]*1000))
            else:
                size = row["kept"] if i==1 else 15 if i==2 else 10
                add(at,"output",ref=ref,size=size,kept=size,preview=row["preview"] if i==1 else size)
        add(at,"context",ids=list(ids),tokens=wire[req["id"]]["prompt"])
    add(end,"settled",grade=1,wall=round(row["wall"]*1000),verifier=round(row["verifier"]*1000),
        units={},frames=row["frames"],peak=row["peak"],calls=row["calls"],tokens=row["prompt"])
    (path/(case+".jsonl")).write_text("".join(json.dumps(e,ensure_ascii=False)+"\n" for e in history))


def stops(root):
    result = {}
    for case in ("timeout","disconnect"):
        path, = root.glob(case+"-*")
        stats = check_stop(path,case)
        record = json.loads((path/"result.json").read_bytes())["result"]
        require(transport(record["events"],path/"acp.log")["exit"]!=0 and
                not any(k=="acp-end" and v["method"]=="session/prompt" for k,v in record["events"]),
                "Unexpected successful termination")
        result[case] = stats
    path, = root.glob("acp-stop-*")
    record = json.loads((path/"result.json").read_bytes())
    events = record["events"]
    io = transport(events,path/"acp.log")
    require(record["stop"]=="cancelled" and len(record["calls"])==1 and
            events[-1]==["sandbox-retired",dict(exit=io["exit"])] and
            record["sent"]<=record["terminal"]<=record["removed"]<=record["close"]
            and record["removed"]-record["sent"]<10, "Unconfirmed retirement")
    result["cancel"] = dict(terminal=record["terminal"]-record["sent"],
                            removed=record["removed"]-record["sent"])
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("native","short","long"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--replay",type=Path)
    opt = parser.parse_args()
    ddb = compare(opt.short,opt.long)
    result = dict(task=ddb["task"],patch=ddb["patch"])
    if opt.replay:
        opt.replay.mkdir(mode=0o700,parents=True,exist_ok=True)
    for case in ("short","long","page"):
        root, = opt.native.glob(case+"-*")
        result[case] = inspect(root,case,ddb,opt.replay)
    result["stops"] = stops(opt.native)
    print(json.dumps(result,indent=2))
