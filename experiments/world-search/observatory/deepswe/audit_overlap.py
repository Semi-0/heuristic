"""Reconcile the archived planner decision against the new clock and ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit_arrival import verify_repair
from audit_worker import History, grants_and_leases, load
from check_overlap import ARM, CASE, LIMIT, client, recorded, require, scripts, source


def audit(prior, path):
    text, wait_ms = recorded(prior)
    agent = client()
    result = load(path/"result.json")
    require(result["arm"] == ARM and result["case"] == CASE+1 and
            load(path/"replies.json") == scripts(CASE, ARM, text)
            and load(path/"control.json") == dict(delayMs=wait_ms, grants=LIMIT.calls, slots=LIMIT.slots)
            and (path/"reply-ready").exists()
            and not list((path/"model-traces").glob("*/*.request.json.gz")),
            "Different fixture, missing simulated delivery or unexpected provider call")
    history = History(path)
    def get(kind, role=None):
        return [r for r in history.events.values()
                if r["kind"] == kind and (role is None or r["role"] == role)]

    grants_and_leases(path, history, get, result, LIMIT)
    checks, jumps, winner, proof = verify_repair(path, CASE, get, result)
    orders = get("order")
    opening, req, *_ = get("model_request","architect")
    require(orders[0]["source"] == agent.initial and orders[1]["source"] == source()
            and all(o["library_sha256"] == sha256(agent.library.encode()).hexdigest()
                    for o in orders if o.get("source")) and
            history.owners[req["id"]] == history.owners[opening["id"]],
            "Mismatched planner or installed program")
    def grant(request):
        row, = [o for o in orders if any(g["request"] == request["lease"]
                                        for g in o["decision"].get("issued",[]))]
        return row
    def delivery(request, jump):
        ctx, = [r for r in get("context") if r["request"] == request["id"]]
        messages = load(path/(request["id"]+".json"))
        expected = history.memory.recall(request["role"],jump["digest"])
        require(dict(role="user",content=expected) in messages[3:]
                and jump["digest"] in ctx["projection"]["ids"], "Missing refutation")
        return ctx["seconds"]
    first = grant(req)["decision"]
    observed = delivery(req, jumps[0])
    clock = first["observations"]["clock"]["elapsed-ms"]
    until = first["brief"]["planner-until-ms"]
    require(req["purpose"] == "consult" and first["brief"]["states"] == ["paused","idle"]
            and first["alarm"] and first["from-sample"] and first["wake-ms"]==120000
            and until-clock == 240000, "The review clocks were not split")
    timer = get("timer")[0]
    tool = grant(get("model_request","tool")[0])
    d = tool["decision"]
    require(timer["delay"] == 120000 and timer["turn"] == first["observations"]["turn"]
            and clock+120000 <= timer["seconds"]*1000 <= d["observations"]["clock"]["elapsed-ms"]+2
            and "architect" in d["observations"]["roster"]["running"]
            and set(d["offer"]["team"]) == {"architect","tool"}
            and d["brief"]["planner-until-ms"] == until and d["brief"]["states"] == ["paused","active"]
            and d["brief"]["save-due-ms"][0] == first["brief"]["save-due-ms"][0]
            and d["brief"]["save-due-ms"][1] == d["observations"]["clock"]["elapsed-ms"]+120000
            and all(req["lease"] not in o["decision"].get("cancel",[]) for o in orders),
            "The standby did not preserve the pending planner and worker deadlines")
    end, = [e for e in get("model_reply","architect") if e["request"]==req["id"]]
    require(end["lease"] == req["lease"] and end["seconds"]-observed >= wait_ms/1000-.005
            and end["seconds"]*1000 < until and tool["seconds"] < end["seconds"],
            "Expected a delayed but timely consultation")
    revised = grant(get("model_request","late")[0])
    chosen = revised["decision"]
    require(revised["source"] == json.loads(text)["source"] and revised["role"] == "architect"
            and revised["seconds"] > end["seconds"] and chosen["status"]=="scheduled"
            and chosen["offer"]["credits"] == ["late"] and chosen["alarm"]
            and chosen["brief"]["save-due-ms"][3] == chosen["observations"]["clock"]["elapsed-ms"]+900000,
            "The actual review did not select the supervised replacement")
    replacement = delivery(get("model_request","late")[0],jumps[0])
    require(result["verified"] and winner == "late" and proof > replacement,
            "Expected an independently verified repair")
    return dict(result, proof=proof, winner=winner, replyAfter=wait_ms/1000, planner=observed,
                jumps=[(j["role"],j["seconds"]) for j in jumps], reviewBase=clock/1000,
                checkpoint=timer["seconds"], standby=tool["seconds"], until=until/1000,
                reply=end["seconds"], revision=revised["seconds"], worker=replacement,
                providerCalls=0, orders=sum(o["elapsed"] for o in orders),
                checks=[(c["role"],c["passed"]) for c in checks])


if __name__=="__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])), indent=2))
