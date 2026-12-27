"""Check one existing repair under author-selected review delays. No provider."""
import argparse
import os
from pathlib import Path
import time

from checkpoint_flash import LIMIT, goal, options, q, require, save, worker

# The first two candidates fail. A third, independent candidate passes.
CASE = 2
DELAYS = {"fast":45000, "slow":16000, "immediate":0}
SOURCE = """(define failed (plan:seen (data:record :kind "refutation")))
(define plan (plan:review-after failed (plan:always DELAY) 300000
  (plan:attempt 1 (data:vector "right" "tool" "late"))))"""


def program(case):
    return SOURCE.replace("DELAY", str(DELAYS[case]))


def scripts(i, case, answer):
    commands = options(i)
    opening = q.action("start", workers={"right":commands["right"]}, source=program(case))
    # A slow worker reports only after a real consultation request. Hold the
    # reviewer until proof so no elapsed-time estimate can fake concurrent work.
    submit = q.action("inspect+submit", command=commands["late"])
    if case == "slow":
        submit = dict(submit, wait="reviewing")
    return dict(architect=[opening,dict(q.action("yield"),wait="verified")],
                right=[q.action("submit")],
                tool=[q.action("inspect+submit",command=commands["tool"])], late=[submit])


class Record(q.control.Record):
    def event(self, role, kind, **fields):
        uid = super().event(role, kind, **fields)
        if role == "architect" and kind == "model_request" and fields["purpose"] == "consult":
            (self.path/"reviewing").touch()
        return uid


def run(path, case):
    path.mkdir(mode=0o700,parents=True)
    result = q.solve(path, q.dry_meter(LIMIT), time.time()+130, CASE, case,
                     participants=scripts, delay=0, record=Record, choice=worker.choice, goal=goal,
                     agent=q.control.client("ddb", assembly="grace"), transport="agenda_transport.clj")
    save(path/"result.json", result)
    print(result,flush=True)
    require(result["verified"] and result["revisions"] == 1, "Missing proof or wrong source")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=DELAYS, nargs="+")
    args = parser.parse_args()
    worker.check()
    for case in args.case:
        run(args.root.resolve()/case, case)
