"""Check the direct author's policy, leases, evidence and proof from fixed local sessions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_arrival import verify_repair
from audit_worker import History, grants_and_leases, load, regression_notice
from grace_control import CASE, DELAYS, LIMIT, goal, options, program, q, require, scripts
from journal_replay import trace


def audit(path, case, *, library=None):
    history = History(path)
    def get(kind, role=None):
        return [r for r in history.events.values() if r["kind"] == kind
                and (role is None or r["role"] == role)]
    result = load(path/"result.json")
    grants_and_leases(path, history, get, result, LIMIT)
    ddb = q.control.client("ddb", assembly="grace")
    if library is None:
        library = ddb.library
    direct, = get("direct")
    planner, *reviews = get("model_request", "architect")
    declaration, = get("order", "architect")
    orders = get("order")
    groups = [[x["role"] for x in e["decision"]["issued"]] for e in orders if e["decision"]["issued"]]
    expected = [["architect"], ["right"], ["tool"], ["late"]]
    if case == "slow":
        expected.append(["architect"])
    if case == "immediate":
        expected[2].append("architect")
    require(result["arm"] == case and result["case"] == CASE+1 and result["delay"] == 0
            and load(path/"replies.json") == scripts(CASE,case,None)
            and load(path/(planner["id"]+".json"))[0]["content"].startswith(ddb.author+"\n\n")
            and orders[0]["source"] == ddb.initial and direct["workers"] == ["right"]
            and direct["proposal"] and declaration["source"] == program(case)
            and all(o["library_sha256"] == sha256(library.encode()).hexdigest()
                    for o in orders if o.get("source"))
            and all(e["operation"] == options(CASE)[e["role"]] for e in get("launched"))
            and not get("signal") and groups == expected, "Unexpected author, work or workers")
    checks, jumps, winner, proof = verify_repair(path, CASE, get, result)
    require([e["role"] for e in checks] == ["right","tool","late"]
            and len(jumps) == 2 and winner == "late" and proof and result["revisions"] == 1
            and all(e["readers"] == [e["role"]] for e in get("evidence") if e["category"] == "shell"),
            "Missing proof, repeated work or leaked shell output")
    def delivery(request, failures):
        key = request["id"]
        ctx, = [e for e in get("context") if e["request"] == key]
        messages = load(path/(key+".json"))
        refs = [j["digest"] for j in failures]
        require(messages[1]["content"] == goal(CASE)
                and json.loads(messages[2]["content"])["policy"] == program(case)
                and ctx["projection"]["ids"] == refs
                and [json.loads(e["content"]) for e in messages[3:]] ==
                    [regression_notice(e["digest"], e["role"]) for e in failures]
                and all(j["seconds"] <= request["seconds"] for j in failures),
                "Missing, duplicated or stale evidence")
    tool, = get("model_request","tool")
    late, = get("model_request","late")
    delivery(tool, jumps[:1])
    delivery(late, jumps)
    def decision(req):
        entry, = [o["decision"] for o in orders if any(
                    x["request"] == req["lease"] for x in o["decision"]["issued"])]
        return entry
    def sampled(d):
        return d["observations"]["clock"]["elapsed-ms"]
    start = decision(tool)
    due = (sampled(start)+DELAYS[case])/1000
    if DELAYS[case]:
        require(all(d["from-sample"] and d["alarm"] and sampled(d)+d["wake-ms"] == round(1000*due)
                    for d in (start,decision(late))), "Deadline changed on second rejection")
    timer = review = retired = None
    if case == "fast":
        require(not reviews and not get("timer") and proof < due, "Unnecessary consultation")
    else:
        req, = reviews
        end, = get("retired","architect")
        review, retired = req["seconds"], end["seconds"]
        require(req["purpose"] == "consult" and history.owners[req["id"]] == history.owners[planner["id"]]
                and end["request"] == req["id"] and review < proof <= retired
                and not get("intent","architect"), "Late answer affected search")
        delivery(req, jumps if case == "slow" else jumps[:1])
        if case == "slow":
            alarm, = get("timer")
            timer = alarm["seconds"]
            require(late["seconds"] <= due <= timer <= review
                    and "late" in decision(req)["observations"]["roster"]["running"],
                    "No pending alternative when the independent clock fired")
        else:
            require(not get("timer") and review < jumps[1]["seconds"]
                    and "architect" in decision(late)["observations"]["roster"]["running"],
                    "Planner serialized replacement work")
    view = trace(path,scripts=(program(case),),scripted=True)
    require([n["role"] for n in view["journals"]] == ["architect","right","tool","late"],
            "Unexpected journal owners")
    return dict(case=case, groups=groups, delay=DELAYS[case], grants=result["grants"],
                firstJump=jumps[0]["seconds"], tool=tool["seconds"], secondJump=jumps[1]["seconds"],
                late=late["seconds"], deadline=due, timer=timer, review=review, proof=proof,
                retired=retired, wall=result["wall"], patch=result["patch"],
                policy=sum(e["elapsed"] for e in orders))


def verified(root, recorded=None):
    # Historical text identifies the library by digest. Never execute it.
    library = None if recorded is None else load(recorded)["library"]
    runs = [audit(root/c,c,library=library) for c in DELAYS]
    require(len({r["patch"] for r in runs}) == 1, "Different promoted patches")
    return runs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--recorded", type=Path)
    args = parser.parse_args()
    print(json.dumps(verified(args.root, args.recorded),indent=2))
