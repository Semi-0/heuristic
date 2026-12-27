"""Local comparison with one refuted patch and a rolling public timeline."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from open_control import GOAL, Probes, create, reject

# Both policies start with the same network and use the same test. A
# private Lain closure holds the next preference, never a lease or proof.
COMMON = """(define failures (network [rows]
  (allocation:among rows (data:concat
    (data:supersets rows (data:record :source "left" :kind "refutation"))
    (data:supersets rows (data:record :source "left" :kind "pruned"))))))
(define original (network [b] (data:vector "left")))
(define alternative (network [b] (data:vector "right")))
(define revise-order (network [prior batch b]
  (data:get (data:record true prior false alternative) (data:empty? batch))))
(define read-order (network [rule b] (rule b)))
"""
POLICIES = {
    "scan": COMMON + "(define plan (plan:scan-by failures original revise-order read-order))",
    "window": COMMON + """(define plan (plan:select (network [rows b]
  (read-order (revise-order original (failures rows) b) b))))""",
}


def responses(mode, count):
    def action(kind, **args):
        return dict(text=json.dumps(dict(action=kind, **args)))

    delivery = [action("inspect", command="commit-product"), action("submit")]
    # Fill the window with public labels. Even the label 'refutation'
    # cannot act as a genuine contradiction.
    filler = [action("signal", name="refutation") for _ in range(count)]
    return dict(architect=[dict(text=POLICIES[mode])], left=delivery+[action("submit")],
                right=filler+delivery)


def run(folder, mode, count):
    with patch.object(control, "GOAL", GOAL), patch.object(control.task_adapter, "rejected", reject):
        control.exercise(folder, assembly="open", responses=lambda:responses(mode, count),
                         workspaces=Probes, create=lambda root:create(root, ("left",)), revisions=1)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("mode", choices=POLICIES)
    parser.add_argument("count", type=int, choices=(7, 8))
    args = parser.parse_args()
    run(args.folder.resolve(), args.mode, args.count)
