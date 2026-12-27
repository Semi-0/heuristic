"""Audit allocation decisions, overlapping effects and scoped recovery without inference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_control import BAD, CASES, DELAY, DIRECT, GOAL, REVISED, SELF, replies
from audit_finished import journal
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from pilot import client
from pilot_metrics import read

CREW = ["left", "right", "tool", "late"]


def verify(folder, case):
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    ledger = journal_leases(folder)
    result = read(folder/"result.json")
    script = replies(case)
    require(script == read(folder/"replies.json"), "Changed script")
    combined = case in ("share+revise", "inspect+revise", "invalid", "self")
    private = case.startswith("inspect")
    retry = case in ("invalid", "invalid-only")
    solo = case == "self"
    winner = "left" if solo else "right"
    held = case == "inspect+revise"
    roles = ["architect", "left"] + ["left"]*(retry or not combined)
    roles += ["left"] if solo else ["right", "right"]

    def events(kind, role=None):
        return [r for r in rows if r["kind"] == kind and (role is None or r["role"] == role)]

    orders = events("order")
    calls = events("model_request")
    require(result["calls"] == len(roles) and roles == [r["role"] for r in calls]
            and result["revisions"] == 2, "Wrong requests")
    profile = client("ddb", assembly="open")
    proposals = [("goal",profile.initial), ("architect",DIRECT)]
    if retry:
        proposals.append(("left",BAD))
    proposals.append(("left", SELF if solo else REVISED))
    require([(r["role"], r["source"]) for r in orders if r["source"] is not None] == proposals,
            "Wrong author")
    timeline = [r for r in ledger if r["action"] in ("scheduled", "invalid")]
    tracked = ["architect", *CREW, *("review-"+worker for worker in CREW)]
    mapped = dict(zip(tracked, ledger[0]["roles"], strict=True))
    issued = []
    cost = sum(r["elapsed"] for r in orders)
    for row, event in zip((r for r in orders if r["decision"]["status"] != "consume"),
                          timeline,strict=True):
        d = row["decision"]
        require(event["action"] == d["status"] and 0 < row["elapsed"] <= row["seconds"],
                "Order mismatch")
        if d["status"] == "invalid":
            require(row["source"] == BAD and not event["issued"] and not d.get("issued"),
                    "Rejected order granted work")
            continue
        turn = d["observations"]["turn"]
        people = [x["role"] for x in d["issued"]]
        issued.extend(x["request"] for x in d["issued"])
        require(event["version"] == turn and event["issued"] == [[turn, mapped[r]] for r in people]
                and event["idle"] == d["idle"] and event["remaining"] == d["remaining"] == 24-len(issued)
                and event["wake"] == (row["source"] is None)
                and people == d["offer"]["credits"] and set(people) <= set(row["ready"]),
                "Unmatched grant")
    require(issued == [r["lease"] for r in calls] and [lease[1] for lease in issued] == roles
            and len(events("model_reply")) == len(calls), "Leases do not match requests")
    require(sum(e["action"] == "invalid" for e in ledger) == int(retry), "Unexpected rejection")
    expected = [json.loads(msg["text"])["action"] for role in ["left","right"]
                for msg in script.get(role,[])]
    require([e["action"] for e in events("intent")] == expected, "Unexpected worker action")
    require(len(events("launched")) == (1 if solo or case == "invalid-only" else 2),
            "Repeated or missing command")

    # Check every delivered evidence item against the audience recorded at production.
    evidence = {e["ref"]:e for e in events("evidence")}
    packets = []
    contexts = events("context")
    for pos,(call,context) in enumerate(zip(calls, contexts, strict=True)):
        role = call["role"]
        messages = read(folder/(call["id"]+".json"))
        packet = json.loads(messages[2]["content"])
        header = packet.get("board", packet)
        ids = context["projection"]["ids"]
        require(call["id"] == context["request"] and messages[1]["content"] == GOAL
                and header["allocation"]["issued"] == [role]
                and all(name in header["guide"] for name in ("share+revise", "inspect+revise"))
                and len(ids) == len(messages)-3, "Wrong brief")
        if pos:
            active = (DIRECT if pos == 1 or (pos == 2 and role == "left" and not solo)
                      else SELF if solo else REVISED)
            require(packet["policy"] == active, "Stale policy")
        for key in ids:
            record = evidence[key]
            require(role in record["readers"] and record["seconds"] < call["seconds"],
                    "Unauthorized or future evidence")
        packets.append([json.loads(m["content"]) for m in messages[3:]])
    if retry:
        diag, = [e for e in evidence.values() if e["category"] == "diagnostic"]
        reason, = [r["decision"]["error"] for r in orders if r["decision"]["status"] == "invalid"]
        require(diag["readers"] == ["left"] and reason and packets[2]
                and packets[2][0].get("reason") == reason
                and diag["ref"] in contexts[2]["projection"]["ids"]
                and not any("reason" in item for packet in packets[3:] for item in packet),
                "Missing or leaked rejection")

    overlap = None
    if case != "invalid-only":
        start, = events("launched","left")
        shell, = [r for r in events("effect","left") if r["instruction"]["op"] == "shell"]
        readers = ["left"] if private else CREW
        require(shell["instruction"]["readers"] == readers, "Wrong audience")
        action, = [r for r in events("receipt","left") if r["op"] == "intent"
                   and r["value"] == expected[0]]
        pending = dict(action["pending"])
        require(pending["left"] == shell["ticket"] and ("order" in pending) == combined,
                "Missing or spurious second arm")
        decision = events("order","left")[0]
        end, = events("withdraw" if held else "output","left")
        if combined:
            require(start["seconds"] <= decision["seconds"] < end["seconds"]
                    and "left" not in decision["ready"]
                    and "left" not in decision["decision"]["observations"]["roster"]["ready"]
                    and all(not (start["seconds"] < req["seconds"] < end["seconds"])
                            for req in events("model_request","left")), "Regranted a busy workspace")
            if solo:
                require(not decision["decision"]["issued"] and calls[-1]["seconds"] > end["seconds"],
                        "Sender did not wait")
            if not (solo or retry):
                peer = events("model_request","right")[0]
                overlap = end["seconds"]-peer["seconds"]
                require(0 < overlap and not packets[2], "No independent progress")
        else:
            require(end["seconds"] < calls[2]["seconds"] < decision["seconds"],
                    "Separate revision happened too early")
        if held:
            released, = events("released","left")
            require(end["ticket"] == shell["ticket"] and end["op"] == "shell"
                    and not events("output","left") and not events("evidence","left")
                    and events("checked")[0]["seconds"] < end["seconds"] < released["seconds"],
                    "Incorrect withdrawal")
        else:
            ref = end["ref"]
            require(evidence[ref]["readers"] == readers and not events("withdraw"), "Wrong visibility")
            if private:
                require(end["seconds"]-start["seconds"] >= DELAY
                        and ref not in contexts[-1]["projection"]["ids"], "Private probe missed or leaked")
            else:
                require(ref in contexts[-1]["projection"]["ids"]
                        and any(m.get("worker") == "left" and m.get("exit") == 0 for m in packets[-1]),
                        "Shared observation missed")

    check, = events("checked")
    promotion, = events("promoted")
    proof, = events("verified")
    patch = (folder/"model.patch").read_bytes()
    require(check["passed"] and winner == check["role"] == promotion["role"]
            and sha256(patch).hexdigest() == check["digest"] == promotion["digest"] == result["patch"]
            and result["product"] == 42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and result["support"] == 3 and proof["proof"] == {"status":"verified", "premise-count":3, "cancel":[]}
            and check["seconds"] < promotion["seconds"] < proof["seconds"] < result["wall"]
            and ledger[-1]["sealed"] and ledger[-1]["action"] == "verified", "Bad delivery")
    return dict(calls=len(calls), events=len(rows), leases=len(ledger), orders=len(orders), first=calls[1]["seconds"],
                peer=None if solo else events("model_request","right")[0]["seconds"],
                overlap=overlap, policy=cost, proof=proof["seconds"], wall=result["wall"])


def audit(folder):
    results = {case:verify(folder/case, case) for case in CASES}
    require(len({(folder/case/"model.patch").read_bytes() for case in CASES}) == 1, "Different products")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
