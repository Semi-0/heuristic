"""Join the two controlled ledgers with their archived observation and reader inputs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit_deferred_review import check, load, rows


def ledger(path, start, failure, queued):
    records = rows(path)
    check(records[-1] == {"status": "closed"}, "Ledger left open")
    steps = [r for r in records if "case" in r]
    labels = ["return", "rejection", "pending", "yield"]
    check([r["case"] for r in steps] == labels + ([] if queued else ["timer"]) +
          ["redirect", "repeat"], "Wrong observation sequence")
    begin, arrival, wait, free = steps[:4]
    review, redirect, stable = steps[-3:]
    for observed, recorded in ((begin, start), (arrival, failure)):
        check(observed["at"] == recorded["clock"]["elapsed-ms"]
              and observed["sample"]["timeline"] == recorded["timeline"], "Wrong source observation")
    check(begin["sample"]["measurements"] == start["measurements"], "Different opening")
    check(begin["issued"] == ["architect", "right"] and arrival["held"] == wait["held"] ==
          {"architect": begin["held"]["architect"]}, "Older planner displaced")
    check([r["clock"][0] for r in steps[:4]] == [1, 2, 2, 2], "Event cursor mismatch")
    due = arrival["at"] if queued else begin["clock"][2]
    check(arrival["clock"][2] == wait["clock"][2] == due and wait["at"] == 47000,
          "Review deadline not preserved")
    check(free["at"] == 50000 and free["sample"]["busy"] == 0, "Invalid release")
    if not queued:
        check(not free["issued"] and free["reply"]["alarm"] and
              free["at"] + free["reply"]["plan"]["wake-ms"] == review["at"] == due,
              "Old timer not reached")
    check(all(r["states"][1] == "paused" for r in steps[1:-2]), "Worker did not pause")
    check(all(r["reply"]["brief"]["save-due-ms"][1] == begin["reply"]["brief"]["save-due-ms"][1]
              for r in steps[:-2]), "Deadline changed before redirection")
    check(review["issued"] == ["architect"] and review["reply"]["brief"]["question"]
          and redirect["issued"] == ["right"] and not stable["issued"]
          and stable["held"] == redirect["held"] and redirect["at"] == review["at"] + 1000
          and all(r["states"][1] == "active" and
                  r["reply"]["brief"]["save-due-ms"][1] == redirect["at"] + 300000
                  for r in (redirect, stable)), "Missing or repeated redirection")
    held = {}
    remaining = begin["sample"]["remaining"]
    for row in records[:-1]:
        if "case" in row:
            check(row["status"] == "scheduled" and not row["cancel"], "Unexpected order")
            check(row["sample"]["busy"] == len(held) and
                  row["sample"]["remaining"] == remaining, "Wrong capacity or budget")
            for role in row["issued"]:
                check(role not in held, "Duplicate lease")
                held[role] = row["held"][role]
                remaining -= 1
            check(held == row["held"] and remaining == row["remaining"], "Accounting mismatch")
        else:
            check(row["status"] == "accepted" and held.pop(row["request"][1]) == row["request"],
                  "Unrecognized settlement")
    check(not held and remaining == 4 and [r["value"] for r in records if "value" in r] ==
          ["submit", "yield", "focus", "next-step"], "Incorrect reply or unclosed lease")
    return dict(review_ms=review["at"], delay_ms=review["at"]-free["at"],
                redirect_ms=redirect["at"], grants=begin["sample"]["remaining"]-remaining)


def audit(root, earlier, archive):
    for name in ("before", "after", "context", "controls"):
        end = load(root / (name+"-watchdog.json"))
        first = (root / (name+".log")).read_text().splitlines()[0]
        check("lain-test-"+end["token"]+".service" in first and end["finished"]
              and end["exit"] == 0 and not end["interrupted"] and not end["signals"], name)
    a, b = [load(d / "frozen.json") for d in (earlier, root)]
    check([k for k in a if a[k] != b[k]] == ["settings"] and
          {k for k in a["settings"] if a["settings"][k] != b["settings"][k]} == {"assembly", "policy"}
          and len(b["pairs"]) == 10 and load(root / "bindings.json") == load(earlier / "bindings.json"),
          "Endpoint changed beyond policy")
    reference = rows(earlier / "controls.jsonl")[1:]
    prepared, *cases = rows(root / "controls.jsonl")
    check(prepared["resource"] == b["settings"]["assembly"]["offer"] ==
          load(root / "inputs.json")["offer"], "Offer mismatch")
    check(len(reference) == 23 and len(cases) == 31 and
          load(root / "cases.json")[:23] == load(earlier / "cases.json"), "Control input mismatch")
    for old, new in zip(reference, cases):
        check(old["case"] == new["case"] and old["decision"] == new["decision"], old["case"])
    expected = [
        ("ordinary-due", 1, 208000, [], "active"),
        ("urgent-due", 2, 147528, [], "paused"),
        ("multiple", 3, 44186, [], "paused"),
        ("release-rolled", 10, 110000, ["architect"], "paused"),
        ("exhausted", 2, 50000, [], "paused"),
        ("occupied", 2, 50000, [], "paused"),
        ("last-call", 2, 130000, ["architect"], "paused"),
        ("progress-only", 2, 44186, ["right"], "active")]
    for r, target in zip(cases[23:], expected, strict=True):
        reply = r["decision"]
        brief = reply["brief"]
        cursor, _, due, _ = brief["save-clock"]
        check((r["case"], cursor, due, reply["plan"]["credits"], brief["states"][1]) ==
              target, r["case"])
    events = rows(archive / "events.jsonl")
    start, failed = [r["decision"]["observations"] for r in events if r["kind"] == "order"][2:4]
    digest = next(r["digest"] for r in events if r["kind"] == "backjump")
    check(failed["timeline"][-1]["kind"] == "refutation", "Wrong event")
    result = {name: ledger(root / (name+".jsonl"), start, failed, name == "after")
              for name in ("before", "after")}
    entries = load(root / "context-input.json")["entries"]
    for row, item in zip([r for r in events if r["kind"] == "archive"][:3], entries, strict=True):
        raw = (archive / "memory" / row["memory"]).read_bytes()
        check(sha256(raw).hexdigest() == row["memory"] and json.loads(raw) == item, "Archive mismatch")
    check(entries[-1]["id"] == digest, "Missing support")
    first, second = load(root / "context.json")
    check(first["clock-ms"] == start["clock"]["elapsed-ms"] and first["ids"] == ["turn-1"]
          and not first["observed"] and second["clock-ms"] == result["after"]["review_ms"]
          and second["ids"] == ["turn-1", digest] and second["observed"] == [digest]
          and all(r["status"] == "ready" and r["private-excluded"] and r["verbatim"]
                  and r["question-last"] and r["reserve"] == 1536 for r in (first, second)),
          "Wrong context")
    return dict(result, unchanged=len(reference), boundaries=len(expected),
                observed=digest, provider_calls=0, clock="controlled")


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2))
