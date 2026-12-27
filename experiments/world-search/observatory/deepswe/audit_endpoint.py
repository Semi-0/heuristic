"""Audit different scripted plans through the same default worker interface."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import document, recording
from audit_finished import journal
from audit_open import verify
from check_grader import require
from pilot import client, read, settings

CASES = {"direct":"One worker", "recover":"Recover after rejection",
         "roster":"All available workers", "compose":"Worker revises the plan"}


def compare(root):
    package = client("ddb")
    require(settings(package) == settings(assembly="open") == read(root/"open.json")["settings"],
            "Unexpected default package")
    library = sha256(package.library.encode()).hexdigest()
    results, arms, patches = {}, [], set()
    for case, label in CASES.items():
        path = root/case
        stats = verify(path, case)
        patches.add((path/"model.patch").read_bytes())
        orders = [e for e in journal(path/"events.jsonl") if e["kind"] == "order"]
        for order in orders:
            require(order.get("library_sha256") == (library if order["source"] else None),
                    "Wrong library")
        arm = recording(root, case, stats, label=label)
        view = arm["events"]
        signals = [i for i,e in enumerate(view) if e.get("action") == "signal"]
        received = [e for e in view if "signalActions" in e]
        if case == "compose":
            require(len(signals) == 1 and view[signals[0]]["r"] == "right" and
                    [e["granted"] for e in received] == [["late","tool"],["tool"]] and
                    all(e["signalActions"] == signals for e in received), "Signal links disagree")
        else:
            require(not signals and not received, "Spurious signal")
        results[case] = dict(stats, author_order=orders[1]["elapsed"],
                             signals=[i+1 for i in signals],
                             boards=[i+1 for i,e in enumerate(view) if "signalActions" in e])
        arms.append(dict(pair=len(arms)+1, **arm))
    require(len(patches) == 1, "Changed product")
    return results, document(arms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    summary, page = compare(args.folder)
    if args.replay:
        args.replay.write_text(page)
    print(json.dumps(summary, indent=2))
