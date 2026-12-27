"""Challenge the live reviewer with a real failed check. No held receipts.

The opening and first submission are fixed. Every later grant is live.
Only the Lain policy can select new grants or change the search.
"""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
from unittest.mock import patch

from meter import ObjectLimits
from question_flash import CASE, LIMIT, choice, interpreter, options, pilot, q, require, task_owner, worker
from review_portfolio import Review


def goal(i):
    title, tests, candidates = q.CASES[i]
    commands = "\n".join(f"{r} can use {op} to commit return {candidates[q.NAMES.index(op)][0]}"
                         for r,op in options(i).items())
    return (f"Repair solve(x) for {title}. Find a verified patch quickly. Four slots. "
            "Each worker has its own checkout. Only the operations below exist. A successful "
            "operation has committed the expression. The worker can submit an existing "
            "commit for verification. Left has no candidate. Each candidate is fixed. "
            "The opening and first submission are supplied. Flash handles all further "
            "planner and worker turns. The verifier checks every example.\n"+commands+"\n"+q.note(tests))


def participants(i, arm, answer):
    result={r:[dict(live=True) for _ in range(LIMIT.calls)] for r in ("architect","left",*options(i))}
    result["architect"][0]=answer
    result["right"][0]=q.action("submit")
    return result


def session(path,meter,deadline,*,answer,agent):
    with patch.object(q.control,"fixture_bridge",interpreter):
        return q.solve(path,meter,deadline,CASE,agent.assembly["name"],answer=answer,delay=0,
                       participants=participants,goal=goal,choice=choice,reporter=None,
                       transport="participant_transport.clj",agent=agent)


class Challenge(Review):
    delay=0
    fixed_first=True
    opening=("right",options(CASE)["right"])
    goal=staticmethod(goal)
    participants=staticmethod(participants)
    session=staticmethod(session)

    def prepare(self,prior):
        worker.check()
        recorded=json.loads((prior/"replies.json").read_text())
        first=json.loads(recorded["architect"][0]["text"])
        first.pop("source")  # Discard the previous fixture's fallback policy.
        answer=q.action("start",workers=dict([self.opening]))
        require(first==json.loads(answer["text"]) and recorded["right"][0]==q.action("submit"),
                "Opening inputs differ")
        original=pilot.client("ddb",assembly=self.PROFILE)
        agent=task_owner.CLIENTS["ddb"](**json.loads(json.dumps(vars(original))))
        require(self.settings(original)==self.settings(agent),"Wrong client after restore")
        scripts=self.participants(CASE,self.PROFILE,answer)
        fixed={(r,j) for r,seq in scripts.items() for j,reply in enumerate(seq) if reply!=dict(live=True)}
        require(fixed=={("architect",0),("right",0)} and
                all(choice(CASE,r,op)==q.NAMES.index(op) and choice(CASE,r,"bad") is None
                    for r,op in options(CASE).items()),"Unexpected fixture capability")
        return answer,agent

    @staticmethod
    def first_review(path,history,agent,control):
        from refutation_receipts import review
        return review(path,history,agent,control)


def control():
    return Challenge("refutation",ObjectLimits(**asdict(LIMIT),minimum_output=256))


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior",type=Path)
    parser.add_argument("--local-flash",type=Path,required=True)
    args=parser.parse_args()
    control().local(args.prior.resolve(),args.local_flash.resolve())
