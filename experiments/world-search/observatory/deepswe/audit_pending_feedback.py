"""Check a planner revision against actual worker delivery and pending tickets."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import audit_checkpoint_flash as checkpoint
from audit_arrival import verify_repair
from audit_worker import History, check_supply, grants_and_leases, load, regression_notice
from dialogue import action_body, parse
from pending_feedback import ARM, CASE, DELAY, LIMIT, goal, options, q, require, script


def audit(root, *, live):
    path = root/ARM
    history = History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"] == kind and
                (role is None or r["role"] == role)]
    result = load(root/"terminal.json")
    response = None if live else q.action("revise",source='(define plan (plan:team (data:vector "late")))')
    require(result == load(path/"result.json") and result["case"] == CASE+1 and
            result["arm"] == ARM and result["delay"] == DELAY and
            load(path/"replies.json") == script(CASE,ARM,response), "Unexpected fixture")
    grants_and_leases(path,history,get,result,LIMIT)
    client = q.control.client("ddb",assembly=ARM)
    orders = get("order")
    direct, = get("direct")
    checks,jumps,winner,proof = verify_repair(path,CASE,get,result)
    jump = jumps[0]
    opening,request,*extra = get("model_request","architect")
    require(orders[0]["source"] == client.initial and direct["workers"] == ["left","right"]
            and not direct.get("proposal") and all(e["library_sha256"] ==
                sha256(client.library.encode()).hexdigest() for e in orders if e.get("source"))
            and opening["purpose"] == "author" and request["purpose"] == "consult"
            and history.owners[opening["id"]] == history.owners[request["id"]]
            and not get("signal") and not get("launched","architect")
            and all(e["readers"] == [e["role"]] for e in get("evidence") if e["category"] == "shell"),
            "Unexpected plan, signal or reader")
    left, = get("launched","left")
    message = load(path/(request["id"]+".json"))
    header = json.loads(message[2]["content"])
    invitation, = [e for e in orders if any(item["request"] == request["lease"]
                                           for item in e["decision"].get("issued",[]))]
    dec = invitation["decision"]
    ctx, = [e for e in get("context","architect") if e["request"] == request["id"]]
    require(left["operation"] == "rest" and left["seconds"] < checks[0]["seconds"] <= jump["seconds"]
            <= invitation["seconds"] <= request["seconds"] <= ctx["seconds"]
            and header["clock"] == dec["observations"]["clock"]
            and header["clock"]["workers"]["left"]["tool-ms"] >= 0
            and header["experiment"]["events"] == dec["observations"]["timeline"]
            and header["experiment"]["brief"]["reason"] == "event"
            and message[1]["content"] == goal(CASE) and ctx["projection"]["ids"] == [jump["digest"]]
            and message[3:] == [dict(role="user",content=history.memory.recall("architect",jump["digest"]))]
            and json.loads(message[3]["content"]) == regression_notice(jump["digest"],"right"),
            "Wrong review evidence")
    if live:
        owners,charges = set(),{}
        cost,wire = checkpoint.account(path,True,owners,charges,limits=LIMIT,allow_withdrawal=True)
        check_supply(root,charges,owners=1,limits=LIMIT,accounts=owners)
        # A later timer can invite the scripted reviewer after the live
        # request has retired. Check its separate lease and action explicitly.
        before_next = extra[0]["seconds"] if extra else result["wall"]+1
        def first_review(kind,role=None):
            return [e for e in get(kind,role) if e["seconds"] < before_next]
        later = [e for e in get("intent","architect") if e["seconds"] >= before_next]
        require(len(later)==len(extra) and not any(e["seconds"] >= before_next
                for e in get("order","architect")), "Unexpected subsequent review")
        for follow,intent in zip(extra,later,strict=True):
            end, = [e for e in get("model_reply","architect") if e["request"] == follow["id"]]
            require(follow["purpose"]=="consult" and end["lease"]==follow["lease"] and
                    follow["seconds"]<=end["seconds"]<=intent["seconds"] and intent["action"]=="yield",
                    "Additional review was not the scripted yield")
        # Compare the same strict checkpoint protocol with this fixture's task text.
        with patch.object(checkpoint,"goal",goal):
            planner = checkpoint.review(path,CASE,history,first_review,client,request,jump,wire,cost)
        if planner["action"]=="retired":
            reply = checkpoint.provider_trace(path,request,wire,limits=LIMIT)
            raw = parse(action_body(reply,True)[0],["revise","yield","invalid"])
            planner["unusedAction"] = raw["action"]
            if raw["action"]=="revise":
                planner["unusedSourceDigest"] = sha256(raw["source"].encode()).hexdigest()
        before,after = load(root/"before.json"),load(root/"after.json")
        require(before["busy"] == after["busy"] == 0 and before["model"] == after["model"]
                and before["context"] == after["context"] == LIMIT.context and
                before["finished"]+1 == after["finished"] and result["wall"] <= cost["total"],
                "Unexpected provider activity")
    else:
        require(not list((path/"traces").glob("*/*.gz")) and len(get("order","architect")) == 1
                and get("order","architect")[0]["source"] == json.loads(response["text"])["source"],
                "Scripted answer changed")
        cost = dict(total=result["wall"],calls=0,tokens=0)
        planner = dict(admitted=True,action="revise",context=ctx["seconds"],
                       response=get("model_reply","architect")[1]["seconds"])
    adopted = get("order","architect")[0] if planner["admitted"] else None
    if adopted:
        require(adopted["decision"]["status"] == "scheduled" and
                planner["response"] <= adopted["seconds"],"Unaccepted revision")
    arrived, = get("arrived","left")
    effect, = [e for e in get("effect","left") if e["instruction"]["op"] == "shell"]
    withdrawals = [e for e in get("withdraw","left") if e["ticket"] == effect["ticket"]]
    if withdrawals:
        withdrawn, = withdrawals
        release, = get("release-requested","left")
        require(not get("output","left") and release["busy"] and
                withdrawn["seconds"] <= release["seconds"] <= arrived["seconds"]
                <= get("released","left")[0]["seconds"],"Late tool used or not released")
        pending_end = withdrawn["seconds"]
    else:
        require(arrived["seconds"]-left["seconds"] >= DELAY and get("output","left"),"Early output")
        pending_end = arrived["seconds"]
    actions = []
    for req in get("model_request"):
        role = req["role"]
        if role not in ("late","tool"):
            continue
        order, = [e for e in orders if any(item["request"] == req["lease"]
                                          for item in e["decision"]["issued"])]
        packet = load(path/(req["id"]+".json"))
        head = json.loads(packet[2]["content"])
        context, = [e for e in get("context",role) if e["request"] == req["id"]]
        require(adopted and adopted["seconds"] <= order["seconds"] <= req["seconds"] <= context["seconds"]
                and context["lease"] == req["lease"] and head["policy"] == adopted["source"]
                and head["worker"] == role and head["allocation"]["issued"] == checkpoint.roles(order)
                and head["experiment"]["events"] == order["decision"]["observations"]["timeline"]
                and jump["digest"] in context["projection"]["ids"] and
                history.memory.recall(role,jump["digest"]) in [m["content"] for m in packet[3:]],
                "Worker did not receive the accepted revision and rejection")
        terminal, = [e for e in get("model_reply",role)+get("retired",role) if e["request"] == req["id"]]
        boundary = min([e["seconds"] for e in get("model_request",role)
                        if e["seconds"] > req["seconds"]],default=result["wall"])
        commands = [e for e in get("launched",role) if terminal["seconds"] <= e["seconds"] < boundary]
        if commands:
            command, = commands
            require(terminal["kind"]=="model_reply" and command["operation"] == options(CASE)[role]
                    and any(e["action"]=="inspect+submit" and terminal["seconds"] <= e["seconds"]
                            <= command["seconds"] for e in get("intent",role)), "Unmatched action")
            actions.append(dict(role=role,grant=order["seconds"],context=context["seconds"],
                                command=command["seconds"],during=command["seconds"]<pending_end))
    require(not proof or any(a["role"] == winner and a["command"] <= proof for a in actions),
            "No worker action linked to proof")
    return dict(live=live,provider=cost,planner=planner,extraScriptedReviews=len(extra),grants=result["grants"],
                issued=[checkpoint.roles(e) for e in orders],pendingStart=left["seconds"],pendingEnd=pending_end,
                withdrawn=bool(withdrawals),firstCheck=checks[0]["seconds"],jump=jump["seconds"],
                adoption=adopted["seconds"] if adopted else None,actions=actions,winner=winner,
                checkToAction=actions[0]["command"]-checks[0]["seconds"] if actions else None,
                decisions=sum(e["elapsed"] for e in orders),proof=proof,solver=result["wall"],
                patch=result.get("patch"),verified=result["verified"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--live",action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.root,live=args.live),indent=2))
