"""One optional Flash review after a failed direct start on five local fixtures.

Only the first consultation can reach the provider. All commands are names
in a fixed lookup table. Never execute model-supplied shell commands.
"""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import time

from author_context import live, options, q, require, save, worker

ARMS = ("responsive", "checkpoint")
LIMIT = replace(worker.LIMIT, output=12288, calls=9, tokens=9*worker.LIMIT.context)


def goal(i):
    title, tests, choices = q.CASES[i]
    candidates = "\n".join(f"{r} tests return {choices[q.NAMES.index(n)][0]}"
                           for r, n in options(i).items())
    return (f"Repair solve(x) for {title}. Minimize time to a verified patch. Each named "
            "worker can independently commit and submit its fixed expression in one grant. "
            "Left is idle and has no candidate. A failed worker cannot change its answer. "
            "The opening team consists of right alone. There is at most one live review. "
            "You can keep the team or revise to any Lain plan, choose the order, run "
            "candidates in parallel or leave slots idle. For example, "
            '(define plan (plan:attempt 2 (data:vector "a" "b" "c"))) '
            "tries two at once and replaces a refuted worker with the next. Use actual "
            "worker names. A replacement must define plan. All regression examples follow.\n"
            + candidates + "\n" + q.note(tests))


def participants(i, arm, answer):
    commands = options(i)
    opening = q.action("start", workers={"right":commands["right"]})
    scripts = {r:[q.action("inspect+submit", command=commands[r]), q.action("leave")]
               for r in ("tool", "late")}
    scripts["right"] = [q.action("submit"), q.action("leave")]
    scripts["left"] = [q.action("leave")]
    scripts["architect"] = [opening, answer] + [q.action("yield")] * LIMIT.calls
    return scripts


def session(path, meter, deadline, *, i, arm, answer=None):
    return q.solve(path, meter, deadline, i, arm, answer=answer, delay=0,
                   participants=participants, goal=goal, choice=worker.choice,
                   agent=q.control.client("ddb", assembly=arm))


def dry(root):
    root.mkdir(mode=0o700)
    answer = q.action("revise", source='(define plan (plan:attempt 2 (data:vector "tool" "late")))')
    for arm in ARMS:
        path = root/arm
        path.mkdir(mode=0o700)
        result = session(path, q.dry_meter(LIMIT), time.time()+300, i=2, arm=arm, answer=answer)
        save(path/"result.json", result)
        print(result, flush=True)
        require(result["verified"] == (arm == "checkpoint"), "Unexpected control outcome")


def order(i):
    return ARMS if i%2 == 0 else ARMS[::-1]


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry", type=Path)
    args.add_argument("--local-flash", type=Path)
    opts = parser.parse_args()
    worker.check()
    require(len(q.CASES) == len(worker.SIBLING) == 5, "Expected five repairs")
    if opts.dry:
        dry(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve(), run=session, order=order, limits=LIMIT)
