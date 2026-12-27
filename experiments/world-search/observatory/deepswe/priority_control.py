"""Queue a known good submission while a sibling is being refuted.

Scripted completion transport only. Run once per installed assembly. For the
control, remove (dialogue:verify-first ...) in a private copy of open.lain.
Neither a real provider nor an official benchmark is used.
"""
import argparse
import json
import os
from pathlib import Path
import time

import question_control as q
from provider_control import require, save


class Barrier(q.control.Record):
    """Order the two scripted replies by receipts, independent of CPU speed."""
    def event(self, role, kind, **fields):
        uid = super().event(role, kind, **fields)
        if role == "tool" and kind == "model_request" and fields["purpose"] == "followup":
            (self.path/"tool-ready").touch(exist_ok=False)
        if role == "right" and kind == "checked" and not fields["passed"]:
            (self.path/"rejected").touch(exist_ok=False)
        return uid


def replies(i, arm, answer):
    edit = q.action("inspect", command="apply")
    submit = q.action("submit")
    return dict(architect=[dict(text='(define plan (plan:attempt 2 (data:vector "tool" "right")))')],
                right=[dict(edit, wait="tool-ready"), submit],
                tool=[edit, dict(submit, wait="rejected")])


def measure(path, priority):
    rows = [json.loads(line) for line in (path/"events.jsonl").read_text().splitlines()]
    def events(kind):
        return [r for r in rows if r["kind"] == kind]
    bad, good = events("checked")
    jump, = events("backjump")
    proof, = events("verified")
    require((bad["role"], bad["passed"], good["role"], good["passed"]) ==
            ("right", False, "tool", True) and jump["digest"] == bad["digest"]
            and jump["supports"] == 1 and proof["proof"]["premise-count"] == 3,
            "Expected one selective backjump and an independent proof")
    orders = events("order")
    reply = [r for r in events("model_reply") if r["role"] == "tool"][-1]
    action, = [r for r in events("intent") if r["role"] == "tool" and r["action"] == "submit"]
    before = [r for r in orders if jump["seconds"] < r["seconds"] < reply["seconds"]]
    between = [r for r in orders if reply["seconds"] < r["seconds"] < good["seconds"]]
    require(len(before) == 1 and before[0]["decision"]["status"] == "consume"
            and len(between) == int(not priority)
            and all(r["decision"].get("issued") == [] for r in between),
            "Did not exercise the expected deferred decision")
    return dict(proof=proof["seconds"], reply=reply["seconds"],
                until_intent=action["seconds"]-reply["seconds"],
                until_check=good["seconds"]-reply["seconds"], orders=len(orders),
                allocation=sum(r["elapsed"] for r in orders),
                intervening=sum(r["elapsed"] for r in between))


def main(path):
    path.mkdir(mode=0o700)
    program = (Path(__file__).parent/"open.lain").read_text()
    priority = "(dialogue:verify-first ports)" in program
    arm = "priority" if priority else "default"
    result = q.solve(path, q.dry_meter(), time.time()+180, 0, arm, delay=0,
                     participants=replies, record=Barrier, transport="agenda_transport.clj")
    save(path/"result.json", result)
    require(result["verified"] and result["grants"] == 5, "Unexpected work or result")
    stats = measure(path, priority)
    save(path/"timing.json", stats)
    print(result, stats, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    main(parser.parse_args().path.resolve())
