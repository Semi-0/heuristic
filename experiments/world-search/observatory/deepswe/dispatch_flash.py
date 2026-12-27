"""One local Flash review during an opening tool, with independent worker turns.

Only named commands can change disposable files. Never execute model text.
The opening is replayed. A fixed wall delay controls the first result and
does not depend on the planner's response. Later commands return normally.
"""
import argparse
from functools import partial
import os
from pathlib import Path
import queue
import time
from unittest.mock import patch

from check_direct import CASE, LIMIT, choice, pilot, q, recorded, require, save, settings, worker
from choose_opening import interpreter, options, task_owner
from provider_control import Supply, exercise, health

PROFILE = "remembered"
DELAY = 150


def goal(i):
    title, tests, candidates = q.CASES[i]
    commands = "\n".join(f"{r} can use {op} to commit return {candidates[q.NAMES.index(op)][0]}"
                         for r,op in options(i).items())
    return (f"Repair solve(x) for {title}. Find a verified patch quickly. Four slots. "
            "Each worker has its own checkout. Only the operations below exist. A successful "
            "operation has committed the expression. Submit an existing commit with "
            '{"action":"submit"} or commit and submit with '
            '{"action":"inspect+submit","command":"NAME"}. Left has no candidate. '
            "A failed candidate cannot change its expression. The opening is replayed. "
            "The first planner review and up to two turns per candidate use Flash. "
            "Later reviews yield and further worker turns leave. The verifier checks every example.\n"
            +commands+"\n"+q.note(tests))


def participants(i, arm, answer):
    leave = [q.action("leave")]*LIMIT.calls
    return dict(architect=[answer, {"live":True}] + [q.action("yield")]*(LIMIT.calls-2),
                left=leave, **{r:[{"live":True}]*2 + leave[2:] for r in options(i)})


def session(path, meter, deadline, *, answer, agent):
    gate = {}

    class Log(q.control.Record):
        def event(self, role, kind, **fields):
            key = super().event(role, kind, **fields)
            if role == "late" and kind == "launched" and "due" not in gate:
                gate["due"] = time.monotonic()+DELAY
            return key

    class Delivery(q.Deferred):
        def receive(self, timeout):
            if "late" in self.jobs and time.monotonic() < gate["due"]:
                if len(self.jobs) == 1:
                    time.sleep(timeout)
                    raise queue.Empty
                # Other tickets can finish first. Files.receive pops the latest.
                require(next(reversed(self.jobs)) != "late", "Expected opening ticket first")
            return super().receive(timeout)

    with patch.object(q.control, "fixture_bridge", interpreter), patch.object(q, "Deferred", Delivery):
        return q.solve(path, meter, deadline, CASE, PROFILE, answer=answer, delay=DELAY,
                       goal=goal, choice=choice, reporter=None, participants=participants,
                       record=Log, transport="participant_transport.clj", agent=agent)


def prepare(prior):
    worker.check()
    answer = recorded(prior)
    initial = pilot.client("ddb", assembly=PROFILE)
    agent = task_owner.CLIENTS["ddb"](**vars(initial))
    require(settings(agent)==settings(initial), "Restored a different client")
    script = participants(CASE,PROFILE,answer)
    live = {(r,n) for r,seq in script.items() for n,item in enumerate(seq) if item=={"live":True}}
    require(live == {("architect",1)} | {(r,i) for r in ("late","right","tool") for i in (0,1)}
            and all(choice(CASE,r,op)==q.NAMES.index(op) and choice(CASE,r,"bad") is None
                    for r,op in options(CASE).items()), "Check routes and fixed operations")
    return answer, agent


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior",type=Path)
    parser.add_argument("--local-flash",required=True,type=Path)
    args = parser.parse_args()
    answer, agent = prepare(args.prior.resolve())
    root = args.local_flash.resolve()
    root.mkdir(mode=0o700)
    worker.own_log(root)
    save(root/"settings.json",settings(agent))
    save(root/"before.json",health())
    store = Supply.create(root/"supply",LIMIT.slots)
    try:
        result = exercise(root,store,PROFILE,partial(session,answer=answer,agent=agent),limits=LIMIT)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",result)
