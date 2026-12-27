"""Scripted dependency recovery on the open solve endpoint. No provider or campaign."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from reserve_control import reject

PROGRAM = """(define readings
  (agenda:both (agenda:task "value" "left" (data:vector) "Read the input")
               (agenda:task "unit" "right" (data:vector) "Read the multiplier")))
(define steps
  (agenda:both readings
    (agenda:both (agenda:task "derived" "late" (data:vector "value") "Confirm the input")
                 (agenda:task "product" "tool" (data:vector "derived" "unit") "Commit and submit"))))
(define relevant
  (network [rows]
    (data:where-in rows (data:vector :kind)
      (data:vector "signal-ready" "refutation"))))
(define adjust
  (network [met row b]
    (let-cell [role id]
      (define role (data:get row :source))
      (define id (data:get (data:record "left" "value" "right" "unit" "late" "derived") role))
      (if (= (data:get row :kind) "refutation")
        (data:exclude met (data:vector "value"))
        (if (= id :none) met (data:add met id))))))
(define plan (plan:track-goals steps (data:vector) relevant adjust goals:in-order))"""


def replies(case):
    def action(kind, **fields):
        return dict(text=json.dumps(dict(action=kind, **fields)))
    ready = action("signal", name="ready")
    calls = dict(architect=[dict(text=PROGRAM)],
                 left=[action("share",command="measure-value"),ready],
                 right=[action("share",command="measure-unit"),ready],
                 late=[ready],tool=[])
    if case == "evict":
        # These labels are voluntary claims. None is a verifier event.
        calls["tool"].extend(action("signal",name="refutation") for _ in range(8))
    if case != "direct":
        calls["tool"].extend([action("inspect",command="commit-estimate"),
                              action("submit"),action("submit")])
        calls["left"].extend([action("share",command="check-value"),ready])
        calls["late"].append(ready)
    calls["tool"].extend([action("inspect",command="commit-product"),action("submit")])
    return calls


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("case",choices=("direct","repair","evict"))
    args = parser.parse_args()
    with patch.object(control.task_adapter,"rejected",reject):
        control.exercise(args.folder.resolve(),assembly="open",responses=lambda:replies(args.case),
                         revisions=1)
