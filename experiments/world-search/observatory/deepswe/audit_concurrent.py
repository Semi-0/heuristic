"""Reconcile saved synthetic controls without contacting the provider or the solver."""
import argparse
import json
from pathlib import Path

from audit_meter import rows, require, trace_packets, reconcile_meter
from concurrent_control import BUDGET, WINDOW, WORDS, RULE, TASK


def audit(root, name):
    stop = name == "stop"
    parallel = name in ("overlap", "stop")
    count = {"serial":4, "overlap":4, "narrow":3, "stop":2}[name]
    result = json.loads((root/"result.json").read_bytes())
    report, terminal, wire = reconcile_meter(root, "ddb", count, result["wall"],
                                             tokens=BUDGET.tokens, calls=BUDGET.calls)
    require(result["mode"] == ("parallel" if name == "overlap" else name)
            and terminal == result["terminal"] and result["remaining"] == BUDGET.calls-count,
            "Wrong balance or mode")
    journal = rows(root, "events.jsonl")
    def entries(kind):
        return [r for r in journal if r["kind"] == kind]
    previous = {}
    seen = set()
    for r in journal:
        require(r["id"] not in seen and r["after"] == previous.get(r["role"]), "Broken role chain")
        previous[r["role"]] = r["id"]
        seen.add(r["id"])
    packets, contexts, requests = trace_packets(root, wire, journal)
    ledger = rows(root, "leases.jsonl")
    context, = (root/"replay").glob("*/*-context.jsonl")
    public = rows(root, context.resolve())
    require(all(word not in json.dumps(public) for word in (*WORDS, TASK, RULE, "private solver")),
            "Unredacted context")
    renders = [e for e in public if e["action"] == "compose"]
    replies = entries("receipt")
    require(len(replies) == len(renders) == count, "Missing replies")
    issued = [grant for e in ledger for grant in e["issued"]]
    require(len(issued) == count and ledger[-1]["sealed"] and ledger[-1]["idle"] == BUDGET.slots
            and ledger[-1]["remaining"] == BUDGET.calls-count, "Outstanding grant")
    decisions = entries("decision")
    expected = list(WORDS[:1] if stop else WORDS)
    require(result["answers"] == expected and [e["index"] for e in decisions] == list(range(len(expected)))
            and all(e["correct"] for e in decisions), "Wrong decision")
    answers = []
    for req, grant, event in zip(requests, issued, renders, strict=True):
        uid = req["id"]
        receipt, = [e for e in replies if e["request"] == uid]
        settled, = [e for e in ledger if e.get("receipt") == grant]
        ctx = contexts[uid]
        msgs, text = packets[uid]
        author = ctx["author"]
        retired = stop and author
        require(grant == [req["lease"][0], {"writer":"W1","critic":"W2"}[req["role"]]]
                and req["lease"] == receipt["lease"] and receipt["author"] == author == event["author"]
                and receipt["status"] == settled["action"] == ("retired" if retired else "accepted")
                and receipt["text"] == (None if retired else text)
                and ctx["review"] == event["review"] and ctx["tokens"] == event["packet"]["tokens"]
                and ctx["limit"] == WINDOW, "Mismatched grant, packet or receipt")
        if author:
            require(text == RULE and TASK not in str(msgs), "Unexpected ranking reply")
            if parallel:
                require(req["origin"] == requests[0]["id"] and req["role"] == "critic"
                        and not ctx["ids"] and len(msgs) == 3 and not any(
                            word in str(msgs) for word in ("Decision", "noise", "private", *WORDS)),
                        "Wrong reviewer scope or leaked observations")
        else:
            i = len(answers)
            require(msgs[1]["content"] == TASK and msgs[-1]["content"].startswith("Decision "+expected[i])
                    and ctx["ids"] == [f"failure{i}"] and event["packet"]["ids"] == [f"E{2*i+1}"],
                    "Diagnostic lost")
            answers.append(text)
    require(answers == expected, "Wrong recorded answers")
    reviews = [e["review"] for e in renders]
    require(reviews == {"serial":["revise","stale","retain","covered"],
                        "overlap":["invite","delegated","reviewing","retain"],
                        "stop":["invite","delegated"], "narrow":["invite","invite","limited"]}[name],
            "Unexpected review path")
    trials = [e for e in public if e["action"] == "trial"]
    if name in ("serial","overlap"):
        train, test = [e for e in trials if "candidate" in e]
        require(train["targets"] == ["E1"] and train["status"] == "validate" and train["version"] == 0
                and test["cursor"] > train["cursor"] and test["status"] == "retain" and test["version"] == 1
                and test["targets"] == (["E5"] if parallel else ["E3"])
                and all(t["targets"] == t["candidate"]["ids"] != t["incumbent"]["ids"] for t in (train,test)),
                "Missing fresh comparison")
    else:
        require(not trials and not any(e["version"] for e in renders), "Spurious adoption")
    verified, = [e for e in ledger if e["action"] == "verified"]
    proof, = entries("verified")
    snapshot, = entries("proof-balance")
    require(proof["proof"]["status"] == "verified" and verified["premise-count"] == 2
            and decisions[-1]["seconds"] < proof["seconds"] <= snapshot["seconds"] < result["wall"]
            # The journal starts just before the separate wall clock.
            and abs(proof["seconds"]-result["proof"]) < .001
            and snapshot["balance"] == result["atProof"], "Proof drift")
    intervals = rows(root, "meter.jsonl")
    reservations = [e for e in intervals if e["event"] == "reserve"]
    busy = overlap = 0
    for a,b in zip(intervals, intervals[1:]):
        dt = b["seconds"] - a["seconds"]
        busy += dt * (a["active"] > 0)
        overlap += dt * (a["active"] > 1)
    if stop:
        require(verified["draining"] == verified["cancel"] == verified["busy"] == [issued[-1]]
                and public[-2]["action"] == "verified" and public[-1]["status"] == "retired"
                and result["atProof"]["held"] == BUDGET.output + renders[-1]["packet"]["tokens"]
                and replies[-1]["seconds"] > result["proof"], "Premature release")
    if name == "overlap":
        require(decisions[0]["balance"]["active"] == 1 and
                reservations[1]["seconds"] < decisions[0]["seconds"] < reservations[2]["seconds"]
                < next(e["seconds"] for e in intervals if e["event"] == "settle" and
                       e["id"] == reservations[1]["id"]), "Solver stalled for author")
    require((overlap > 0) == parallel, "Wrong concurrency")
    report.update(decisions=[e["seconds"] for e in decisions], proof=result["proof"], reviews=reviews,
                  first_reserve=reservations[0]["seconds"], busy=busy, overlap=overlap,
                  outside=result["wall"]-busy, tokens=terminal["used"])
    return report


def phases(report):
    def times(name):
        e = report[name]
        return [round(1000*t) for t in (e["first_reserve"], *e["decisions"], e["proof"], e["wall"])]
    stages = [
        ("First reservation", "Cold start through the first reservation, including allocation and prompt selection."),
        ("First answer", "The concurrent solver recovered E1 while the reviewer held a separate grant."),
        ("Second answer", "The concurrent solver started its second call before the reviewer finished."),
        ("Third answer", "The concurrent proposal won on E1 and then E5. Serial validation used E3."),
        ("Verification", "The local proof recorded two supporting premises in both controls."),
        ("Shutdown", "Both sessions closed with all four grants returned.")]
    prev = base = 0
    for i, ((label,detail), end, prior) in enumerate(zip(stages,times("overlap"),times("serial"),strict=True)):
        row = dict(type="phase",seq=i,label=label,detail=detail,ms=end,baseline=prior,
                   duration=end-prev,prior=prior-base)
        if i == 0:
            row.update(title="Review timing",mode="Scripted",series=["Serial","Concurrent"],
                       note="Cold sessions with artificial delays. Prompt sizes and validation points differ.")
        yield row
        prev, base = end, prior


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--timing",type=Path)
    args = parser.parse_args()
    report = {name:audit(args.root/name,name) for name in ("overlap","serial","narrow","stop")}
    if args.timing:
        with args.timing.open("x", encoding="utf-8") as out:
            for stage in phases(report):
                print(json.dumps(stage,ensure_ascii=False),file=out)
    print(json.dumps(report,indent=2))
