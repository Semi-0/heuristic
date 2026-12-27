"""One scripted reader with the same conditional replies across four local repairs."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from incremental_control import Probes
from open_control import COMPOSE, DIRECT, GOAL, create

NOTE = "Input is 6. The independent copy can commit the product. Δ"
CASES = {"plain": "Public label only", "addressed": "Note to the solver",
         "other": "Note to a different worker", "revised": "New plan, same delivery"}


def action(kind, **fields):
    return dict(text=json.dumps(dict(action=kind, **fields)))


def observed(worker, command, stdout):
    return dict(worker=worker, command=command, exit=0, stdout=stdout, stderr="")


def message():
    return dict(worker="right", label="assist", unverified_message=NOTE)


def responses(case):
    if case not in CASES:
        raise ValueError(case)
    extra = {} if case=="plain" else dict(to=["late" if case=="other" else "tool"], message=NOTE)
    probe = action("inspect", command="probe")
    commit = action("inspect", command="commit-product")
    publish = action("signal", name="assist", **extra)
    # No filesystem access by the scripted reader. A tool response or an
    # addressed claim can make a repeated read unnecessary. Check either result.
    read = dict(cases=[
        dict(action("submit"), observed=observed("tool","commit-product","committed=42")),
        dict(commit, observed=observed("tool","probe","value=6\n")),
        dict(commit, observed=message()),
        probe,
    ])
    script = dict(architect=[dict(text=COMPOSE)], right=[probe,dict(cases=[
        dict(publish, observed=observed("right","probe","value=6\n"))])],
        late=[dict(action("yield"), wait="verified")], tool=[dict(read, wait="late-started"),read,read])
    if case=="revised":
        script.update(architect=[dict(text=DIRECT)],left=[action("revise",source=COMPOSE)])
    return script


def run(folder,case):
    with patch.object(control,"GOAL",GOAL):
        control.exercise(folder,assembly=None,responses=lambda:responses(case),workspaces=Probes,
                         create=create,revisions=1+int(case=="revised"))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(),args.case)
