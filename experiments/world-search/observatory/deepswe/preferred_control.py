"""Private OpenSession control of conditional ranking. Scripted replies, no provider."""
import argparse
import json
import os
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import patch

from agenda_control import offline
from index_control import BUDGET, COMPONENTS, ROLES, ask, seed
from journal_tree import History, Memory
from metered_bridge import session
from pilot import client
from provider_control import require, save
from swe import bridge_session
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source

SOURCE = """(define report-job (delegation:job strategy:observations "report" "right" 300000 "Verify the component"))
(define keep-state (network [state rows b] state))
(define finish-check (network [expired state b] (data:vector)))
(define assigned (plan:delegate (data:vector report-job) false keep-state finish-check))
(define preferred (plan:always (data:vector "check parser imports")))
(define plan (plan:prefer-labels preferred assigned))"""


def run(root):
    root.mkdir(mode=0o700)
    save(root/"replies.json",dict(right=[dict(text="scripted") for _ in range(5)]))
    agent = client("ddb",assembly="delegated")
    log = Journal(root)
    deadline = time.time()+300
    meter = SimpleNamespace(observe=lambda b:dict(b,**{
        "calls-free":5-len(log.requests),"tokens-held":0,"tokens-free":5*BUDGET.context,"tokens-spent":0}))
    def traced(folder, *, environment):
        env = portfolio_source.bind(environment,agent.assembly)
        return BridgeSessions(folder,environment=dict(env,OBS_VIEW_TRACE=str(root/"replay"),
                                                      OBS_INFERENCE_OUTPUT=str(BUDGET.output)))

    with patch.object(bridge_session,"bridge",offline), session(
            traced,log,("127.0.0.1",1),BUDGET.slots) as send:
        opened = send("seek",runner="portfolio",capacity=BUDGET.slots,reserve=0)
        log.event("goal","opening",timing=opened["opening"],deadline=deadline)
        port = SolveSession(send,root,log.event,["architect",*ROLES],5,SOURCE,
                            agent.library,counted=True,memory=Memory(root))
        case = dict(component="parser",order=list(COMPONENTS),codes=["code"+x for x in "abcdefg"])
        tools = seed(port,log,meter,case)
        def record(title,needs=(),kind="shell"):
            data = dict(command="fixture",stdout="values"+" x"*950,stderr=" y"*450)
            return tools.note("left",ROLES,kind,data,label=title,needs=needs)
        for _ in range(4):
            record("unrelated")
        def check(step, key):
            _, ids = ask(port,log,meter,tools.window,deadline,"Check the parser diagnostic",step,True)
            print(step,key,ids,flush=True)
            require(ids==[key],"Wrong active source")
        # Newer entries with the identical label include a private and a withdrawn copy.
        check(1,"turn-1")
        port.retract("turn-1")
        check(2,"turn-12")
        restored = record("check parser imports")
        record("unrelated")
        check(3,restored)
        record("check parser imports",needs=["turn-1"])
        check(4,restored)
        refuted = record("unrelated",kind="refutation")
        check(5,refuted)
        require(send("cancel").get("cancelled"),"Scope stayed open")
    h = History(root)
    for event in h.events.values():
        if event["kind"]=="context":
            messages = json.loads((root/(event["request"]+".json")).read_text())
            header = json.loads(messages[2]["content"])
            key, = event["projection"]["ids"]
            require([m["content"] for m in messages[3:]]==[h.memory.entries[key]["text"]],
                    "Projection changed on delivery")
            require("recall" not in header["experiment"]["brief"] and
                    "turn-1" not in [r["id"] for r in header["history"]["recent"]], "Unexpected pin")
    print("Five private projections checked after delivery")


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    run(parser.parse_args().folder.resolve())
