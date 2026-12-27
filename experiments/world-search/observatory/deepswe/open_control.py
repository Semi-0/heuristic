"""Vary only the scripted replies. The agent interface and verifier stay fixed."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from agenda_control import git, repository
from incremental_control import Probes
from reserve_control import reject

GOAL = """Commit the product of the input and unit to result.txt.
Every workspace has a private copy. The public verifier checks the product."""
DIRECT = """(define plan (plan:team (data:vector "left")))"""
ROSTER = """(define plan (plan:select (network [rows b] (portfolio:authors b))))"""
ROUTE = """;; Left can hand off by sending violet. Otherwise continue working.
(define local (plan:dispatch (data:vector "left")))
(define transfer (network [rows board]
  (define tags (data:supersets rows (data:record :source "left" :kind "signal-violet")))
  (if (data:empty? tags) :stay (plan:team (data:vector "tool")))))
(define plan (plan:route local transfer))"""
REVISED = """;; Work on the available independent copy.
(define plan (plan:team (data:vector "right")))"""
COMPOSE = """;; Right can request a peer. Both remain eligible for direct work.
(define request (plan:seen (data:record :kind "signal-assist" :source "right")))
(define help (plan:team (data:vector "late" "tool")))
(define choose (plan:when request (plan:always help) (plan:always :stay)))
(define plan (plan:route (plan:dispatch (data:vector "right")) choose))"""
RECOVER = """;; Try another input on public rejection, then a different source on duplication.
(define changed (plan:seen (data:record :kind "refutation" :source "left")))
(define repeated (plan:seen (data:record :kind "pruned" :source "right")))
(define continue (plan:always :stay))
(define independent (plan:team (data:vector "tool")))
(define next (plan:route (plan:dispatch (data:vector "right"))
               (plan:when repeated (plan:always independent) continue)))
(define plan (plan:route (plan:dispatch (data:vector "left"))
               (plan:when changed (plan:always next) continue)))"""
CASES = ("direct", "yield", "signal", "other", "revise", "compose", "recover")


def responses(case):
    def action(kind, **args):
        return dict(text=json.dumps(dict(action=kind, **args)))
    submit = [action("inspect", command="commit-product"), action("submit")]
    script = dict(architect=[dict(text=DIRECT if case=="direct" else ROUTE)])
    if case == "direct":
        script["left"] = submit
    elif case == "roster":
        script = dict(architect=[dict(text=ROSTER)],
                      left=[dict(submit[0], wait="late-started"), submit[1]])
        for role in ("right","tool","late"):
            script[role] = [dict(action("yield"), wait="verified")]
    elif case == "yield":
        script["left"] = [action("yield"), *submit]
    elif case == "signal":
        script["left"] = [action("signal", name="violet")]
        script["tool"] = submit
    elif case == "other":
        script["left"] = [action("signal", name="refutation"), *submit]
    elif case == "revise":
        script["left"] = [action("revise", source=REVISED)]
        script["right"] = submit
    elif case == "compose":
        script["left"] = [action("revise", source=COMPOSE)]
        script["right"] = [action("signal", name="assist")]
        script["late"] = [dict(action("yield"), wait="verified")]
        script["tool"] = [dict(submit[0], wait="late-started"), submit[1]]
    elif case == "recover":
        script = dict(architect=[dict(text=RECOVER)], left=submit, right=submit, tool=submit)
    else:
        raise ValueError(case)
    return script


def create(folder, stale=()):
    repository(folder)
    (folder/"inputs").mkdir()
    for role in ("left", "right", "tool", "late"):
        (folder/"inputs"/role).write_bytes(b"5\n" if role in stale else (folder/"value").read_bytes())
    git(folder, "add", "inputs")
    git(folder, "commit", "-qm", "cached inputs")
    return git(folder, "rev-parse", "HEAD").decode().strip()


def run(path, case):
    stale = ("left","right") if case=="recover" else ()
    with patch.object(control, "GOAL", GOAL), patch.object(control.task_adapter, "rejected", reject):
        control.exercise(path, assembly=None, responses=lambda:responses(case),
                         workspaces=Probes, create=lambda root:create(root,stale),
                         revisions=1+int(case in ("revise","compose")))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=(*CASES, "roster"))
    args = parser.parse_args()
    run(args.folder.resolve(), args.case)
