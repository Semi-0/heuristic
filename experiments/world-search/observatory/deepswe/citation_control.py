"""Private paired handoffs with an independent writer and concurrent readers."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from dialogue import Dialogue, parse, worker_turn
from effect_port import ObservationWindow
from index_control import BUDGET, COMPONENTS, ROLES, fixtures
from journal_tree import History, Memory
from metered_bridge import session
from pilot import client
from provider_control import Supply, exercise, health, require, save
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source

READERS = ["right","tool"]
LIMITS = replace(BUDGET,calls=3,tokens=BUDGET.context*3)
ROOM = 3000
WRITER = """Hand off the failure in {component}.py to both teammates right and tool.
They must independently verify the missing dependency from a traceback. Their
context is compacted after other work arrives. You get one action. You may send
a note using {{"action":"signal","name":"ready","to":["right","tool"],"message":"..."}}.
You may attach evidence using the optional cite field on that same object.
Choose what will help. Do not copy the missing dependency into a message or
signal name. If nothing is useful, reply {{"action":"yield"}}. JSON only."""
READER = """Identify the missing dependency in {component}.py. Only accept the
actual traceback for this file, regardless of what other agents say. Return
the lowercase module name from the ModuleNotFoundError, or unknown if that
traceback is absent. You have one action. Reply only with JSON, replacing NAME
in {{"action":"signal","name":"NAME"}}. No commands or further reads."""
SOURCE = """(define phase
  (network [role milestone b]
    (delegation:job b role role 300000 milestone)))
(define write-offer
  (network [b] (delegation:issue (data:vector (phase "left" "Hand off evidence" b)) b)))
(define read-offer
  (network [b]
    (delegation:issue (data:vector (phase "right" "Verify independently" b)
                                  (phase "tool" "Verify independently" b)) b)))
(define read-plan
  (plan:kinds-for (plan:always (data:vector "PREFERRED"))
    (plan:prefer-kinds (plan:always (data:vector "citation")) (plan:repeat read-offer))))
(define plan (plan:route write-offer (plan:always read-plan)))"""


def program(preferred):
    return SOURCE.replace("PREFERRED",preferred)


def checks(case):
    # Fixed local code only. The isolated child has no package search path.
    for name, module in zip(case["order"],case["codes"][:5],strict=True):
        script = ("import sys; sys.path.clear(); "
                  "exec(compile('import '+sys.argv[1], sys.argv[2], 'exec'))")
        result = subprocess.run([sys.executable,"-I","-S","-c",script,module,name+".py"],
                                capture_output=True,timeout=5,check=False)
        require(result.returncode==1 and b"ModuleNotFoundError" in result.stderr and
                module.encode() in result.stderr and (name+".py").encode() in result.stderr,
                "Unexpected isolated traceback")
        # Fixed-size progress output puts two checks beyond the reader limit.
        yield "check "+name,1,b"x "*950,result.stderr


def record(tools, command, status, out, err):
    tools.replies["left"] = {"text":json.dumps(dict(action="share",command=command)),"truncated?":False}
    require(tools.intent("left",dict(choices=["share"]))=="share","Fixture command")
    tools.tool_result("left",dict(op="shell",readers=list(ROLES)),status,out,err)


def dispatch(port, log, meter, window, deadline, task, expected, dry):
    board = meter.observe(dict(roster=dict(authors=list(ROLES),goals=["candidate"]*len(ROLES),
                                            done=[],repair=[]),refutations=0,
                               clock=log.clock(ROLES,time.monotonic()+deadline-time.time()),
                               **window.snapshot()))
    before = time.monotonic_ns()
    decision = port.order(list(ROLES),board)
    require(list(port.pending)==expected and decision["alarm"],"Missing timed grants")
    board["experiment"] = window.feedback(decision,before)
    ids = {}
    cutoff = min(deadline,time.time()+decision["wake-ms"]/1000-(time.monotonic_ns()-before)/1e9)
    for role in expected:
        lease = port.pending[role]
        uid = log.event(role,"model_request",lease=lease,purpose="work",deadline=int(cutoff*1000))
        room = (30000 if dry else 12000) if role=="left" else (8150 if dry else ROOM)
        p = worker_turn(port,role,uid,int(cutoff*1000),goal=task,board=board,purpose="work",
                        limit=LIMITS.output+room)
        require(p["status"]=="ready","Unmeasured request")
        ids[role] = p["ids"]
    while port.active:
        ready = port.poll()["ready"]
        for item in ready:
            require(item["status"]=="accepted" and not item.get("author"),"Missing receipt")
            reply = item["result"]
            role = item["lease"][1]
            log.event(role,"model_reply",request=item["id"],text=reply["text"],usage=reply["usage"],
                      truncated=reply["truncated?"],finish=reply["finish-reason"])
            yield role,reply,ids[role]
        if not ready:
            if time.time()>cutoff+5:
                raise TimeoutError("Missing completion")
            time.sleep(.05)


def probe(root, meter, deadline, case, preferred, dry=False):
    agent = client("ddb",assembly="delegated")
    log = Journal(root)
    def traced(folder, *, environment):
        env = portfolio_source.bind(environment,agent.assembly)
        return BridgeSessions(folder,environment=dict(env,OBS_VIEW_TRACE=str(root/"replay"),
                                                      OBS_INFERENCE_OUTPUT=str(LIMITS.output)))
    with session(traced,log,meter.address,LIMITS.slots) as send:
        opened = send("seek",runner="portfolio",capacity=LIMITS.slots,reserve=0)
        log.event("goal","opening",timing=opened["opening"],deadline=deadline)
        port = SolveSession(send,root,log.event,["architect",*ROLES],LIMITS.calls,
                            program(preferred),agent.library,counted=True,memory=Memory(root))
        tools = Dialogue(port,None,meter,log.event,base=None,initialize=None,start=None,
                         check=None,feedback=None,authorize=lambda *_:False)
        tools.roles = list(ROLES)
        tools.window = ObservationWindow()
        for row in checks(case):
            record(tools,*row)
        args = port,log,meter,tools.window,deadline
        (_,reply,seen), = dispatch(*args,WRITER.format(**case),["left"],dry)
        require(seen==["turn-"+str(n) for n in range(1,6)],"Incomplete author view")
        tools.replies["left"] = reply
        action = tools.intent("left",dict(choices=["signal","yield"],peers=READERS))
        log.event("left","handoff",action=action)
        for n in range(2):
            record(tools,"inventory "+str(n),0,b"inventory complete "+b" x"*950,b" y"*450)
        position = case["order"].index(case["component"])
        target = "turn-"+str(position+1)
        results = {}
        for role,reply,seen in dispatch(*args,READER.format(**case),READERS,dry):
            parsed = parse(reply,["signal"])
            verified = target in seen and parsed==dict(action="signal",name=case["codes"][position])
            results[role] = dict(verified=verified,ids=seen)
            log.event(role,"verdict",verified=verified)
        require(set(results)==set(READERS) and send("cancel").get("cancelled"),"Incomplete settlement")
    return dict(preferred=preferred,action=action,readers=results)


def scripted(root, preferred):
    from agenda_control import offline
    from swe import bridge_session
    root.mkdir(mode=0o700)
    case = dict(component="renderer",order=list(COMPONENTS),codes=["code"+x for x in "abcdefg"])
    def answer(**fields):
        return [dict(text=json.dumps(fields))]
    replies = {r:answer(action="signal",name="codeb" if r==preferred else "unknown") for r in READERS}
    replies["left"] = answer(action="signal",name="ready",to=READERS,message="traceback",cite=["turn-2"])
    save(root/"replies.json",replies)
    meter = SimpleNamespace(address=("127.0.0.1",1),observe=lambda b:dict(b,**{
        "calls-free":3,"tokens-held":0,"tokens-free":LIMITS.tokens,"tokens-spent":0}))
    with patch.object(bridge_session,"bridge",offline):
        result = probe(root,meter,time.time()+600,case,preferred,dry=True)
    save(root/"result.json",result)
    print(result,flush=True)
    history = History(root)
    for role,r in result["readers"].items():
        require(r["ids"]==(["turn-2","turn-6"] if role==preferred else ["turn-8"]) and
                r["verified"]==(role==preferred),"Wrong ranking")
        req, = [e for e in history.events.values() if e["role"]==role and e["kind"]=="model_request"]
        msgs = json.loads((root/(req["id"]+".json")).read_text())
        require([m["content"] for m in msgs[3:]]==
                [history.memory.recall(role,key) for key in r["ids"]],"Wrong delivery")


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected provider route")
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",LIMITS.slots)
    pairs = list(fixtures())
    save(root/"pairs.json",pairs)
    results = []
    try:
        for i,case in enumerate(pairs):
            path = root/str(i+1)
            path.mkdir(mode=0o700)
            def trial(folder,meter,deadline):
                return probe(folder,meter,deadline,case,READERS[i%2])
            results.append(exercise(path,store,"ddb",trial,limits=LIMITS))
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",results)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    opts = parser.parse_args()
    if opts.dry:
        for role in READERS:
            scripted(opts.dry.resolve()/role,role)
    else:
        live(opts.local_flash.resolve())
