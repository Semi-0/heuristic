"""One local feedback check on an existing fixed-candidate repair.

The trusted test transport can send one review and at most two turns per
replacement worker to Flash. Model text never enters a shell or the verifier.
"""
import argparse
from functools import partial
import os
from pathlib import Path
import time
from unittest.mock import patch

from concurrent_feedback import CASE, LIMIT, choice, interpreter, options, q, require, save, worker
from provider_control import Supply, exercise, health

ARM = "answers"
SOURCE = Path(__file__).with_suffix(".lain").read_text()


def goal(i):
    title, tests, choices = q.CASES[i]
    commands = "\n".join(f"{r} uses {n} to commit return {choices[q.NAMES.index(n)][0]}"
                         for r,n in options(i).items())
    return (f"Repair solve(x) for {title}. Each worker tests one fixed candidate in an isolated "
            "checkout. Aim for a verified patch quickly. Only the single named command for your "
            "worker is available. To commit and check your candidate in one action send "
            '{"action":"inspect+submit","command":"NAME"}. Workers can act during planner review. '
            "The public check independently tests every example.\n"+commands+"\n"+q.note(tests))


def participants(i, arm, answer, *, live):
    commands = options(i)
    opening = q.action("start", workers={"right":commands["right"]}, source=SOURCE)
    reviewer = {"live":True} if live else q.action("signal", name=answer)
    workers = {r:([{"live":True}]*2 if live else [q.action("inspect+submit", command=commands[r])])
               + [q.action("leave")]*LIMIT.calls for r in ("tool","late")}
    return dict(architect=[opening,reviewer]+[q.action("yield")]*LIMIT.calls,
                right=[q.action("submit")]+[q.action("leave")]*LIMIT.calls,
                left=[q.action("leave")]*LIMIT.calls, **workers)


def session(path, meter, deadline, *, live, answer):
    with patch.object(q.control, "fixture_bridge", interpreter):
        return q.solve(path, meter, deadline, CASE, ARM, delay=0, goal=goal, choice=choice,
                       reporter=None, answer=answer, participants=partial(participants, live=live),
                       transport="participant_transport.clj", agent=q.control.client("ddb", assembly=ARM))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--dry", type=Path)
    target.add_argument("--local-flash", type=Path)
    parser.add_argument("--answer", choices=("tool","late"))
    args = parser.parse_args()
    require(bool(args.dry) == bool(args.answer), "Only scripted sessions supply an answer")
    worker.check()
    root = (args.dry or args.local_flash).resolve()
    root.mkdir(mode=0o700)
    worker.own_log(root)
    if args.dry:
        path = root/ARM
        path.mkdir(mode=0o700)
        result = session(path, q.dry_meter(LIMIT), time.time()+180, live=False, answer=args.answer)
        save(path/"result.json", result)
    else:
        save(root/"before.json", health())
        store = Supply.create(root/"supply", LIMIT.slots)
        try:
            result = exercise(root, store, ARM, partial(session, live=True, answer=None), limits=LIMIT)
        finally:
            save(root/"after.json", health())
    save(root/"terminal.json", result)
