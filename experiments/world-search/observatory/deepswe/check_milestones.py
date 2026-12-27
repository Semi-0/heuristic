"""Run one recorded planner edit through the ordinary JSON client boundary.

The trusted test interpreter uses a saved answer, fixed commands and no
provider. The actual plan is evaluated by the same isolated Lain worker.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

from audit_arrival import verify_repair
from audit_meter import read
from audit_worker import History, grants_and_leases, load
from answer_handoff import CASE, LIMIT, choice, goal, interpreter, options, q, require, save, worker
from concurrent_feedback import DIGEST
import pilot
import task_owner


OPEN = """(define spare (step:job "tool" "Try an independent candidate" 120000))
(define roster (data:vector (step:job "right" "Submit the first patch" 180000)
                            (step:standby spare)))
(define control
  (network [tasks rows b]
    (define bad (data:supersets rows (data:record :kind "refutation" :source "right")))
    ((data:pick (data:empty? bad) step:keep (step:pause "right")) tasks b)))
(define plan (plan:milestones roster (step:backup spare control) 60000 120000
  "Review current evidence. Revise to choose a different team or yield."))"""


def recorded_answer(archive):
    path = archive/"live"/"recovery"
    trace, = (path/"traces").glob("*/*.response.json.gz")
    response = read(trace)
    answer = response["response"]
    raw = json.loads(answer["text"])
    history = History(path)
    request = history.events[response["requestId"]]
    change, = [e for e in history.events.values() if e["role"]=="architect" and e["kind"]=="order"]
    require(request["purpose"] == "consult" and request["role"] == "architect"
            and answer["finish-reason"] == "stop" and not answer["truncated?"]
            and raw == dict(action="revise", source=change["source"])
            and change["decision"]["status"] == "scheduled"
            and sha256(raw["source"].encode()).hexdigest() == DIGEST,
            "Expected the original admitted Flash response")
    return dict(text=answer["text"])


def participants(i, arm, answer):
    commands = options(i)
    opening = q.action("start", workers={"right":commands["right"]}, source=OPEN)
    return dict(architect=[opening,answer], right=[q.action("submit")],
                late=[q.action("inspect+submit", command=commands["late"])])


def check(root, result, client):
    history = History(root)
    def get(kind, role=None):
        return [r for r in history.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    grants_and_leases(root,history,get,result,LIMIT)
    checks,jumps,winner,proof = verify_repair(root,CASE,get,result)
    opening,review = get("model_request","architect")
    first,change = get("order","architect")
    require(result["verified"] and result["revisions"]==2 and winner=="late" and len(jumps)==1
            and first["source"]==OPEN and sha256(change["source"].encode()).hexdigest()==DIGEST
            and history.owners[opening["id"]]==history.owners[review["id"]]
            and [e["role"] for e in get("model_request")]==["architect","right","architect","late"],
            "Unexpected plan or dispatch")
    orders=get("order")
    require(all(e["decision"]["status"]=="scheduled" and e["decision"]["observations"]["registers"]==1
                and (not e["source"] or e["library_sha256"]==sha256(client.library.encode()).hexdigest())
                for e in orders), "Invalid or unregistered policy")
    require(first["decision"]["brief"]["states"]==["active","idle"]
            and "measurements" not in change["decision"]["observations"]
            and [r["role"] for r in change["decision"]["issued"]]==["late"],
            "Predecessor state leaked into revision")
    previous = {}
    for e in orders:
        d=e["decision"]
        b=d["observations"]
        require(b.get("measurements",{})==({} if e.get("source") else previous),
                "Missing or unexpected saved policy state")
        columns={k:v for k,v in d.get("brief",{}).items() if k.startswith("save-")}
        width=max(map(len,columns.values()),default=0)
        previous={k:v+[0]*(width-len(v)) for k,v in columns.items()}
    for req in get("model_request")[1:]:
        messages=load(root/(req["id"]+".json"))
        head=json.loads(messages[2]["content"])
        role=req["role"]
        if role=="right":
            require("policy" not in head and head["policy_sha256"]==sha256(OPEN.encode()).hexdigest(),
                    "Worker received planning instructions")
            continue
        ref=jumps[0]["digest"]
        require(dict(role="user",content=history.memory.recall(role,ref)) in messages[3:],
                "Missing DDB evidence")
        if role=="architect":
            brief=head["experiment"]["brief"]
            require(head["policy"]==OPEN and brief["states"]==["paused","idle"]
                    and "different team" in brief["question"], "Wrong review")
        else:
            require(head["policy"]==change["source"], "Wrong worker program")
    return dict(result,providerCalls=0,source=DIGEST,proof=proof,orders=sum(e["elapsed"] for e in orders),
                samples=[dict(at=e["seconds"],issued=[r["role"] for r in e["decision"]["issued"]],
                              states=e["decision"].get("brief",{}).get("states")) for e in orders])


if __name__=="__main__":
    archive, root = map(Path,sys.argv[1:])
    worker.check()
    original = pilot.client("ddb",assembly="milestones")
    require(type(original) is task_owner.CLIENTS["ddb"], "Nonstandard client")
    agent = task_owner.CLIENTS["ddb"](**json.loads(json.dumps(vars(original))))
    require(pilot.settings(agent)==pilot.settings(original), "Profile lost in child")
    answer=recorded_answer(archive)
    root.mkdir(mode=0o700)
    with patch.object(q.control,"fixture_bridge",interpreter):
        result=q.solve(root,q.dry_meter(LIMIT),time.time()+300,CASE,"milestones",answer=answer,
                       delay=0,goal=goal,choice=choice,reporter=None,participants=participants,
                       transport="participant_transport.clj",agent=agent)
    save(root/"result.json",result)
    receipt=check(root,result,agent)
    save(root/"audit.json",receipt)
    print("PASS",receipt)
