"""Audit the archived controls, not live inference or solution times."""
from pathlib import Path
import json
import re
import sys

from audit_deferred_review import check, load, rows
from audit_review_queue import ledger


def runtime(base, label):
    end = load(base / (label + "-watchdog.json"))
    log = (base / (label + ".log")).read_text()
    check("lain-test-" + end["token"] + ".service" in log.splitlines()[0] and
          end["finished"] and not end["interrupted"] and not end["signals"] and end["exit"] == 0,
          label)
    m = re.search(r"^Service runtime: (?:(\d+)min )?([0-9.]+)s$", log, re.M)
    return 60 * int(m[1] or 0) + float(m[2])


def decisions(path):
    events = rows(path)
    for r in events:
        if "reply" in r:
            r["reply"].pop("phases-ns")
            r["reply"].pop("reused", None)
    return events


def phases(base, label):
    replies = [r["reply"] for r in rows(base / (label + ".jsonl")) if "reply" in r]
    check(len(replies) == 6, "Expected six observations")
    ns = [r["phases-ns"] for r in replies]
    check(all(0 <= r["connect"] <= r["extend"] <= r["result"] for r in ns), "Invalid phase nesting")
    seconds = {k: round(sum(r[k] for r in ns) / 1e9, 6)
               for k in ("connect", "extend", "result", "transform")}
    seconds["wall"] = runtime(base, label)
    seconds["other"] = round(seconds["wall"] - seconds["result"] - seconds["transform"], 6)
    return dict(seconds=seconds, reused=sum(r["reused"] for r in replies))


def compare(intermediate, earlier, deferred, evidence):
    for name in ("profile", "flow/two", "rows", "sibling", "custom"):
        runtime(intermediate, name)
    for name in ("late", "both"):
        end = load(intermediate / (name + "-watchdog.json"))
        log = (intermediate / (name + ".log")).read_text()
        check("lain-test-" + end["token"] + ".service" in log.splitlines()[0] and
              end["finished"] and not end["interrupted"] and end["exit"] == 1, name)
    root = intermediate / "final"
    for name in ("both", "sibling"):
        runtime(root, name)
    a, b = [load(p / "inputs.json") for p in (earlier / "custom", root)]
    check(a["library"] != b["library"] and dict(a, library=b["library"]) == b,
          "Controller or offer changed")
    old, new = [load(d / "frozen.json") for d in (earlier, root)]
    check(len(new["pairs"]) == 10 and dict(old, settings=new["settings"]) == new and
          {k for k in old["settings"] if old["settings"][k] != new["settings"][k]}
          == {"assembly", "policy"}, "Assignments or limits changed")
    check(new["settings"]["assembly"]["offer"] == b["offer"] and
          (root / "bindings.json").read_bytes() == (earlier / "bindings.json").read_bytes()
          and len(load(root / "bindings.json")) == 20, "Mocked endpoints changed")
    check(decisions(earlier / "custom/native.jsonl") == decisions(intermediate / "custom.jsonl") ==
          decisions(root / "custom.jsonl"),
          "Custom decision changed")
    start, failed = [r["decision"]["observations"] for r in rows(evidence / "events.jsonl")
                     if r["kind"] == "order"][2:4]
    grants = ledger(root / "custom.jsonl", start, failed, True)
    branches = load(root / "both.json")
    check(branches["plus"] == [4, 10, 4] and branches["minus"] == [4, 8, 0],
          "Different functions were not locally bound")
    check(branches["root"] == "pending" and branches["empty"] == [], "Unresolved parent changed")
    for key, x in (("first", 12), ("second", 19)):
        check(branches[key] == [dict(item=v, index=i, label=6) for i, v in enumerate([x, 7, x])], key)
    sibling = decisions(root / "sibling.jsonl")
    check(sibling == decisions(intermediate / "sibling.jsonl") == decisions(deferred / "native.jsonl"),
          "Deadline decision changed")
    orders = [r for r in sibling if "reply" in r]
    check(len(orders) == 7 and all(r["held"]["right"] == orders[0]["held"]["right"] for r in orders)
          and orders[2]["cancel"] == [orders[0]["held"]["left"]]
          and orders[5]["issued"] == ["late"] and not orders[6]["issued"]
          and sibling[-1] == {"status": "closed"}, "Independent lease or reassignment")
    old = phases(earlier / "custom", "native")
    new = phases(root, "custom")
    saved = {k: round(v - new["seconds"][k], 6) for k, v in old["seconds"].items()}
    return dict(before=old, after=new, saved_seconds=saved, ledger=grants,
                other_decisions=len(orders), wall_percent=round(100*saved["wall"]/old["seconds"]["wall"], 2))


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
