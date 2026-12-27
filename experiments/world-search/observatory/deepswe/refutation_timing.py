"""Measure concurrent review, replacement grants and work after a backjump.

All intervals use the saved solver clock. The dispatch audit cross-checks
model responses, caps, ledger, actions, submitted patches and verification.
"""
from hashlib import sha256
import json

from audit_arrival import interval_time
from audit_concurrent_feedback import clients
from audit_dispatch import audit
from audit_worker import History
from refutation_review import control, require


def intersections(left,right):
    return interval_time([(max(a,c),min(b,d)) for a,b in left for c,d in right
                          if max(a,c)<min(b,d)])


def measure(prior,target):
    c=control()
    path=target/"live"/c.PROFILE
    result=audit(prior,target,c)
    opening=c.prepare(prior)[1]
    h=History(path)
    journal=list(h.events.values())
    orders=[e for e in journal if e["kind"]=="order"]
    issues={tuple(item["request"]):e for e in orders for item in e["decision"].get("issued",())}
    contexts={e["request"]:e for e in journal if e["kind"]=="context"}
    sent=clients(path,"request")
    requests=[r for r in journal if r["kind"]=="model_request" and r["id"] in sent]
    first=result["first"]
    failed=next(e["digest"] for e in journal if e["kind"]=="backjump")
    turns=result["turns"]
    reviews,work,changes,receipts=[],[],[],[]
    for req,t in zip(requests,turns,strict=True):
        uid,role=req["id"],req["role"]
        order=issues[tuple(req["lease"])]
        ctx=contexts[uid]
        decision=order["decision"]
        prompt=sent[uid]["request"]["messages"]
        header=json.loads(prompt[2]["content"])
        ex=header["experiment"]
        board=decision["observations"]
        require(req["seconds"]==t["request"] and header["worker"]==role==t["role"]
                and header["clock"]==board["clock"] and order["seconds"]<=req["seconds"],
                "Review or worker did not receive the sampled clock")
        plans=[r for r in orders if r["seconds"]<=order["seconds"]
               and r.get("source") and r["decision"]["status"]=="scheduled"]
        active=plans[-1]["source"]
        if role=="architect":
            reviews.append((t["start"],t["settled"]))
            require(header["policy"]==active and h.owners[uid]==h.owners[requests[0]["id"]],
                    "Wrong returning planner or policy")
        else:
            work.append((t["start"],t["settled"]))
            if role not in ex.get("brief",{}).get("plan-readers",[role]):
                require("policy" not in header and "question" not in ex["brief"]
                        and "plan_reference" not in header,"Planner prompt reached a worker")
        if failed in ctx["projection"]["ids"]:
            require(dict(role="user",content=h.memory.recall(role,failed)) in prompt[3:],
                    "Selected rejection missing from the request")
            receipts.append(dict(role=role,at=t["context"]))
        if t.get("digest"):
            update,=[r for r in orders if r["role"]==role and r.get("source") and
                    r["seconds"]>=t["acted"] and sha256(r["source"].encode()).hexdigest()==t["digest"]
                    and r["seconds"]<next((e["seconds"] for e in requests if
                        e["role"]==role and e["seconds"]>t["acted"]),float("inf"))]
            require(update["decision"]["status"]==t["revision"] and
                    update["library_sha256"]==sha256(opening.library.encode()).hexdigest(),
                    "Wrong response binding")
            changes.append(dict(proposed=t["acted"],applied=update["seconds"],status=t["revision"],
                                issued=[r["role"] for r in update["decision"]["issued"]],
                                digest=t["digest"]))
    elapsed=[(o["seconds"]-o["elapsed"],o["seconds"]) for o in orders]
    require(abs(interval_time(reviews+work)-result["inference"])<1e-6,
            "Incomplete inference intervals")
    repeat=[e for e in journal if e["kind"]=="launched" and e["role"]==c.opening[0]
            and e["operation"]==c.opening[1] and e["seconds"]>first["jump"]]
    result["recovery"]=dict(
        toReview=first["context"]-first["jump"],toFirstDecision=(turns[0]["acted"]-first["jump"] if "acted" in turns[0] else None),
        changes=changes,receivedRejection=receipts,repeatedCommand=len(repeat),
        toFirstWorker=next((t["context"]-first["jump"] for t in turns if t["role"]!="architect"),None),
        reviews=interval_time(reviews),workers=interval_time(work),
        concurrent=intersections(reviews,work),schedulingDuringWork=intersections(elapsed,work),
        reviewOnly=interval_time(reviews+work+elapsed)-interval_time(work+elapsed))
    return result
