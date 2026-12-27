"""Audit actual planner and worker contexts for private direct-command receipts."""
import json
from pathlib import Path
import sys

from audit_worker import History, load
from audit_concurrent_feedback import clients
from meter import require
from pilot_metrics import occupancy
from observe_pilot import project


def study(root, profile):
    path = root / "live" / profile
    data = load(root / "report.json")
    history = History(path)
    sent = clients(path, "request")
    events = list(history.events.values())

    def rows(kind):
        return [e for e in events if e["kind"] == kind]

    def grant(context):
        order, = [e for e in rows("order") if any(
            t["request"] == context["lease"] for t in e["decision"].get("issued", []))]
        return order

    def arrivals(evidence, source):
        hits = []
        for c in rows("context"):
            role = c["role"]
            if evidence["ref"] not in c["projection"]["ids"]:
                continue
            require(role in evidence["readers"], "Unaddressed evidence")
            text = history.memory.recall(role, evidence["ref"])
            messages = sent[c["request"]]["request"]["messages"]
            require(dict(role="user",content=text) in messages[3:], "Missing receipt on the wire")
            order = grant(c)
            d = order["decision"]
            b = d["observations"]
            reply, = [e for e in events if e.get("request")==c["request"] and
                      e["kind"] in ("model_reply","retired","ignored")]
            sample = b["clock"]["elapsed-ms"]/1000
            require(sample <= order["seconds"]+.001 and order["seconds"]<=c["seconds"]<=reply["seconds"],
                    "Broken clock order")
            if role == "architect" and evidence.get("category") == "dispatch-result":
                require(history.events[c["request"]]["purpose"]=="consult", "Wrong planner call")
            hits.append(dict(role=role, at=c["seconds"], lag=c["seconds"]-source,
                             sample=sample, order=order["seconds"], issued=[x["role"] for x in d["issued"]],
                             status=reply["kind"], end=reply["seconds"]))
        return hits

    receipts = []
    projected = project(events,0)
    results = [r for r in projected if 'dispatchResult' in r]
    for i, e in enumerate(events):
        if e.get("category") != "dispatch-result":
            continue
        sender = e["role"]
        # The archive writes its own receipt between output and evidence.
        # Check both the private recipient's chain and the replay's launch link.
        out = next(r for r in reversed(events[:i]) if r["role"]==e["destination"])
        link = projected[results[len(receipts)]["dispatchResult"]]
        require(link["t"]==round(out["seconds"]*1000) and link["r"]==out["role"]
                and link["exit"]==out["exit"], "Mismatched projected receipt")
        require(out["kind"]=="output" and out["role"]==e["destination"] and
                e["readers"]==[sender] and e["result_of"] in history.memory.entries[e["ref"]]["needs"],
                "Unlinked dispatch evidence")
        status = json.loads(history.memory.recall(sender,e["ref"]))
        require(status == dict(worker=sender,ref=e["ref"],dispatch=e["result_of"],
                               destination=out["role"],exit=out["exit"]), "Wrong status")
        shell, = [x for x in rows("evidence") if x["ref"]==out["ref"]]
        require(shell["readers"]==[out["role"]] and out["ref"] not in history.memory.visible(sender),
                "Direct tool content exposed to planner")
        t = out["seconds"]
        receipts.append(dict(role=out["role"],exit=out["exit"],output=t,stored=e["seconds"]-t,
                             planner=arrivals(e,t),worker=arrivals(shell,t)))
    require(len(receipts)==len(results), "Partial projection")
    notes = []
    for e in rows("evidence"):
        if e["role"]=="architect" and e["category"]=="peer":
            hits = arrivals(e,e["seconds"])
            notes.append(dict(posted=e["seconds"], readers=e["readers"],
                              delivered=[x for x in hits if x["role"]!=e["role"]]))
    # Read a retired proposal only for the retrospective audit. Its text
    # never enters an agent context or the exported timeline.
    responses = clients(path,"response")
    retired = []
    for end in rows("retired"):
        if end["role"]!="architect" or history.events[end["request"]]["purpose"]!="consult":
            continue
        reply = responses[end["request"]]["response"]
        try:
            proposal = json.loads(reply.get("text") or "{}")
        except ValueError:
            continue
        if not (isinstance(proposal,dict) and proposal.get("action")=="signal"
                and proposal.get("name")=="note" and isinstance(proposal.get("message"),str)
                and isinstance(proposal.get("to"),list) and proposal["to"] and
                all(role in ("left","right","late","tool") for role in proposal["to"])
                and not reply.get("truncated?")):
            continue
        require(not any(e.get("after")==end["id"] and e.get("category")=="peer"
                        for e in rows("evidence")), "Retired reply was published")
        retired.append(dict(at=end["seconds"],to=proposal["to"]))
    times = [(t["start"],t["settled"]) for t in data["turns"]]
    decisions = [(e["seconds"]-e["elapsed"],e["seconds"]) for e in rows("order")]
    entire = occupancy(times+decisions)["union"]
    provider = data["inference"]["union"]
    scheduling = data["orders"]["union"]
    controller = data["account"]["wall"]
    require(entire<=controller+.001 and entire+.001>=max(scheduling,provider), "Bad intervals")
    return dict(profile=profile,verified=data["verified"],proof=data["proof"],
                wall=controller,calls=len(times),tokens=data["account"]["tokens"],
                firstCommand=next((e["seconds"] for e in rows("launched")),None),
                firstGrant=next((e["seconds"] for e in rows("order")),None),
                openingProvider=sum(t["settled"]-t["start"] for t in data["turns"] if t["purpose"]=="author"),
                provider=provider,providerOverlap=data["inference"]["overlap"],
                scheduling=scheduling, schedulingOutsideProvider=entire-provider,
                otherWall=controller-entire, receipts=receipts, notes=notes, retiredNotes=retired)


if __name__ == "__main__":
    early,arrival = map(Path,sys.argv[1:])
    compare = [study(early,"early"), study(arrival,"arrival")]
    print(json.dumps(compare,indent=2,allow_nan=False))
