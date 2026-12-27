"""Offline test of an author-provided team function and the existing public verifier."""
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import agenda_control as control
from open_control import GOAL, Probes, create, reject

# Same text for all three inputs. Rows can change the priorities while
# the first peer is still working. A label can't stand in for rejection.
AUTHOR = """(define failed (plan:seen (data:record :kind "refutation" :source "left")))
(define duplicate (plan:seen (data:record :kind "pruned" :source "right")))
(define first-pair (plan:always (data:vector "late" "left")))
(define retry-other (plan:always (data:vector "right")))
(define independent (plan:always (data:vector "tool")))
(define rank (plan:when duplicate independent (plan:when failed retry-other first-pair)))
(define plan (plan:select rank))"""

CASES = {"fresh": (), "one": ("left",), "both": ("left", "right")}


def responses():
    def reply(action, **fields):
        return dict(text=json.dumps(dict(action=action, **fields)))
    delivery = [reply("inspect", command="commit-product"), reply("submit")]
    return dict(architect=[dict(text=AUTHOR)],
                late=[dict(reply("yield"), wait="verified")],
                left=[dict(reply("signal", name="refutation"), wait="late-started"), *delivery],
                right=delivery, tool=delivery)


def run(folder, case):
    with patch.object(control, "GOAL", GOAL), patch.object(control.task_adapter, "rejected", reject):
        control.exercise(folder, assembly="open", responses=responses, workspaces=Probes,
                         create=lambda root: create(root, CASES[case]), revisions=1)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.folder.resolve(), args.case)
