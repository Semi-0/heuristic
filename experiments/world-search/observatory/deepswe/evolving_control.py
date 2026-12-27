"""An open author can replace a task graph inside its existing continuation."""
import argparse
import os
from pathlib import Path
from unittest.mock import patch

import agenda_control as control
from reserve_control import reject
import tracked_control as tracked

PROGRAM = """(define unit
  (agenda:task "unit" "right" (data:vector) "Read the multiplier"))
(define original
  (agenda:both
    (agenda:both (agenda:task "value" "left" (data:vector) "Read the input") unit)
    (agenda:both (agenda:task "derived" "late" (data:vector "value") "Confirm the input")
                 (agenda:task "product" "tool" (data:vector "derived" "unit") "Commit and submit"))))
;; The author chooses a new path after rejection. A direct measurement
;; replaces the old reading and confirmation. The unit keeps its support.
(define alternative
  (agenda:both unit
    (agenda:both (agenda:task "value" "left" (data:vector) "Recheck the input directly")
                 (agenda:task "product" "tool" (data:vector "value" "unit") "Commit and submit"))))
(define relevant
  (network [rows]
    (data:where-in rows (data:vector :kind)
      (data:vector "signal-ready" "refutation"))))
(define revise
  (network [tasks met row b]
    (let-cell [id]
      (define id (data:get (data:record "left" "value" "right" "unit" "late" "derived")
                           (data:get row :source)))
      (if (= (data:get row :kind) "refutation")
        (data:record :tasks alternative)
        (data:record :reported (if (= id :none) met (data:add met id)))))))
(define plan (plan:evolve-goals original (data:vector) relevant revise goals:in-order))"""


def replies(case):
    turns = tracked.replies(case)
    turns["architect"] = [dict(text=PROGRAM)]
    if case != "direct":
        # No second confirmation is requested on the replacement path.
        turns["late"] = turns["late"][:1]
    return turns


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=("direct", "repair", "evict"))
    args = parser.parse_args()
    with patch.object(control.task_adapter, "rejected", reject):
        control.exercise(args.folder.resolve(), assembly="open", responses=lambda: replies(args.case),
                         revisions=1)
