"""Read the four local control journals. No evaluation, tool or model access."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_finished import journal
from audit_incremental import continuations
from audit_open import journal_leases, verify as direct
from check_grader import require
from pilot import client
from pilot_metrics import read
from select_control import AUTHOR, CASES, GOAL, responses


def verify(folder, case):
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    ledger = journal_leases(folder)
    result = read(folder/"result.json")
    agent = client("ddb", assembly="open")

    def events(kind):
        return [r for r in rows if r["kind"] == kind]

    require(read(folder/"replies.json") == responses(), "Changed script")
    depth = len(CASES[case])
    winner = ["left", "right", "tool"][depth]
    grants = [["architect"], ["late", "left"], ["left"], ["left"]]
    for peer in ["right", "tool"][:depth]:
        grants.extend([[peer], [peer]])
    calls = events("model_request")
    orders = events("order")
    require(result["calls"] == len(calls) == 5+2*depth and len(orders) == len(grants)
            and result["revisions"] == 1, "Extra calls or revision")
    require([r["source"] for r in orders] == [agent.initial, AUTHOR]+[None]*(len(orders)-2),
            "Wrong author")
    require([(r["role"], r["name"]) for r in events("signal")] == [("left", "refutation")],
            "Missing false claim")
    signal, = events("signal")
    first = calls[1]
    aliases = dict(zip(["architect", "left", "right", "tool", "late"], ledger[0]["roles"]))
    held = [first["lease"][0], aliases["late"]]
    require(len(ledger) == 3*len(orders)+3
            and len([e for e in ledger if e["action"] == "scheduled"]) == len(orders),
            "Extra or missing ledger entries")
    require(first["role"] == "late" and first["lease"][0] == calls[2]["lease"][0]
            and first["seconds"] < signal["seconds"] < orders[2]["seconds"], "Missing overlap")
    checks = events("checked")
    require(len(checks) == 1+(depth > 0) and len(events("backjump")) == (depth > 0)
            and len(events("pruned")) == (depth == 2), "Wrong checks or duplicate handling")
    public = [("session", "open")]
    remaining, index, guide = 24, 0, None
    for i, (row, names) in enumerate(zip(orders, grants, strict=True)):
        if i == 2:
            public.append(("left", "signal-refutation"))
        if i == 4:
            public.append(("left", "refutation"))
        if i == 6:
            public.append(("right", "pruned"))
        d = row["decision"]
        obs = d["observations"]
        timeline = obs["timeline"]
        busy = ["late"] if i >= 2 else []
        remaining -= len(names)
        turn = obs["turn"]
        grant = ledger[turn]
        issued = [[turn, aliases[name]] for name in names]
        require(grant["version"] == grant["seq"] == turn and grant["action"] == "scheduled"
                and grant["issued"] == issued and grant["busy"] == ([held] if busy else [])+issued
                and grant["remaining"] == remaining and grant["idle"] == d["idle"]
                and grant["wake"] == (i >= 2) and grant["proposal"]["credits"] == [x[1] for x in issued],
                "Grant differs from ledger")
        require(d["status"] == "scheduled" and d["remaining"] == remaining
                and obs["roster"]["running"] == busy and d["idle"] == 4-len(names)-len(busy)
                and d["offer"]["team"] == busy+names and d["offer"]["credits"] == names
                and [x["role"] for x in d["issued"]] == names and not d["cancel"]
                and bool(d.get("resample")) == (i >= 2), "Wrong grant or running team")
        require([(v["source"], v["kind"]) for v in timeline] == public
                and obs["refutations"] == (i >= 4), "Wrong evidence")
        for request in d["issued"]:
            call = calls[index]
            index += 1
            require(call["role"] == request["role"] and call["lease"] == request["request"] == [turn, call["role"]],
                    "Unleased call")
            messages = read(folder/(call["id"]+".json"))
            packet = json.loads(messages[2]["content"])
            header = packet.get("board", packet)
            if not i:
                guide = header["guide"]
                require(messages[0]["content"].startswith(agent.author+"\n\n") and
                        all(x in guide for x in ("plan:team", "plan:select", "plan:when", "plan:seen",
                                                "strategy:fork", "study:run", "study:remember")),
                        "Missing author interface")
            require(messages[1]["content"] == GOAL and header.get("guide") == guide
                    and header["experiment"]["events"] == timeline
                    and header["allocation"]["issued"] == names
                    and header["allocation"]["idle_after"] == d["idle"]
                    and packet.get("active", packet.get("policy")) == (AUTHOR if i else agent.initial),
                    "Stale context")
    if depth:
        bad, jump = checks[0], events("backjump")[0]
        require(not bad["passed"] and bad["role"] == jump["role"] == "left"
                and jump["supports"] == 1 and bad["digest"] == jump["digest"] != result["patch"]
                and orders[3]["seconds"] < bad["seconds"] < jump["seconds"] < orders[4]["seconds"],
                "Unjustified backjump")
        if depth == 2:
            skip, = events("pruned")
            require(skip["digest"] == bad["digest"] and skip["role"] == "right"
                    and orders[5]["seconds"] < skip["seconds"] < orders[6]["seconds"],
                    "Wrong pruning")
    proof, = events("verified")
    promoted, = events("promoted")
    retired, = events("retired")
    seal, end = ledger[-2:]
    require(seal["action"] == "verified" and seal["busy"] == seal["draining"] == seal["cancel"] == [held]
            and seal["premise-count"] == 3 and end["action"] == "retired" and end["receipt"] == held
            and end["sealed"] and end["remaining"] == remaining, "Ledger did not withdraw peer")
    patch = (folder/"model.patch").read_bytes()
    require(checks[-1]["passed"] and checks[-1]["role"] == promoted["role"] == winner
            and checks[-1]["digest"] == promoted["digest"] == result["patch"] == sha256(patch).hexdigest()
            and result["product"] == 42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n"), "Wrong delivery")
    require(proof["remaining"] == remaining and result["support"] == 3
            and proof["proof"] == dict(status="verified", cancel=[first["lease"]], **{"premise-count":3})
            and retired["request"] == first["id"] and retired["lease"] == first["lease"]
            and all(r["request"] != first["id"] for r in events("model_reply"))
            and checks[-1]["seconds"] < promoted["seconds"] < proof["seconds"]
            < retired["seconds"] < result["wall"], "Invalid cancellation")
    return dict(calls=len(calls), winner=winner, orders=len(orders), events=len(rows), leases=len(ledger),
                guide=len(guide), checks=len(checks), pruned=len(events("pruned")),
                first=first["seconds"], overlap=proof["seconds"]-calls[2]["seconds"],
                policy=sum(r["elapsed"] for r in orders), proof=proof["seconds"],
                retired=retired["seconds"], wall=result["wall"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    root = parser.parse_args().folder
    results = {case:verify(root/case, case) for case in CASES}
    results["direct"] = direct(root/"direct", "direct")
    print(json.dumps(results, indent=2))
