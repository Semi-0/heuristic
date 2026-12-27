"""Check the staged binding and replay the recorded request shape before launch."""
import json
from pathlib import Path
import sys
from consult_planner import CASE, PROFILE, client, goal, participants, require
from dispatch_scope import project
from portfolio_source import installed
from portfolio_ports import bind


def check(root):
    agent = client()
    guide = agent.assembly["review"]
    require("review" not in installed("monitored")["assembly"], "Reference in earlier profile")
    calls = participants(CASE, PROFILE, None)
    require([(r, i) for r, seq in calls.items() for i, s in enumerate(seq) if s == {"live":True}]
            == [("architect", 1)] and "inspect+submit" not in goal(CASE), "Mixed instructions")
    history = list(map(json.loads, (root/"events.jsonl").read_text().splitlines()))
    def send(op, **payload):
        return json.loads(payload["call"]["turn"]["updates"][0]["content"])
    bound = bind(send, agent.assembly)
    roles = []
    for req in history:
        if req["kind"] != "model_request" or req["purpose"] == "author":
            continue
        msgs = json.loads((root/(req["id"]+".json")).read_text())
        header = json.loads(msgs[2]["content"])
        role = req["role"]
        roles.append(role)
        def apply(h):
            return bound("start", lease=req["lease"], call={"turn": {
                "protocol":msgs[0]["content"], "updates":[dict(role="user",content=json.dumps(h))]}})
        result = apply(header)
        require(apply(result)==result, "Projection was not idempotent")
        if role=="architect":
            require(result == dict(header,plan_reference=guide)
                    and project(role,header)==header, "Wrong projection")
            wrong = dict(result,worker="right",purpose="worker")
            worker = project("right",wrong,reference=guide)
            require("plan_reference" not in worker and "policy" not in worker
                    and "question" not in worker["experiment"]["brief"], "Planner leak")
        else:
            require(result==header and "plan_reference" not in result, "Worker change")
    require(roles==["right","architect","late"], "Wrong archive")
    print("PASS isolated review reference, unchanged worker views, role checks and one live grant")


if __name__=="__main__":
    check(Path(sys.argv[1]))
