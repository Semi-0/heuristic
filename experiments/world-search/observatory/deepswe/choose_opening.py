"""One local repair with an unprescribed Flash opening and fixed workers.

The participant transport limits live calls to the planner's first two
grants. An additional review costs a grant and yields. No benchmark inputs.
"""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
from unittest.mock import patch

from consult_planner import (CASE, LIMIT, choice, interpreter, options, pilot,
                             q, require, save, task_owner, worker)
from provider_control import Supply, exercise, health

PROFILE = "overlap"
ARM = "choice"


def goal(i):
    title, tests, expressions = q.CASES[i]
    candidates = "\n".join(f"{r} has command {n} to commit return {expressions[q.NAMES.index(n)][0]}"
                           for r,n in options(i).items())
    return (f"Repair solve(x) for {title}. Find a verified patch quickly. Choose your own "
            "opening and team. On its first grant each candidate worker commits its own "
            "fixed expression and submits for verification. A direct start can also run "
            "the named command below for that worker. Repeating it leaves the file unchanged. "
            "The named operations are the only commands in this fixture. A failed worker "
            "cannot change its expression. Left has no candidate. Four slots are available. "
            "Only the first two planner turns are live, including this opening. Further "
            "reviews yield. The verifier checks all the examples.\n"+candidates+"\n"+q.note(tests))


def participants(i, arm, answer):
    leave = [q.action("leave")] * LIMIT.calls
    return dict(architect=[{"live":True}]*2 + [q.action("yield")] * (LIMIT.calls-2), left=leave,
                **{role: [q.action("inspect+submit", command=op)] + leave[1:]
                   for role,op in options(i).items()})


def client():
    initial = pilot.client("ddb", assembly=PROFILE)
    agent = task_owner.CLIENTS["ddb"](**json.loads(json.dumps(vars(initial))))
    require(type(initial) is type(agent) and pilot.settings(initial) == pilot.settings(agent),
            "Profile changed during restoration")
    return agent


def settings():
    config = dict(pilot.settings(client()), limits=asdict(LIMIT))
    for k in ("checkpoint", "grader"):
        config.pop(k)
    return config


def session(path, meter, deadline):
    with patch.object(q.control, "fixture_bridge", interpreter):
        return q.solve(path, meter, deadline, CASE, ARM, delay=0, goal=goal, choice=choice,
                       reporter=None, participants=participants,
                       transport="participant_transport.clj", agent=client())


def preflight():
    worker.check()
    script = participants(CASE, ARM, None)
    require([(r,i) for r,seq in script.items() for i,m in enumerate(seq) if m == {"live":True}]
            == [("architect",0),("architect",1)], "Unexpected live grant")
    require(all(choice(CASE,r,cmd)==q.NAMES.index(cmd)
                and choice(CASE,r,"unknown") is None for r,cmd in options(CASE).items()),
            "Worker operation changed")
    return settings()


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-flash", required=True, type=Path)
    root = parser.parse_args().local_flash.resolve()
    config = preflight()
    root.mkdir(mode=0o700)
    worker.own_log(root)
    save(root/"settings.json", config)
    save(root/"before.json", health())
    store = Supply.create(root/"supply", LIMIT.slots)
    try:
        result = exercise(root, store, ARM, session, limits=LIMIT)
    finally:
        save(root/"after.json", health())
    save(root/"terminal.json", result)
