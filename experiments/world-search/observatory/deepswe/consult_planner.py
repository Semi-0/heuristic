"""One opt-in local planner consultation. Fixed worker actions and public tests."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

from check_milestones import CASE, LIMIT, OPEN, choice, interpreter, pilot, q, require, save, task_owner, worker
from checkpoint_flash import options
from provider_control import Supply, exercise, health

PROFILE = "briefed"


def goal(i):
    title, tests, choices = q.CASES[i]
    candidates = "\n".join(f"{r} tests return {choices[q.NAMES.index(n)][0]}"
                           for r, n in options(i).items())
    return (f"Repair solve(x) for {title}. Find a verified patch quickly. Each available "
            "worker can independently commit and submit its fixed expression in one turn. "
            "A failed worker cannot change its expression. Left has no candidate. "
            "Only the first planner review is live. Later reviews yield. Each worker "
            "gets one attempt. The verifier checks all the examples.\n"+candidates+"\n"+q.note(tests))


def participants(i, arm, answer):
    commands = options(i)
    opening = q.action("start", workers={"right": commands["right"]}, source=OPEN)
    leave = [q.action("leave")] * LIMIT.calls
    return dict(architect=[opening, {"live": True}] + [q.action("yield")] * LIMIT.calls,
                right=[q.action("submit")] + leave, left=leave,
                **{r: [q.action("inspect+submit", command=commands[r])] + leave for r in ("late", "tool")})


def client():
    original = pilot.client("ddb", assembly=PROFILE)
    agent = task_owner.CLIENTS["ddb"](**json.loads(json.dumps(vars(original))))
    require(type(agent) is type(original) and pilot.settings(agent) == pilot.settings(original),
            "Profile changed in child")
    return agent


def session(path, meter, deadline):
    with patch.object(q.control, "fixture_bridge", interpreter):
        return q.solve(path, meter, deadline, CASE, PROFILE, delay=0, goal=goal, choice=choice,
                       reporter=None, participants=participants,
                       transport="participant_transport.clj", agent=client())


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-flash", required=True, type=Path)
    root = parser.parse_args().local_flash.resolve()
    worker.check()
    from dataclasses import asdict
    settings = dict(pilot.settings(client()), limits=asdict(LIMIT))
    for key in ('checkpoint', 'grader'):
        settings.pop(key)
    require(sum(s == {"live": True} for seq in participants(CASE, PROFILE, None).values()
                for s in seq) == 1, "Expected only one live review")
    root.mkdir(mode=0o700)
    worker.own_log(root)
    save(root/"settings.json", settings)
    save(root/"before.json", health())
    store = Supply.create(root/"supply", LIMIT.slots)
    try:
        result = exercise(root, store, PROFILE, session, limits=LIMIT)
    finally:
        save(root/"after.json", health())
    save(root/"terminal.json", result)
