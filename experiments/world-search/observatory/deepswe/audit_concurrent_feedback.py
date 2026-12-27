"""Check both sides of one handoff from private evidence. Never call a provider."""
import argparse
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from audit_arrival import verify_repair
from audit_checkpoint_flash import roles
from audit_meter import packet, read, rows
from audit_provider import check_supply, transcript
from audit_questions import check_trace
from audit_worker import grants_and_leases, regression_notice
from concurrent_feedback import (ARM, CASE, DIGEST, History, LIMIT, goal, load, options,
                                 participants, program, q, require)
from dialogue import action_body, unique
from task_owner import reconcile


def streams(root, path):
    owner = load(path/"owner.json")
    balance = load(path/"balance.json")
    reconcile(balance["balance"],balance["charges"],path/"meter.jsonl")
    meter = rows(path,"meter.jsonl")
    require(owner["route"] == "http" and meter[0]["event"] == "open" and
            meter[0]["limits"] == asdict(LIMIT) and meter[-1]["event"] == "close" and
            sum(e["event"] == "close" for e in meter) == 1 and
            [e["seq"] for e in meter] == list(range(len(meter))) and
            all(a["seconds"] <= b["seconds"] for a,b in zip(meter,meter[1:])) and
            all(e["used"]+e["held"]+e["free"] == LIMIT.tokens for e in meter) and
            meter[-1]["seconds"] <= balance["elapsed"], "Meter totals or clock changed")
    archive = path/"meter.streams"
    ids = [e["id"] for e in meter if e["event"] == "request"]
    require(len(ids) == len(set(ids)) == balance["charges"]["calls"] and
            {e["id"] for e in meter if e["id"]} == set(ids) and
            archive.stat().st_mode & 0o077 == 0 and
            {p.name for p in archive.iterdir()} == {uid+".stream.gz" for uid in ids},
            "Unexpected or missing provider stream")
    charges, payloads = {}, []
    for uid in ids:
        records = [e for e in meter if e["id"] == uid]
        require([e["event"] for e in records] == ["request","count","reserve","settle","trace"],
                "Unexpected withdrawal or incomplete receipt")
        _,count,res,paid,done = records
        wire = transcript(archive,uid,count,res,paid,done,False,limits=LIMIT)
        require(not wire["tool"] and res.get("cap",LIMIT.output) == LIMIT.output,"Changed provider")
        charges[uid] = (owner["owner"],res["prompt"],LIMIT.output,paid["completion"],paid["finish"])
        timing = dict(start=res["seconds"],settled=paid["seconds"],firstSeconds=done["first_ns"]/1e9,
                      prompt=res["prompt"],completion=paid["completion"],finish=paid["finish"],
                      reasoning=wire["usage"].get("completion_tokens_details",{}).get("reasoning_tokens"))
        payloads.append((wire,timing))
    check_supply(root,charges,owners=1,limits=LIMIT,accounts={owner["owner"]})
    return payloads,dict(calls=len(ids),tokens=balance["charges"]["used"],
                         wall=balance["elapsed"],peak=max(e["active"] for e in meter))


def clients(path,suffix):
    traces = [read(f) for f in (path/"model-traces").glob("*/*."+suffix+".json.gz")]
    indexed = {t["requestId"]:t for t in traces}
    require(len(indexed) == len(traces),"Duplicate completion trace")
    return indexed


def delivery(history, path, get, req, source, jump, invitation):
    role = req["role"]
    ctx, = [e for e in get("context",role) if e["request"] == req["id"]]
    messages = load(path/(req["id"]+".json"))
    header = json.loads(messages[2]["content"])
    ref = jump["digest"]
    notice = history.memory.recall(role,ref)
    require(messages[1] == dict(role="user",content=goal(CASE)) and
            messages[3:] == [dict(role="user",content=notice)] and
            json.loads(notice) == regression_notice(ref,"right") and
            ctx["projection"]["ids"] == [ref] and ctx["lease"] == req["lease"] and
            header["worker"] == role and header["purpose"] == req["purpose"] and
            header["allocation"]["issued"] == roles(invitation) and header["policy"] == source and
            header["experiment"]["events"] == invitation["decision"]["observations"]["timeline"] and
            jump["seconds"] <= invitation["seconds"] <= req["seconds"] <= ctx["seconds"],
            "Rejection, context or policy mismatch")
    return ctx["seconds"]


def audit(root, archive, *, live):
    path = root/ARM
    history = History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"] == kind and
                (role is None or r["role"] == role)]
    source = program(archive)
    client = q.control.client("ddb",assembly=ARM)
    result = load(root/"terminal.json")
    scripts = participants(CASE,ARM,None,source=source,live=live)
    require(result == load(path/"result.json") and result["case"] == CASE+1 and
            result["arm"] == ARM and result["delay"] == 0 and load(path/"replies.json") == scripts,
            "Changed session")
    grants_and_leases(path,history,get,result,LIMIT)
    orders = get("order")
    direct, = get("direct")
    require(orders[0]["source"] == client.initial and orders[1]["source"] == source and
            orders[1]["decision"]["status"] == "scheduled" and direct["proposal"] and
            direct["workers"] == ["right"] and all(e["library_sha256"] ==
            sha256(client.library.encode()).hexdigest() for e in orders if e.get("source")) and
            all(e["readers"] == [e["role"]] for e in get("evidence") if e["category"] == "shell"),
            "Program, start or evidence scope changed")
    checks,jumps,winner,proof = verify_repair(path,CASE,get,result)
    jump = jumps[0]
    opening,review,*extra = get("model_request","architect")
    first = get("model_request","late")[0]
    invitation, = [e for e in orders if any(item["request"] == review["lease"]
                    for item in e["decision"].get("issued",[]))]
    require(roles(invitation) == ["late","architect"] and
            invitation["decision"]["issued"][0]["request"] == first["lease"] and
            history.owners[review["id"]] == history.owners[opening["id"]] and
            first["purpose"] == "repair" and review["purpose"] == "consult",
            "The same order did not start worker and review")
    worker_at,planner_at = [delivery(history,path,get,r,source,jump,invitation) for r in (first,review)]
    sent,received = clients(path,"request"),clients(path,"response")
    payloads,cost = streams(root,path) if live else ([],dict(calls=0,tokens=0,wall=result["wall"],peak=0))
    require(opening["purpose"] == "author" and not extra and
            all(cmd["operation"] == options(CASE)[cmd["role"]] for cmd in get("launched")),
            "Additional review or unexpected worker command")
    counts = Counter()
    turns = []
    for req in get("model_request"):
        role,key = req["role"],req["id"]
        fixture = scripts[role][counts[role]]
        counts[role] += 1
        if fixture != {"live":True}:
            continue
        client_trace = sent.pop(key)
        body = packet(client_trace["request"],LIMIT)
        idx, = [i for i,(w,_) in enumerate(payloads) if w["body"] == body]
        wire,t = payloads.pop(idx)
        reply = check_trace(client_trace,received.pop(key),req,wire,LIMIT)
        ctx, = [e for e in get("context",role) if e["request"] == key]
        end, = [e for kind in ("model_reply","retired","ignored")
                for e in get(kind,role) if e["request"] == key]
        require(body["messages"] == load(path/(key+".json")) and
                ctx["projection"]["tokens"] == t["prompt"] and
                ctx["projection"]["reserve"] == LIMIT.output and
                ctx["projection"]["limit"] == LIMIT.context and
                req["lease"] == end["lease"] and ctx["seconds"] <= end["seconds"],
                "Context or terminal mismatch")
        action = None
        if end["kind"] == "model_reply":
            require(end["usage"] == reply["usage"],"Wrong provider usage")
            text = action_body(reply,True)[0]["text"]
            try:
                parsed = json.loads(text,object_pairs_hook=unique) if not reply["truncated?"] else {}
            except ValueError:
                parsed = {}
            intent = next((e for e in get("intent",role) if e["seconds"] >= end["seconds"]),None)
            if intent:
                action = intent["action"]
                if action != "invalid":
                    require(isinstance(parsed,dict) and parsed.get("action") == action,
                            "Accepted decision differs from reply")
                    if "command" in parsed:
                        launch = next(e for e in get("launched",role) if e["seconds"] >= intent["seconds"])
                        require(parsed["command"] == launch["operation"],"Worker command changed")
                    if action == "revise":
                        change = next(e for e in get("order",role) if e["seconds"] >= intent["seconds"])
                        require(change["source"] == parsed["source"],"Changed planner revision")
        turns.append(dict(role=role,request=req["seconds"],context=ctx["seconds"],reply=end["seconds"],
                          status=end["kind"],action=action,**t))
    require(not sent and not received and not payloads and cost["wall"] >= result["wall"],
            "Unmatched request, reply or charge")
    overlap = None
    if live:
        worker,planner = turns[:2]
        require([worker["role"],planner["role"]] == ["late","architect"],"Invitation not executed")
        overlap = max(0,min(worker["settled"],planner["settled"])-max(worker["start"],planner["start"]))
    launched = [r for r in get("launched") if r["role"] in ("late","tool")]
    action = launched[0]["seconds"] if launched else None
    terminal, = [e for kind in ("model_reply","retired","ignored")
                 for e in get(kind,"architect") if e["request"] == review["id"]]
    review_end = terminal["seconds"]
    cancelled = False
    if proof:
        require(winner and action and result["patch"] == load(archive/"feedback.json")["patch"] and
                any(e["operation"] == options(CASE)[winner] for e in get("launched",winner)),
                "Different winning patch")
        cancelled = review["lease"] in get("verified")[0]["proof"]["cancel"]
        if cancelled:
            leases = rows(path,"leases.jsonl")
            seal, = [e for e in leases if e["action"] == "verified"]
            require(terminal["kind"] == "retired" and terminal["lease"] == review["lease"]
                    and review_end >= proof and not get("intent","architect")
                    and seal["sealed"] and seal["idle"] == LIMIT.slots-1
                    and seal["draining"] == seal["busy"] == [leases[-1]["receipt"]]
                    and leases[-1]["action"] == "retired" and leases[-1]["sealed"],
                    "Unmatched reviewer retirement at proof")
    return dict(live=live,program=DIGEST,orders=[roles(o) for o in orders],
                decisions=sum(e["elapsed"] for e in orders),grants=result["grants"],turns=turns,
                firstCheck=checks[0]["seconds"],jump=jump["seconds"],grant=invitation["seconds"],
                worker=worker_at,planner=planner_at,reviewEnd=review_end,overlap=overlap,
                nextAction=action,checkToAction=None if action is None else action-checks[0]["seconds"],
                actionDuringReview=bool(action and planner_at <= action < review_end),
                cancelledAtProof=cancelled,reviewStatus=terminal["kind"],
                proofToClose=None if proof is None else cost["wall"]-proof,
                proofDuringReview=bool(live and proof and planner["start"] <= proof < planner["settled"]),
                backjumps=len(jumps),verified=bool(proof),winner=winner,proof=proof,solver=result["wall"],
                patch=result.get("patch"),**cost)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("root",type=Path)
    parser.add_argument("--live",action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.root,args.archive,live=args.live),indent=2))
