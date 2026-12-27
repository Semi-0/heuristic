"""Two concurrent owners, each with a fresh counted solve and meter twice. Scripted replies only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time

from meter_control import HERE, LIMITS, Meter, script, message, require
from metered_bridge import Interpreter, session
from solve_session import SolveSession

sys.path.insert(0,str(HERE.parent/"swe"))
from solve import BridgeSessions, Journal

LIBRARY = "\n".join((HERE.parent/"flash"/file).read_text() for file in ("width.lain","portfolio.lain"))
LIMIT = replace(LIMITS,slots=2)
ROLES = ["architect","scout","hedge","confirm","other"]


def run(root, name, barrier):
    previous = None
    with Interpreter(root/(name+"-owner"),LIMIT.slots) as owner:
        for index in range(2):
            marker = name+"-"+str(index)
            private = root/marker
            private.mkdir(mode=0o700)
            journal = Journal(private)
            meter = Meter(private/"meter.jsonl",LIMIT)
            def answer(body):
                require(body["messages"]==[dict(role="user",content="Read the observation."),
                        dict(role="user",content=marker)],"Crossed private observation or wrong gateway")
                journal.event("goal","waiting")
                barrier.wait(timeout=45)
                journal.event("goal","joined")
                return message(marker)
            until = time.monotonic()+120
            try:
                with (script(private,"http",meter,answer,until) as address,
                      session(BridgeSessions,journal,address,LIMIT.slots,owner) as send):
                    opened = send("seek",runner="portfolio",capacity=LIMIT.slots,reserve=0)
                    require(opened["status"]=="suspended","No open portfolio")
                    if previous is not None:
                        try:
                            previous("cancel")
                        except ValueError as exc:
                            require("Invalid solve scope" in str(exc),"Unexpected stale route failure")
                            journal.event("goal","stale-rejected")
                        else:
                            raise ValueError("A retired sender reached its successor")
                    previous = send
                    port = SolveSession(send,private,journal.event,ROLES,LIMIT.calls,
                                        (HERE/"author.lain").read_text(),LIBRARY,counted=True)
                    facts = meter.observe(dict(roster=dict(authors=ROLES[1:],goals=["route"]*4,done=[],repair=[])))
                    port.order(ROLES,facts)
                    port.remember("only","public","route",marker,["architect"])
                    uid = journal.event("architect","model_request",lease=port.pending["architect"])
                    context = port.start_turn("architect",uid,int(time.time()*1000)+60000,subject="route",
                              limit=27648,before=[dict(role="user",content="Read the observation.")])
                    require(context["ids"]==["only"],"Stale evidence")
                    while port.active and time.monotonic()<until:
                        batch = port.poll()["ready"]
                        if batch:
                            item, = batch
                            require(item["result"]["text"]==marker and item["status"]=="accepted",
                                    "Incorrect reply")
                        else:
                            time.sleep(.025)
                    require(not port.active,"Timeout waiting for reply")
                    send("cancel")
                balance = meter.status()
                require(balance["closed"] and not balance["active"] and not balance["held"]
                        and not balance["unresolved"] and balance["calls"]==1, "Meter did not settle")
                journal.event("goal","released",balance=balance)
            except BaseException:
                barrier.abort()
                raise


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="route-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    before = dict(os.environ)
    barrier = threading.Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(run,root,side,barrier) for side in ("east","west")]
        for job in jobs:
            job.result()
    require(dict(os.environ)==before,"Changed launcher environment")
    print("Both simultaneous routes delivered two independent turn receipts.")
