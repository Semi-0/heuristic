"""Five matched handoff probes. One worker decision, no tool execution or retry."""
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
from dialogue import parse, worker_turn
from effect_port import ObservationWindow
from journal_tree import History, Memory
from metered_bridge import session
from pilot import client
from provider_control import LIMITS, Supply, exercise, health, require, save
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source

BUDGET = replace(LIMITS, calls=1, output=32768)
GOAL = """You have just taken over a repository investigation. Another worker left
a build diagnostic and a more recent packaging log. Report the lowercase module
name following 'missing module' in the build diagnostic. A packaging success
does not identify the missing module. Reply only {"action":"signal","name":"MODULE"}
replacing MODULE with that name or unknown if the build diagnostic is absent.
No tools or other actions are permitted in this handoff probe."""
SOURCE = """(define probe-assignment (delegation:job strategy:observations "report" "right" 120000 "Report the missing module"))
(define probe-keep (network [state rows b] state))
(define probe-done (network [expired state b] (data:vector)))
(define probe-timed (plan:delegate (data:vector probe-assignment) false probe-keep probe-done))
(define plan (plan:recall (data:vector REFS) probe-timed))"""


def probe(root, meter, deadline, *, answer, recall, dry=False):
    agent = client("ddb", assembly="delegated")
    log = Journal(root)
    def traced(folder, *, environment):
        env = portfolio_source.bind(environment, agent.assembly)
        return BridgeSessions(folder, environment=dict(env, OBS_VIEW_TRACE=str(root/"replay"),
                                                      OBS_INFERENCE_OUTPUT=str(BUDGET.output)))

    with session(traced, log, meter.address, BUDGET.slots) as send:
        opened = send("seek", runner="portfolio", capacity=BUDGET.slots, reserve=0)
        log.event("goal", "opening", timing=opened["opening"], deadline=deadline)
        source = SOURCE.replace("REFS", '"turn-1"' if recall else "")
        port = SolveSession(send, root, log.event, ["architect", *ROLES], BUDGET.calls,
                            source, agent.library, counted=True, memory=Memory(root))
        window = ObservationWindow()
        # Two authorized, independently supported entries. Both survive
        # storage, but only one fits in the measured projection.
        for n, message in enumerate(["Build diagnostic: missing module "+answer,
                                     "Packaging completed successfully"], 1):
            key = "turn-"+str(n)
            value = json.dumps(dict(worker="left", stdout=message+" x"*2500))
            port.remember(key, "shell", "candidate", value, ROLES, exit_code=0)
            log.event("left", "evidence", ref=key, readers=ROLES, category="shell")
            window.observe("left", "trial", exit=0)
        board = meter.observe(dict(roster=dict(authors=ROLES,goals=["candidate"]*len(ROLES),
                                               done=[],repair=[]), refutations=0,
                                  clock=log.clock(ROLES,time.monotonic()+deadline-time.time()),
                                  **window.snapshot()))
        before = time.monotonic_ns()
        decision = port.order(["right"], board)
        require(list(port.pending)==["right"] and decision["alarm"], "Missing timed grant")
        board["experiment"] = window.feedback(decision, before)
        uid = log.event("right", "model_request", lease=port.pending["right"], purpose="work")
        # Scripted transport counts characters. Real transport counts wire tokens.
        projection = worker_turn(port, "right", uid, int(deadline*1000), goal=GOAL, board=board,
                                 purpose="work", limit=BUDGET.output+(11300 if dry else 4300))
        require(projection["status"]=="ready", "Missing measured request")
        while time.time()<deadline:
            ready = port.poll()["ready"]
            if not ready:
                time.sleep(.05)
                continue
            receipt, = ready
            require(receipt["status"]=="accepted" and receipt["id"]==uid and
                    not receipt.get("author"), "Unexpected completion")
            reply = receipt["result"]
            log.event("right", "model_reply", request=uid, text=reply["text"],
                      usage=reply["usage"], truncated=reply["truncated?"], finish=reply["finish-reason"])
            choice = parse(reply, ["signal"])
            require(send("cancel").get("cancelled"), "Scope failed to close")
            break
        else:
            raise TimeoutError("Missing worker reply")
    history = History(root)
    key, = [k for k, node in history.walk() if node.role=="right"]
    require(answer in history.recall(key, "turn-1"), "Handoff missing after closure")
    return dict(correct=choice==dict(action="signal", name=answer), ids=projection["ids"],
                visible="turn-1" in projection["ids"], decision=choice, request=uid,
                usage=reply["usage"], seconds=history.events[uid]["seconds"],
                elapsed=time.monotonic()-log.start, recall=recall)


def scripted(root, recall):
    from agenda_control import offline
    from swe import bridge_session
    root.mkdir(mode=0o700)
    save(root/"replies.json", dict(right=[dict(text='{"action":"signal","name":"sample"}')]))
    meter = SimpleNamespace(address=("127.0.0.1",1), observe=lambda b:dict(b,**{
        "calls-free":1,"tokens-held":0,"tokens-free":BUDGET.tokens,"tokens-spent":0}))
    with patch.object(bridge_session, "bridge", offline):
        result = probe(root, meter, time.time()+300, answer="sample", recall=recall, dry=True)
    save(root/"result.json", result)
    print(result, flush=True)


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected provider route")
    root.mkdir(mode=0o700)
    save(root/"before.json", health())
    store = Supply.create(root/"supply", BUDGET.slots)
    pairs = ["".join(secrets.choice(string.ascii_lowercase) for _ in range(8)) for _ in range(5)]
    save(root/"pairs.json", pairs)
    results = []
    try:
        for index, answer in enumerate(pairs):
            for recall in ([False,True] if index%2==0 else [True,False]):
                run = root / (str(index+1) + ("-recall" if recall else "-recent"))
                run.mkdir(mode=0o700)
                def trial(folder,meter,deadline):
                    return probe(folder,meter,deadline,answer=answer,recall=recall)
                result = exercise(run,store,"ddb",trial,limits=BUDGET)
                results.append(dict(result, pair=index+1))
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",results)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    options = parser.parse_args()
    if options.dry:
        for recall in (False,True):
            scripted(options.dry.resolve()/("recall" if recall else "recent"),recall)
    else:
        live(options.local_flash.resolve())
