"""Check one saved Flash continuation with simultaneous review and execution.

Only allowlisted edits in disposable checkouts. No benchmark inputs, shell
commands from the model, second consultation, automated repeats or retries.
"""
import argparse
from functools import partial
from hashlib import sha256
import os
from pathlib import Path
import time
from unittest.mock import patch

from audit_checkpoint_flash import History, load
from checkpoint_flash import LIMIT, goal as original_goal, options, q, require, save, worker
from provider_control import Supply, exercise, health

HERE = Path(__file__).resolve().parent
CASE = 2
ARM = "recovery"
DIGEST = "3b1573581ae664d400a30b0133544f0c07caf8f4f9f489b519ee8b7f6e879cf0"


def program(archive):
    path = archive/"live"/ARM
    history = History(path)
    event, = [e for e in history.events.values() if e["kind"] == "order" and e["role"] == "architect"]
    src = event["source"]
    require(load(path/"result.json")["verified"] and event["decision"]["status"] == "scheduled"
            and sha256(src.encode()).hexdigest() == load(archive/"feedback.json")["planner"]["sourceDigest"]
            == DIGEST, "Expected the accepted Flash program from the previous review")
    template = Path(__file__).with_suffix(".lain").read_text()
    require(template.count("SAVED_PROGRAM") == 1, "Missing saved policy port")
    return template.replace("SAVED_PROGRAM", src)


def goal(i):
    commands = ", ".join(f"{r} uses {c}" for r,c in options(i).items())
    return (original_goal(i) + "\nEach fixed expression has one installed command. " + commands +
            '. Use the single command name for your own worker. For example, '
            '{"action":"inspect+submit","command":"NAME"} commits and requests the public check. '
            'Independent work authorized by the current plan can proceed during review.')


def choice(i, role, command):
    return worker.choice(i, role, command) if command == options(i).get(role) else None


def participants(i, arm, answer, *, source, live):
    commands = options(i)
    opening = q.action("start", workers={"right":commands["right"]}, source=source)
    reviewer = {"live":True} if live else q.action("yield")
    work = {role:([{"live":True}]*LIMIT.calls if live else
                  [q.action("inspect+submit", command=commands[role]),q.action("leave")])
            for role in ("tool","late")}
    return dict(architect=[opening,reviewer]+[q.action("yield")]*LIMIT.calls,
                right=[q.action("submit"),q.action("leave")],left=[q.action("leave")],**work)


def interpreter(root, *, environment, transport):
    require(transport == "participant_transport.clj", "Unexpected test transport")
    return q.bridge_session.interpreter(root,
        ["bash",str(HERE.parent/"swe"/"interpreter.sh"),str(HERE/transport),str(root)],
        environment=environment)


def session(path, meter, deadline, *, source, live):
    # The regular interpreter keeps the completion trace under model-traces.
    with patch.object(q.control, "fixture_bridge", interpreter):
        return q.solve(path,meter,deadline,CASE,ARM,delay=0,goal=goal,choice=choice,reporter=None,
                       participants=partial(participants,source=source,live=live),
                       transport="participant_transport.clj",
                       agent=q.control.client("ddb",assembly=ARM))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--dry",type=Path)
    target.add_argument("--local-flash",type=Path)
    args=parser.parse_args()
    worker.check()
    source=program(args.archive)
    root=(args.dry or args.local_flash).resolve()
    root.mkdir(mode=0o700)
    worker.own_log(root)
    if args.dry:
        path=root/ARM
        path.mkdir(mode=0o700)
        record=session(path,q.dry_meter(LIMIT),time.time()+180,source=source,live=False)
        save(path/"result.json",record)
    else:
        save(root/"before.json",health())
        store=Supply.create(root/"supply",LIMIT.slots)
        try:
            record=exercise(root,store,ARM,partial(session,source=source,live=True),limits=LIMIT)
        finally:
            save(root/"after.json",health())
    save(root/"terminal.json",record)
