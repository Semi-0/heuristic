"""Check the real client and transport with the earlier Flash decision held fixed."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

from check_milestones import (CASE, DIGEST, History, LIMIT, OPEN, choice, goal,
                              grants_and_leases, interpreter, load, participants,
                              pilot, q, recorded_answer, require, save, task_owner,
                              verify_repair, worker)


def audit(root, client):
    result = load(root/"result.json")
    history = History(root)

    def get(kind, role=None):
        return [r for r in history.events.values()
                if r["kind"] == kind and (role is None or r["role"] == role)]

    grants_and_leases(root, history, get, result, LIMIT)
    checks, jumps, winner, proof = verify_repair(root, CASE, get, result)
    first, change = get("order", "architect")
    opening, review = get("model_request", "architect")
    late, = get("model_request", "late")
    jump, = jumps
    require(result["verified"] and result["revisions"] == 2 and winner == "late"
            and first["source"] == OPEN and sha256(change["source"].encode()).hexdigest() == DIGEST
            and history.owners[opening["id"]] == history.owners[review["id"]]
            and [r["role"] for r in get("model_request")] == ["architect","right","architect","late"],
            "Unexpected plan or dispatch")
    previous = {}
    for entry in get("order"):
        decision = entry["decision"]
        board = decision["observations"]
        require(decision["status"] == "scheduled" and board["registers"] == 1
                and board.get("measurements", {}) == ({} if entry["source"] else previous)
                and (not entry["source"] or
                     entry["library_sha256"] == sha256(client.library.encode()).hexdigest()),
                "Unexpected observation history")
        columns = {k:v for k,v in decision.get("brief",{}).items() if k.startswith("save-")}
        width = max(map(len, columns.values()), default=0)
        previous = {k:v + [0]*(width-len(v)) for k,v in columns.items()}
    for req in (review, late):
        messages = load(root/(req["id"]+".json"))
        head = json.loads(messages[2]["content"])
        require(dict(role="user",content=history.memory.recall(req["role"], jump["digest"])) in messages[3:],
                "Missing refutation in next turn")
        brief = head["experiment"]["brief"]
        if req is review:
            require(head["policy"] == OPEN and brief["states"] == ["paused","idle"]
                    and "different team" in brief["question"], "Native supervision lost")
        else:
            require("policy" not in head and head["policy_sha256"] == DIGEST
                    and "question" not in brief and brief["states"] == ["idle","idle","idle","active"],
                    "New assignment lost its supervisor or inherited the old team")
    d = change["decision"]
    clock = d["observations"]["clock"]
    due = clock["elapsed-ms"] + min(clock["remaining-ms"], 900000)
    require(d["brief"]["save-due-ms"] == [0,0,0,due] and d["from-sample"] and d["alarm"]
            and d["wake-ms"] == 60000 and [r["role"] for r in d["issued"]] == ["late"],
            "Missing bounded review on the replacement")
    contexts = {e["role"]:e["seconds"] for e in get("context")}
    return dict(result, proof=proof, providerCalls=0, source=DIGEST,
                plannerDelay=contexts["architect"]-jump["seconds"],
                workerDelay=contexts["late"]-jump["seconds"], due=due,
                sampled=clock["elapsed-ms"], review=d["wake-ms"],
                orders=sum(r["elapsed"] for r in get("order")))


if __name__=="__main__":
    archive, root = map(Path, sys.argv[1:])
    worker.check()
    original = pilot.client("ddb", assembly="guarded")
    require(type(original) is task_owner.CLIENTS["ddb"], "Nonstandard client")
    agent = task_owner.CLIENTS["ddb"](**json.loads(json.dumps(vars(original))))
    require(pilot.settings(agent)==pilot.settings(original), "Profile lost in child")
    answer = recorded_answer(archive)
    root.mkdir(mode=0o700)
    with patch.object(q.control,"fixture_bridge",interpreter):
        result=q.solve(root,q.dry_meter(LIMIT),time.time()+300,CASE,"guarded",answer=answer,
                       delay=0,goal=goal,choice=choice,reporter=None,participants=participants,
                       transport="participant_transport.clj",agent=agent)
    save(root/"result.json",result)
    receipt=audit(root,agent)
    save(root/"audit.json",receipt)
    print("PASS",receipt)
