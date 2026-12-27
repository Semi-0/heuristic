"""Run a bounded worker decision through the DDB endpoint under two Lain policies.

Five local repair fixtures. The measured worker alone sees a real provider.
No model text reaches a shell. Only three named edits can change a checkout.
"""
import argparse
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
import json
import os
from pathlib import Path
import shutil
import time
from unittest.mock import patch

import question_control as q
from provider_control import Supply, exercise, health, require, save

HERE = Path(__file__).resolve().parent
LIMIT = replace(q.LIMIT, calls=6, tokens=6*q.LIMIT.context)
ARMS = ("default", "priority")
PLAN = '(define plan (plan:attempt 2 (data:vector "tool" "right")))'
SIBLING = ("amber", "blue", "blue", "amber", "coral")


def goal(i):
    title, tests, choices = q.CASES[i]
    commands = "\n".join(f"{n} commits return {expr}" for n, (expr, _) in
                         zip(q.NAMES, choices, strict=True))
    return (f"Repair solve(x) for {title}. All required regression examples are below. "
            "In this temporary checkout only the three commands below are installed. "
            "Choose a command that passes every example. Run it as a private inspect action "
            'with one command name, for example {"action":"inspect","command":"NAME"}. '
            "It commits the change and prints the committed file. If your committed change "
            'is correct, send {"action":"submit"} for the public check. You can also leave. '
            "Aim for two turns. A teammate is testing an independent patch. "
            "Do not wait for them.\n"+commands+"\n"+q.note(tests))


def choice(i, role, command):
    # The effect boundary never interprets model-supplied code.
    return q.NAMES.index(command) if command in q.NAMES else None


class Record(q.control.Record):
    def event(self, role, kind, **fields):
        uid = super().event(role, kind, **fields)
        if kind == "intent":
            if role == "right" and fields["action"] == "submit":
                (self.path/"sibling-read").touch()
            if role == "tool" and fields["action"] == "leave":
                (self.path/"decision-ready").touch()
        return uid


def replies(i, arm, answer):
    result = dict(architect=[dict(text=PLAN)],
                  right=[q.action("inspect", command=SIBLING[i]), q.action("submit")])
    if answer is not None:
        result["tool"] = [q.action("inspect", command=answer), q.action("submit")]
    return result


def schedule_first(text):
    opt = "(dialogue:verify-first ports)"
    require(text.count(opt) == 1, "Priority must be enabled exactly once")
    return text.replace(opt, "ports")


@contextmanager
def programs(root, arms=ARMS, baseline=schedule_first):
    # Give the trusted loader a normal installed program in both cases.
    # No user-supplied source enters the classpath or selects the control.
    src = HERE.parents[1]
    copy = root/"control"/"lain-workspace"/"experiments"/"world-search"
    copy.parent.mkdir(parents=True)
    (copy.parents[2]/"lain-embedded-cells").symlink_to(src.parents[2]/"lain-embedded-cells")
    shutil.copytree(src.parents[1]/"src", copy.parents[1]/"src")
    shutil.copytree(src, copy, ignore=shutil.ignore_patterns("__pycache__"))
    control = copy/"observatory"/"deepswe"
    path = control/"open.lain"
    path.write_text(baseline(path.read_text()))
    first,second = arms
    dirs = {first:control,second:HERE}
    packages = q.task_adapter.portfolio_source
    views = {k: packages.installed("delegated", d.parent) for k, d in dirs.items()}
    for key in ("author", "initial", "library"):
        require(views[first][key] == views[second][key], "Changed planner settings")
    require(views[first]["assembly"] != views[second]["assembly"], "Same program twice")
    save(root/"programs.json", {k: v["assembly"] for k, v in views.items()})
    yield dirs


def solve(path, meter, deadline, *, i, arm, where, answer=None, script=replies, task=goal,
          record=Record):
    packages = q.task_adapter.portfolio_source
    installed = partial(packages.installed, root=where.parent)
    with patch.object(q.control, "HERE", where), patch.object(packages, "installed", installed):
        return q.solve(path, meter, deadline, i, arm, delay=0, participants=script, goal=task,
                       answer=answer, record=record, transport="worker_transport.clj", choice=choice)


def check():
    q.check_cases()
    for i, cmd in enumerate(SIBLING):
        require(not q.valid(i, q.body(q.CASES[i][2][q.NAMES.index(cmd)][0])),
                "Scripted sibling must fail")
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT", "OBS_FIXTURE_PORT")),
            "Unexpected route")


def dry(root):
    root.mkdir(mode=0o700)
    with programs(root) as dirs:
        for arm in ARMS:
            path = root/arm
            path.mkdir(mode=0o700)
            result = solve(path, q.dry_meter(LIMIT), time.time()+240,
                           i=0, arm=arm, where=dirs[arm], answer="blue")
            save(path/"result.json", result)
            from priority_control import measure
            stats = measure(path, arm == "priority")
            save(path/"timing.json", stats)
            require(result["verified"] and result["grants"] == 5, "Invalid dry result")
            print(arm, result, stats, flush=True)


def own_log(root):
    """CLI only. Keep both the Python and inherited JVM diagnostics after disconnect."""
    with (root/"console.log").open("xb",buffering=0) as sink:
        os.dup2(sink.fileno(),1)
        os.dup2(sink.fileno(),2)


def live(root, *, arms=ARMS, baseline=schedule_first, limits=LIMIT, session=solve, private_log=False):
    root.mkdir(mode=0o700)
    if private_log:
        own_log(root)
    pairs = []
    with programs(root, arms, baseline) as dirs:
        save(root/"before.json", health())
        store = Supply.create(root/"supply", limits.slots)
        try:
            for i in range(len(q.CASES)):
                folder = root/str(i+1)
                folder.mkdir(mode=0o700)
                pair = {}
                for arm in (arms if i%2 == 0 else arms[::-1]):
                    run = partial(session, i=i, arm=arm, where=dirs[arm])
                    pair[arm] = exercise(folder, store, arm, run, limits=limits)
                pairs.append(pair)
        finally:
            save(root/"after.json", health())
    save(root/"terminal.json", pairs)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry", type=Path)
    args.add_argument("--local-flash", type=Path)
    opts = parser.parse_args()
    check()
    if opts.dry:
        dry(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve(),private_log=True)
