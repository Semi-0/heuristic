"""Wrap the existing assignment plans with an optional Lain briefing."""
import argparse
import os
from pathlib import Path

import agenda_control as control
import goal_tree_control as goal
from source_control import SOURCES


def decorate(plan, describe):
    # The fixtures each define a complete plan. Bind that expression under
    # a local test name so it can also serve as input to another combinator.
    assert plan.count("(define plan ") == 1
    return plan.replace("(define plan ", "(define underlying ") + f"""
(define plan (plan:brief {describe} underlying))"""


PLANS = {
    "direct": SOURCES["direct"],
    "brief": decorate(SOURCES["direct"], """(network [rows b]
      (data:record :reported (reports rows b) :turn (data:get b :turn)))"""),
    "search": decorate(SOURCES["search"], """(network [rows b]
      (data:record :reported (reports rows b) :turn (data:get b :turn)
        :assignments-tried (data:vector (data:get baseline :tells) (data:get alternative :tells))
        :changed-order promote :readers readers :writer writer-name))"""),
}


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("case", choices=PLANS)
    args = parser.parse_args()
    source = PLANS[args.case]
    control.exercise(args.folder.resolve(), assembly="open", responses=lambda:goal.replies(source), revisions=1)
    print(goal.verify(args.folder, source)[1])
