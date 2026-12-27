"""Reconcile Lain worker grants and temporary patch checks with archived Flash sources."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from plan_transfer import inputs, load, patch, require


def reconcile(archive, root, name):
    token = (root / f"{name}.log").read_text().split("lain-test-", 1)[1].split(".service", 1)[0]
    receipt = load(root / f"{name}-watchdog.json")
    require(receipt["token"] == token and receipt["finished"] and not receipt["interrupted"]
            and not receipt["signals"] and receipt["exit"] == 0, "Watchdog did not finish cleanly")
    cases, history = inputs(archive)
    by_id = {c["donor"]: c for c in cases}
    require(load(root / "inputs.json") == [{k: c[k] for k in ("donor", "board", "direct")}
                                           for c in cases], "Different input cases")
    records = [json.loads(line) for line in (root / f"{name}.jsonl").read_text().splitlines()]
    result = []
    for target in (4, 5):
        original = history["pairs"][target-1]["checkpoint"]
        source, opening, reject, revised, rolled, passing, done, close = [
            row for row in records if row.get("target") == target]
        donors = [2, target-1]
        programs = [by_id[i]["direct"] for i in donors]
        body = " ".join("(let-cell [plan]\n" + p + "\nplan)" for p in programs)
        require(source["source"] == f"(define plan (plan:parallel {body}))", "Source changed")
        board = by_id[target]["board"]
        require(opening["sample"]["timeline"] == board["timeline"]
                and opening["sample"]["clock"] == board["clock"]
                and opening["sample"]["roster"] == dict(board["roster"], consultants=[]),
                "Opening evidence changed")
        prior = patch(target-1, "right")
        require(not prior["passed"] and prior["digest"] == original["firstDigest"], "Different prior")
        roles = ["tool", "late"]
        require(opening["issued"] == roles == opening["reply"]["plan"]["credits"]
                and set(opening["held"]) == set(roles), "Expected concurrent grants")
        failed, winner = reject["value"], passing["value"]
        require({failed["role"], winner["role"]} == set(roles), "Incorrect workers")
        for record, passed in ((reject, False), (passing, True)):
            value = record["value"]
            role = value["role"]
            expect = patch(target-1, role)
            require(record["status"] == "accepted" and record["request"] == opening["held"][role]
                    and expect == {k: value[k] for k in expect} and value["passed"] is passed
                    and value["finish"] > value["start"], "Unmatched request or verifier result")
        overlap = max(0, min(winner["finish"], failed["finish"]) - max(winner["start"], failed["start"]))
        success = winner["role"]
        held = {success: opening["held"][success]}
        event = revised["sample"]["timeline"][-1]
        require(event["source"] == failed["role"] and event["kind"] == "refutation"
                and not revised["reply"].get("resample") and rolled["reply"]["resample"]
                and [r["id"] for r in rolled["sample"]["timeline"]] == list(range(4, 12))
                and all(r["kind"] == "timer" for r in rolled["sample"]["timeline"]),
                "Missing refutation, continuation or rollover")
        for row in (opening, revised, rolled):
            require(row["status"] == "scheduled" and not row["cancel"]
                    and row["remaining"] == board["remaining"]-2
                    and row["due"][success] == board["clock"]["elapsed-ms"]+900000,
                    "Grant balance, cancellation or deadline changed")
        for row in (revised, rolled):
            require(failed["role"] in row["sample"]["roster"]["ready"]
                    and row["held"] == held and row["issued"] == row["reply"]["plan"]["credits"] == []
                    and row["reply"]["plan"]["team"] == [success], "Repeated or displaced request")
        require(original["verified"] and winner["digest"] == original["patch"]
                and done["held"] == held[success] and done["winner"] == success
                and done["overlap-ns"] == overlap and close["status"] == "closed", "Wrong terminal")
        result.append(dict(target=target, title=original["title"], donors=donors,
                           digests=[sha256(p.encode()).hexdigest() for p in programs],
                           requests=opening["held"], failed=failed["role"], winner=success,
                           verifierOverlapMs=overlap/1e6, patch=winner["digest"],
                           phases=[r["reply"]["phases-ns"] for r in (opening, revised, rolled)]))
    controls = records[16:]
    require([c["control"] for c in controls] ==
            ["duplicate", "one slot", "one call", "nested", "mixed", "mixed rolled",
             "reject inner alarm"], "Missing controls")
    for row, expected in zip(controls[:4], [["tool"], ["tool"], ["late"], ["tool", "late"]], strict=True):
        reply = row["reply"]
        deadlines = dict(zip(reply["brief"]["owners"], reply["brief"]["save-due-ms"], strict=True))
        require(reply["plan"]["team"] == reply["plan"]["credits"] == expected
                and {role for role, d in deadlines.items() if d} == set(expected), "Wrong controls")
    for row, repeated in zip(controls[4:6], (False, True), strict=True):
        require(row["reply"]["plan"]["credits"] == ["late"]
                and row["reply"].get("resample", False) is repeated, "Lost mixed continuation")
    require(controls[-1]["error"] and "plan" not in controls[-1]["reply"], "Alarm discarded")
    return dict(pairs=result, watchdog=token, controls=[r["control"] for r in controls])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("name")
    args = parser.parse_args()
    print(json.dumps(reconcile(args.archive, args.root, args.name), indent=2))
