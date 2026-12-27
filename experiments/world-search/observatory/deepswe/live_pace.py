"""One opt-in local repair with the normal portfolio bridge from the first grant.

The test supplies temporary Git workspaces, fixed candidate commands and a
verifier. There are no model scripts, delayed tool receipts or retries.
"""
import argparse
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
from unittest.mock import patch

from choose_opening import CASE, LIMIT, choice, options, pilot, q, require, task_owner, worker
from provider_control import SECONDS, Supply, exercise, health, save

PROFILE = "paced"
LIMITS = replace(pilot.allowance(32768, "objects"), calls=LIMIT.calls, tokens=LIMIT.tokens)
BRIDGE = q.bridge_session.bridge


def goal(i):
    title, tests, candidates = q.CASES[i]
    commands = "\n".join(f"{r} can use {op} to commit return {candidates[q.NAMES.index(op)][0]}"
                         for r,op in options(i).items())
    return (f"Repair solve(x) for {title}. Find a verified patch quickly. Four slots. "
            f"{LIMITS.calls} model calls in total including planning. "
            "Each worker has its own checkout. Only the operations below exist. A successful "
            "operation has committed the expression. The worker can submit an existing "
            "commit for verification. Left has no candidate. Each candidate is fixed. "
            "The verifier checks every example.\n"+commands+"\n"+q.note(tests))


def prepare():
    worker.check()
    original = pilot.client("ddb", assembly=PROFILE)
    agent = task_owner.CLIENTS["ddb"](**json.loads(json.dumps(vars(original))))
    settings = pilot.settings(agent, output=LIMITS.output, grants="objects")
    require(settings==pilot.settings(assembly=PROFILE, output=LIMITS.output, grants="objects"),
            "The restored client differs from the paired profile")
    require(all(choice(CASE,r,op)==q.NAMES.index(op) and choice(CASE,r,"bad") is None
                for r,op in options(CASE).items()), "Wrong operation boundary")
    return agent, dict(case=CASE+1, goal=goal(CASE), seconds=SECONDS,
                       settings=settings, effective_limits=asdict(LIMITS))


def production(root, *, environment, transport):
    require(transport is None, "A scripted bridge is not permitted")
    return BRIDGE(root, environment=environment)


def run(root, inputs):
    agent, spec = prepare()
    require(spec==pilot.read(inputs), "Local inputs changed")
    root.mkdir(mode=0o700)
    worker.own_log(root)
    save(root/"settings.json", spec)
    save(root/"before.json", health())
    store = Supply.create(root/"supply", LIMITS.slots)

    def session(path, meter, deadline):
        require(meter.limits==LIMITS, "Changed grant contract")
        with patch.object(q.control, "fixture_bridge", production):
            return q.solve(path, meter, deadline, CASE, PROFILE, delay=0, reporter=None,
                           participants=lambda *_: {}, goal=goal, choice=choice,
                           transport=None, agent=agent)

    try:
        result = exercise(root, store, PROFILE, session, limits=LIMITS)
    finally:
        save(root/"after.json", health())
    save(root/"terminal.json", result)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-flash", required=True, type=Path)
    parser.add_argument("inputs", type=Path)
    args = parser.parse_args()
    run(args.local_flash.resolve(), args.inputs.resolve())
