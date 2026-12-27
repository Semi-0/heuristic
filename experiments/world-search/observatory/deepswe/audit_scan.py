"""Reconcile rolling public events, grants and proof in the local memory test."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_finished import journal
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from pilot import client
from pilot_metrics import read
from scan_control import GOAL, POLICIES, responses


def verify(folder, mode, count):
    rows = journal(folder/"events.jsonl")
    ledger = journal_leases(folder)
    continuations(rows)
    result = read(folder/"result.json")
    agent = client("ddb", assembly="open")

    def events(kind):
        return [r for r in rows if r["kind"] == kind]

    duplicate = mode == "window" and count == 8
    require(read(folder/"replies.json") == responses(mode, count), "Changed script")
    roles = ["architect", "left", "left"] + ["right"]*count + ["left"]*duplicate + ["right", "right"]
    aliases = dict(zip(["architect", "left", "right", "tool", "late"], ledger[0]["roles"]))
    calls = events("model_request")
    orders = events("order")
    require(result["calls"] == len(roles) == len(calls) == len(orders)
            and result["revisions"] == 1 and len(ledger) == 3*len(orders)+2
            and not events("retired"), "Extra work")
    require([r["source"] for r in orders] == [agent.initial, POLICIES[mode]]+[None]*(len(roles)-2),
            "Wrong author")
    require([(r["role"], r["name"]) for r in events("signal")] == [("right", "refutation")]*count,
            "Wrong labels")
    expected = [("session", "open")]
    stamps = {1:0}
    interface = Path(__file__).with_name("open.lain").read_text().split("(define interface\n", 1)[1]
    guide = json.loads(interface.splitlines()[0].strip()[:-1])
    pos = 0
    for row in rows:
        kind = row["kind"]
        if kind in ("signal", "backjump", "pruned"):
            expected.append((row["role"], {"signal":"signal-refutation", "backjump":"refutation",
                                          "pruned":"pruned"}[kind]))
        if kind != "order":
            continue
        d = row["decision"]
        obs = d["observations"]
        timeline = obs["timeline"]
        role, call = roles[pos], calls[pos]
        turn = obs["turn"]
        grant = ledger[turn]
        require(grant["wake"] is (pos >= 2)
                and d.get("reused") is (None if pos < 2 else pos != 8)
                and 0 < row["elapsed"] <= row["seconds"] <= call["seconds"],
                "Unexpected callback history or timing")
        require(turn == grant["seq"] == grant["version"] == 2+3*pos
                and grant["action"] == "scheduled" and grant["issued"] == [[turn, aliases[role]]]
                and grant["remaining"] == d["remaining"] == 23-pos
                and d["status"] == "scheduled" and d["idle"] == 3
                and d["offer"]["credits"] == d["offer"]["team"] == [role]
                and d["issued"] == [dict(role=role, request=[turn, role])]
                and call["lease"] == [turn, role] and call["role"] == role, "Wrong grant")
        repeat = pos >= 2 and not (mode == "scan" and pos == 3)
        require(d.get("resample") is (True if repeat else None)
                and not d.get("trials") and not d.get("retained") and "restart" not in d,
                "Unexpected state change")
        require(obs["refutations"] == int(pos >= 3)
                and timeline == row["observations"]["timeline"] and len(timeline) == min(len(expected), 8),
                "Missing event")
        for (i, (sender, label)), event in zip(list(enumerate(expected, 1))[-8:], timeline, strict=True):
            require(event == dict(source=sender, kind=label, id=i, ms=stamps.setdefault(i, event["ms"])),
                    "Timeline diverged")
        messages = read(folder/(call["id"]+".json"))
        packet = json.loads(messages[2]["content"])
        header = packet.get("board", packet)
        if pos == 0:
            require(messages[0]["content"].startswith(agent.author+"\n\n") and "plan:scan" in guide
                    and "plan:scan-by" in guide, "Missing author guide")
        require(messages[1]["content"] == GOAL and header["guide"] == guide
                and header["experiment"]["events"] == timeline
                and header["allocation"]["issued"] == [role]
                and packet.get("active", packet.get("policy")) == (agent.initial if not pos else POLICIES[mode]),
                "Stale brief")
        pos += 1
    bad, good = events("checked")
    jump, = events("backjump")
    proof, = events("verified")
    promotion, = events("promoted")
    require(bad["role"] == jump["role"] == "left" and bad["digest"] == jump["digest"]
            and not bad["passed"] and bad["digest"] != good["digest"] and jump["supports"] == 1
            and bad["seconds"] < jump["seconds"] < orders[3]["seconds"], "Missing real rejection")
    require(len(events("pruned")) == int(duplicate), "Unexpected duplicate")
    if duplicate:
        skip, = events("pruned")
        require(skip["digest"] == bad["digest"] and skip["role"] == "left"
                and calls[11]["seconds"] < skip["seconds"] < calls[12]["seconds"], "Wrong duplicate")
    patch = (folder/"model.patch").read_bytes()
    require(result["product"] == 42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n") and good["passed"]
            and good["role"] == promotion["role"] == "right"
            and good["digest"] == promotion["digest"] == result["patch"] == sha256(patch).hexdigest(),
            "Invalid candidate")
    require(proof["remaining"] == 24-len(roles) and result["support"] == 3
            and proof["proof"] == {"status":"verified", "premise-count":3, "cancel":[]}
            and ledger[-1]["sealed"] and ledger[-1]["action"] == "verified"
            and good["seconds"] < promotion["seconds"] < proof["seconds"] < result["wall"],
            "Invalid proof")
    return dict(calls=len(calls), events=len(rows), leases=len(ledger), pruned=int(duplicate),
                first=calls[1]["seconds"], proof=proof["seconds"], wall=result["wall"],
                policy=sum(r["elapsed"] for r in orders),
                opening=sum(r["elapsed"] for r in orders[:2]),
                warm=sum(r["elapsed"] for r in orders if r["decision"].get("reused") is True),
                cold=sum(r["elapsed"] for r in orders if r["decision"].get("reused") is False),
                at_limit=orders[3+count]["decision"]["observations"]["timeline"])


def audit(root, count):
    scan, window = [verify(root/(mode+str(count)), mode, count) for mode in ("scan", "window")]
    # Event identity and order match. The clocks belong to separate processes.
    def timeline(r):
        return [(e["id"], e["source"], e["kind"]) for e in r.pop("at_limit")]
    seen = timeline(scan)
    require(seen == timeline(window) and len(seen) == 8
            and (("left", "refutation") in [r[1:] for r in seen]) == (count == 7),
            "Mismatched or missing eviction")
    return dict(scan=scan, window=window, visible=[r[0] for r in seen])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    print(json.dumps({count:audit(folder, count) for count in (8, 7)}, indent=2))
