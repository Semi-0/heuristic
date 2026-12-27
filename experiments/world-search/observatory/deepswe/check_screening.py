"""Alternate arrival and exhaustion checks in the isolated Lain worker. No Docker or generation."""
import json
import os
from pathlib import Path
import sys

from check_promotion import Journal, cursor, library, observations, require


def exercise(path):
    path.mkdir(mode=0o700)
    roles = ["left","right","tool","late"]
    with cursor(Journal(path),roles,("127.0.0.1",1)) as delayed:
        def check(policy,effect,target=None,**obs):
            plan = policy.sample(observations(roles,**obs))
            require((plan["effect"],plan.get("id"))==(effect,target),"Unexpected continuation")
            print(json.dumps(plan),flush=True)
            return plan
        check(delayed,"split")
        check(delayed,"check","right",done=["right"],running=["late"])
        check(delayed,"await",done=["right"],running=["late"],passed=False)
        check(delayed,"check","late",done=["right","late"])
        retain = check(delayed,"retain","late",done=["right","late"],passed=True)
        require(retain["release"]==roles[:3],"Released the selected candidate")
        check(delayed,"promote","late",done=["right","late"])
        require(delayed.finished,"Expected terminal publication")

        # New declaration in the same interpreter. No rejected identity
        # can escape into another search. Keep both rejected fixes visible.
        refused = delayed.session.policy(library())
        check(refused,"split")
        check(refused,"check","right",done=["right","left"])
        check(refused,"check","left",done=["right","left"],passed=False)
        check(refused,"exhausted",done=["right","left"],passed=False)
        require(refused.finished,"Expected terminal exhaustion")
        try:
            refused.sample(observations(roles,["late"]))
        except ValueError as exc:
            require(str(exc)=="Closed policy cursor","Unexpected error")
        else:
            raise AssertionError("Resumed an exhausted search")


if __name__=="__main__":
    os.umask(0o077)
    exercise(Path(sys.argv[1]).resolve())
