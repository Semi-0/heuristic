"""One local controlled or live supervision check. No benchmark or retry."""
import argparse
from functools import partial
import os
from pathlib import Path
import time
from unittest.mock import patch

from answer_handoff import CASE, LIMIT, choice, goal, interpreter, options, q, require, save, worker
from provider_control import Supply, exercise, health
from supervised import client

ARM = "supervision"
SOURCE = Path(__file__).with_suffix(".lain").read_text()


def participants(i, arm, answer, *, live):
    commands = options(i)
    opening = q.action("start", workers={"right":commands["right"]}, source=SOURCE)
    planner = {"live":True} if live else q.action("signal", name=answer)
    workers = {r:([{"live":True}]*2 if live else [q.action("inspect+submit", command=commands[r])])
               + [q.action("leave")]*LIMIT.calls for r in ("tool","late")}
    return dict(architect=[opening,planner]+[q.action("yield")]*LIMIT.calls,
                right=[q.action("submit")]+[q.action("leave")]*LIMIT.calls,
                left=[q.action("leave")]*LIMIT.calls, **workers)


def session(path, meter, deadline, *, live, answer):
    with patch.object(q.control, "fixture_bridge", interpreter):
        return q.solve(path, meter, deadline, CASE, ARM, delay=0, goal=goal, choice=choice,
                       reporter=None, answer=answer, participants=partial(participants, live=live),
                       transport="participant_transport.clj", agent=client())


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--dry", type=Path)
    target.add_argument("--local-flash", type=Path)
    args = parser.parse_args()
    worker.check()
    root = (args.dry or args.local_flash).resolve()
    root.mkdir(mode=0o700)
    worker.own_log(root)
    if args.dry:
        path = root/ARM
        path.mkdir(mode=0o700)
        result = session(path, q.dry_meter(LIMIT), time.time()+240, live=False, answer="late")
        save(path/"result.json", result)
    else:
        save(root/"before.json", health())
        store = Supply.create(root/"supply", LIMIT.slots)
        try:
            result = exercise(root, store, ARM, partial(session, live=True, answer=None), limits=LIMIT)
        finally:
            save(root/"after.json", health())
    save(root/"terminal.json", result)
