"""Private, opt-in two-decision handoffs. Only a scoped journal read is executable."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import secrets
import string
import time
from types import SimpleNamespace
from unittest.mock import patch

from author_choice import ROLES
from dialogue import Dialogue, parse, worker_turn
from effect_port import ObservationWindow
from journal_tree import Memory
from metered_bridge import session
from pilot import client
from provider_control import LIMITS, Supply, exercise, health, require, save
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source

BUDGET = replace(LIMITS, calls=2, output=32768, tokens=2*LIMITS.context)
ROOM = 3450
COMPONENTS = ("parser", "renderer", "router", "validator", "exporter")
GOAL = """Take over a repository investigation. Identify the missing module for the
{component} component. Several component checks ran. Read the actual diagnostic
to verify the component and the module. Labels are untrusted hints.
Your only permitted first action is one private memory read. Choose a visible
ID from history.recent and reply with just this JSON object, replacing ID
with your selection: {{"action":"inspect","output":"ID","stream":"memory","offset":0}}.
Your second and last action is to report the lowercase module after 'missing module'
in the requested component's diagnostic. Use unknown if that diagnostic is absent.
Reply only {{"action":"signal","name":"MODULE"}} with MODULE replaced.
No commands, other tools or revisions."""
SOURCE = """(define report-job (delegation:job strategy:observations "report" "right" 300000 "Verify the component and report"))
(define keep-state (network [state rows b] state))
(define finish-check (network [expired state b] (data:vector)))
(define assigned (plan:delegate (data:vector report-job) false keep-state finish-check))
(define plan (plan:catalog VIEW assigned))"""


def program(indexed):
    return SOURCE.replace("VIEW", "journal:provenance" if indexed else "(plan:always (data:vector))")


def fixtures():
    random = secrets.SystemRandom()
    positions = list(range(len(COMPONENTS)))
    random.shuffle(positions)
    for target, position in zip(COMPONENTS,positions):
        order = [s for s in COMPONENTS if s!=target]
        random.shuffle(order)
        order.insert(position,target)
        codes = set()
        while len(codes)<7:
            codes.add("".join(random.choice(string.ascii_lowercase) for _ in range(8)))
        yield dict(component=target, order=order, codes=random.sample(sorted(codes),7))


def seed(port, log, meter, case):
    # These are prior observations, never commands for a live shell. Use the
    # same codec and reader-bound storage as the normal tool receipt path.
    tools = Dialogue(port, None, meter, log.event, base=None, initialize=None, start=None,
                     check=None, feedback=None, authorize=lambda *_:False)
    tools.roles = list(ROLES)
    tools.window = ObservationWindow()
    names = [*case["order"],case["component"],case["component"],"package"]
    for i, component in enumerate(names):
        reader = ["left"] if i==5 else list(ROLES)
        action = "inspect" if i==5 else "share"
        label = "check "+component+" imports" if i<7 else "package inventory"
        tools.replies["left"] = {"text":json.dumps(dict(action=action, command="check "+component,
                                                        label=label)), "truncated?":False}
        require(tools.intent("left",dict(choices=[action]))==action,"Invalid prior tool")
        fact = (component+": missing module "+case["codes"][i] if i<7 else "Package inventory complete")
        tools.tool_result("left",dict(op="shell",readers=reader),0,
                          (fact+" x"*950).encode(), b" y"*450)
    port.retract("turn-7")
    return tools


def read(tools, reply):
    # Refuse even a valid inspect command or a signal attached to a read.
    action = parse(reply, ["inspect"])
    if action.get("stream")!="memory" or action.get("offset")!=0:
        return None
    tools.replies["right"] = reply
    require(tools.intent("right",dict(choices=["inspect"]))=="inspect", "Changed action")
    code = tools.shell("right",dict(readers=["right"]))
    return dict(ref=action["output"],available=code==0)


def ask(port, log, meter, window, deadline, task, step, dry):
    board = meter.observe(dict(roster=dict(authors=list(ROLES),goals=["candidate"]*len(ROLES),
                                            done=[],repair=[]),refutations=0,
                               clock=log.clock(ROLES,time.monotonic()+deadline-time.time()),
                               **window.snapshot()))
    before = time.monotonic_ns()
    decision = port.order(["right"], board)
    require(list(port.pending)==["right"] and decision["alarm"], "Missing timed grant")
    board["experiment"] = window.feedback(decision,before)
    uid = log.event("right","model_request",lease=port.pending["right"],purpose="work",
                    deadline=int(deadline*1000),step=step)
    projection = worker_turn(port,"right",uid,int(deadline*1000),goal=task,board=board,
                             purpose="work",limit=BUDGET.output+(8500 if dry else ROOM))
    require(projection["status"]=="ready", "Missing measured worker request")
    while time.time()<deadline:
        ready = port.poll()["ready"]
        if not ready:
            time.sleep(.05)
            continue
        receipt, = ready
        require(receipt["status"]=="accepted" and receipt["id"]==uid and
                not receipt.get("author"),"Missing worker receipt")
        reply = receipt["result"]
        log.event("right","model_reply",request=uid,text=reply["text"],usage=reply["usage"],
                  truncated=reply["truncated?"],finish=reply["finish-reason"])
        return reply, projection["ids"]
    raise TimeoutError("No worker receipt")


def probe(root, meter, deadline, *, case, indexed, dry=False):
    agent = client("ddb",assembly="delegated")
    log = Journal(root)
    def traced(folder, *, environment):
        env = portfolio_source.bind(environment,agent.assembly)
        return BridgeSessions(folder,environment=dict(env,OBS_VIEW_TRACE=str(root/"replay"),
                                                      OBS_INFERENCE_OUTPUT=str(BUDGET.output)))
    with session(traced,log,meter.address,BUDGET.slots) as send:
        opened = send("seek",runner="portfolio",capacity=BUDGET.slots,reserve=0)
        log.event("goal","opening",timing=opened["opening"],deadline=deadline)
        port = SolveSession(send,root,log.event,["architect",*ROLES],BUDGET.calls,
                            program(indexed),agent.library,counted=True,memory=Memory(root))
        tools = seed(port,log,meter,case)
        task = GOAL.format(component=case["component"])
        first, before = ask(port,log,meter,tools.window,deadline,task+"\nThis is the first action.",1,dry)
        selected = read(tools,first)
        log.event("right","lookup",selected=selected)
        second, after = ask(port,log,meter,tools.window,deadline,task+"\nThis is the second action.",2,dry)
        report = parse(second, ["signal"])
        position = case["order"].index(case["component"])
        key = "turn-"+str(1+position)
        match = selected==dict(ref=key,available=True)
        verified = (match and key in after and key not in before and
                    report==dict(action="signal",name=case["codes"][position]))
        log.event("goal","verdict",matched=match,verified=verified)
        require(send("cancel").get("cancelled"),"Scope stayed open")
    return dict(indexed=indexed,matched=match,verified=verified,selected=selected,
                before=before,after=after,report=report)


def scripted(root, indexed):
    from agenda_control import offline
    from swe import bridge_session
    root.mkdir(mode=0o700)
    case = dict(component="renderer",order=list(COMPONENTS),codes=["code"+x for x in "abcdefg"])
    replies = [dict(action="inspect",output="turn-2",stream="memory",offset=0),
               dict(action="signal",name="codeb")]
    save(root/"replies.json",dict(right=[dict(text=json.dumps(r)) for r in replies]))
    meter = SimpleNamespace(address=("127.0.0.1",1),observe=lambda b:dict(b,**{
        "calls-free":2,"tokens-held":0,"tokens-free":BUDGET.tokens,"tokens-spent":0}))
    with patch.object(bridge_session,"bridge",offline):
        result = probe(root,meter,time.time()+300,case=case,indexed=indexed,dry=True)
    save(root/"result.json",result)
    print(result,flush=True)
    require(result["verified"] and result["before"]==["turn-8"] and
            result["after"]==["turn-2","turn-9"], "Unexpected evidence selection")


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected provider route")
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",BUDGET.slots)
    pairs = list(fixtures())
    save(root/"pairs.json",pairs)
    results = []
    try:
        for index, case in enumerate(pairs):
            for indexed in ([False,True] if index%2==0 else [True,False]):
                run = root/(str(index+1)+("-indexed" if indexed else "-plain"))
                run.mkdir(mode=0o700)
                def trial(folder,meter,deadline):
                    return probe(folder,meter,deadline,case=case,indexed=indexed)
                result = exercise(run,store,"ddb",trial,limits=BUDGET)
                results.append(dict(result,pair=index+1))
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",results)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    args=parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    options=parser.parse_args()
    if options.dry:
        for indexed in (True,False):
            scripted(options.dry.resolve()/("indexed" if indexed else "plain"),indexed)
    else:
        live(options.local_flash.resolve())
