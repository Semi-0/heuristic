"""Check recorded private inputs, prompt roles and graph links without model calls."""
import json
from pathlib import Path
import sys
from unittest.mock import Mock

from dialogue import Dialogue
from dispatch_flash import PROFILE as prior_profile
from observe_pilot import project
from portfolio_ports import bind
from question_flash import CASE, PROFILE, goal, pilot, require
from supervision_trace import snapshot


def check(path):
    events = [json.loads(s) for s in (path/"events.jsonl").read_text().splitlines()]
    agent = pilot.client("ddb",assembly=PROFILE)
    old = pilot.client("ddb",assembly=prior_profile)
    require(agent.library == old.library and agent.initial == old.initial
            and agent.assembly["program"] == old.assembly["program"]
            and "inspect+submit" not in goal(CASE), "Changed strategy or mixed roles")

    def end(op, **payload):
        return payload["call"]["turn"]

    send = bind(end,agent.assembly)
    saved = bind(end,old.assembly)
    roles = []
    for req in events:
        if req["kind"]!="model_request" or req["purpose"]=="author":
            continue
        msgs = json.loads((path/(req["id"]+".json")).read_text())
        header = json.loads(msgs[2]["content"])
        role = req["role"]
        roles.append(role)
        def apply(turn, port=send):
            return port("start",lease=req["lease"],call={"turn":turn})
        initial = dict(protocol=msgs[0]["content"],updates=[msgs[2]],after=[])
        out = apply(initial)
        require(apply(out)==out and apply(initial,saved)==initial,"Non-idempotent or old profile changed")
        if role=="architect":
            question = header["experiment"]["brief"]["question"]
            last, = out["after"]
            require(last["role"]=="user" and last["content"].endswith(question) and
                    "signal, yield or revise" in last["content"] and
                    "inspect+submit" not in last["content"] and out["updates"]==initial["updates"],
                    "Changed header or missing review question")
            hidden = dict(header["experiment"]["brief"], **{"plan-readers":["late"]})
            masked = dict(header,experiment=dict(header["experiment"],brief=hidden))
            unlisted = apply(dict(initial,updates=[dict(role="user",content=json.dumps(masked))]))
            require(not unlisted["after"] and question not in str(unlisted["updates"]),
                    "Private question sent to an unlisted reader")
        else:
            require(out==initial and "question" not in header["experiment"]["brief"]
                    and "plan_reference" not in header,"Worker context changed")
    require(roles==["architect","late","architect"],"Unexpected saved route")

    # The receipt is private. A missing, mislabeled, shared or duplicated
    # record cannot become an alternative source of authorization.
    idx, = [i for i,e in enumerate(events) if e.get("category")=="dispatch"]
    prefix = [{k:v for k,v in e.items() if k!="usage"} for e in events[:idx]]
    receipt = events[idx]
    direct = events[idx+1]
    require(direct["kind"]=="direct","Missing selection")
    plain = project(prefix+[direct],0)
    require(plain[-1]["k"]=="direct" and "dispatchRef" not in plain[-1],"Legacy start changed")
    history = project(prefix+[dict(receipt,secret="do not publish"),direct],0)
    require(history[-1]["dispatchRef"] == len(history)-2 and "do not publish" not in str(history)
            and snapshot(path)[:len(history)]==history,"Private data or inconsistent growing prefix")
    for extra in ([dict(receipt,category="diagnostic")],
                  [dict(receipt,readers=["architect","late"])],
                  [receipt,dict(receipt,ref="another")]):
        try:
            project(prefix+extra+[direct],0)
        except ValueError:
            continue
        raise AssertionError("Untrusted opening antecedent")

    # An invalid review cannot run a shell. Its diagnostic must agree
    # with whether the current policy is accepting a signal.
    for asked in (True,False):
        solve = Mock(memory=None,revisions=0)
        d = Dialogue(solve,Mock(),Mock(),Mock(),base=None,initialize=None,start=None,
                     check=None,feedback=None,authorize=lambda *_:False)
        d.split(dict(roles=["late"],reconsider=True,timeline=True),None)
        d.review_basis["architect"] = (0,asked)
        d.replies["architect"] = {"text":json.dumps(dict(action="inspect+submit",command="coral")),
                                  "truncated?":False}
        require(d.intent("architect",dict(choices=["yield","signal","revise","invalid"]))=="invalid"
                and not d.commands and ("signal" in solve.remember.call_args.args[3]) == asked,
                "Invalid review escaped or got an incorrect diagnostic")
    print("PASS both planner contexts, worker isolation, old profile, duplicate delivery,")
    print("     redacted prefix, three invalid histories and two diagnostic menus")


if __name__=="__main__":
    check(Path(sys.argv[1]))
