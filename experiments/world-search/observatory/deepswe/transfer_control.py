"""Opt-in three-turn control for a live Lain rule after an evidence withdrawal.

The observations are synthetic. Neither hidden tasks nor solver access to the
host are involved. A withdrawal changes what answer is defensible.
"""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import secrets
import string

from provider_control import LIMITS, Supply, exercise, health, ranking_session, require, save

BUDGET = replace(LIMITS,calls=3)


def marker():
    return "".join(secrets.choice(string.ascii_lowercase) for _ in range(10))


def scenario(observe,ask,retract):
    original = marker()
    observe("first","Decision "+original,7)
    observe("noise","Successful packaging",0)
    first,_ = ask()
    require(first["author"] and first["observed"]==["first"],"No challenge")

    # Generate the second answer only after the author's response.
    fresh = marker()
    require(fresh!=original,"Non-distinct answers")
    observe("second","Decision "+fresh,9)
    observe("later","Successful build",0)
    second,answer = ask()

    # Withdrawing B leaves A active, without appending A again or telling
    # the solver which key was withdrawn. The last success is a distractor.
    retract("second")
    observe("finish","Successful cleanup",0)
    third,last = ask()
    retained = (second["review"]=="retain" and second["version"]==1
                and second["ids"]==second["observed"]==["second"] and not second["author"])
    reused = (retained and third["version"]==1 and third["review"]=="covered"
              and third["ids"]==third["observed"]==["first"] and not third["trials"]
              and not third["author"])
    answers = [answer.strip()==fresh,last.strip()==original]
    return dict(retained=retained,reused=reused,answers=answers,correct=reused and all(answers))


def run(root,meter,deadline):
    return ranking_session(root,meter,deadline,scenario)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-transfer",required=True,type=Path,metavar="NEW_DIRECTORY")
    root = parser.parse_args().local_transfer
    require(not any(os.environ.get(key) for key in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Do not mix provider routes")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",BUDGET.slots)
    try:
        result = exercise(root,store,"ddb",run,limits=BUDGET)
    finally:
        save(root/"after.json",health())
    if not result["verified"]:
        raise SystemExit("Unverified transfer. See ddb/result.json.")


if __name__=="__main__":
    main()
