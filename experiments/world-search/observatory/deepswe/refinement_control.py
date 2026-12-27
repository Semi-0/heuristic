"""A worker adds two checks to a retained graph while a peer holds a lease."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

import agenda_control as control
from audit_finished import journal
from audit_incremental import continuations
from audit_open import journal_leases
from pilot_metrics import read
from task_adapter import require

ROOT = """(define value-step (job "value" (data:vector) (data:vector "left") "Share the value"))
(define unit-step (job "unit" (data:vector) (data:vector "right") "Establish the unit"))
(define final-step (job "product" (data:vector "value" "unit") (data:vector "tool") "Commit and submit"))
(define accepted (all-goals (all-goals value-step unit-step) final-step))"""

ASSIGN = """(define desk (network [row] (data:first (data:get row :owns))))"""

# A role's signal is a claim for a particular step. The final patch still
# passes the separate product check and clean checkout verification.
REPORTS = """(define reports
  (network [rows b]
    (define from-left (data:supersets rows (data:record :source "left")))
    (define from-right (data:supersets rows (data:record :source "right")))
    (define from-late (data:supersets rows (data:record :source "late")))
    (define kinds
      (data:concat (allocation:among (data:vector "signal-value") (data:column from-left :kind))
        (data:concat (allocation:among (data:vector "signal-read" "signal-unit") (data:column from-right :kind))
                     (allocation:among (data:vector "signal-format") (data:column from-late :kind)))))
    (data:values (data:record "signal-value" "value" "signal-unit" "unit"
                              "signal-read" "reading" "signal-format" "format") kinds)))
(define plan (plan:goals steps reports goals:in-order))"""

AUTHOR = "\n".join([ASSIGN, f"(define retain-strategy (strategy:fork strategy:prior {json.dumps(ROOT)}))",
                    "(define steps (goals:from retain-strategy desk))", REPORTS])

SPLIT = "\n".join([ASSIGN, """(define checks
  (agenda:both (agenda:task "reading" "right" (data:vector) "Share the unit")
               (agenda:task "format" "late" (data:vector) "Check the number format")))
(define steps (goals:refine (goals:from strategy:prior desk) "unit" checks))""", REPORTS])


def replies():
    def reply(action, wait=None, **fields):
        return dict(text=json.dumps(dict(action=action, **fields)), wait=wait)
    return dict(architect=[dict(text=AUTHOR)],
                left=[reply("share", command="measure-value", wait="right-revised"),
                      reply("signal", name="value")],
                right=[reply("revise", source=SPLIT), reply("share", command="measure-unit"),
                       reply("signal", name="read"), reply("signal", name="unit")],
                late=[reply("share", command="check-format"), reply("signal", name="format")],
                tool=[reply("inspect", command="commit-product"), reply("submit")])


class Measurements(control.Local):
    def launch(self, role, command):
        if (role, command) != ("late", "check-format"):
            return super().launch(role, command)
        require(role not in self.jobs, "Busy role")
        self.emit(role, "launched")
        value = (self.ids[role]/"unit").read_text().strip()
        require(value.isdecimal(), "Unexpected unit")
        self.jobs[role] = (0, b"decimal", b"")


def run(folder):
    control.exercise(folder, assembly="open", responses=replies, revisions=2,
                     workspaces=Measurements)


def verify(path):
    events = journal(path/"events.jsonl")
    continuations(events)
    ledger = journal_leases(path)
    require(ledger[-1]["sealed"] and ledger[-1]["remaining"] == 13, "Lease budget mismatch")
    require(read(path/"replies.json") == replies(), "Changed replies")
    result = read(path/"result.json")
    patch = (path/"model.patch").read_bytes()
    require(result["patch"] == sha256(patch).hexdigest() and result["calls"] == 11 and
            result["revisions"] == 2 and result["support"] == 3 and result["product"] == 42 and
            patch.endswith(b"@@ -0,0 +1 @@\n+42\n"), "Changed result")
    orders = [e for e in events if e["kind"] == "order"]
    initial = control.client("ddb", assembly="open").initial
    require([(e["role"], e["source"]) for e in orders if e["source"] is not None] ==
            [("goal", initial), ("architect", AUTHOR), ("right", SPLIT)], "Changed program")
    root, split = orders[1:3]
    require(root["decision"]["retained"] == [dict(op="load", source=ROOT)] and
            split["decision"]["observations"]["roster"]["running"] == ["left"] and
            [r["role"] for r in split["decision"]["issued"]] == ["right", "late"] and
            split["decision"]["idle"] == 1, "Missing split or pending peer")
    original = root["decision"]["agenda"]["tasks"]
    expanded = split["decision"]["agenda"]["tasks"]
    require([t["id"] for t in original] == ["value", "unit", "product"] and
            [t["id"] for t in expanded] == ["value", "reading", "format", "unit", "product"] and
            expanded[0] == original[0] and expanded[-1] == original[-1] and
            expanded[3] == dict(original[1], needs=["reading", "format"]) and
            all(t["parent"] == "unit" for t in expanded[1:3]), "Task dependencies changed")
    signals = {"value": ("left", "value"), "read": ("right", "reading"),
               "format": ("late", "format"), "unit": ("right", "unit")}
    claims, observed, requests, pending = set(), set(), {}, []
    active = None
    for e in events:
        role, kind = e["role"], e["kind"]
        if kind == "order":
            d = e["decision"]
            require(not pending and d["status"] == "scheduled" and not d["cancel"] and
                    "agenda" not in d["offer"], "Invalid or cancelled lease")
            pending = [entry["request"] for entry in d["issued"]]
            active = e["source"] or active
            view = d.get("agenda")
            if active != initial:
                tasks = original if active == AUTHOR else expanded
                opened = [t["id"] for t in tasks if t["id"] not in claims and set(t["needs"]) <= claims]
                require(view == dict(tasks=tasks, reported=[t["id"] for t in tasks if t["id"] in claims],
                                     open=opened), "Inaccurate subgoal feedback")
                require(all(g["role"] in {t["worker"] for t in tasks if t["id"] in opened}
                            for g in d["issued"]), "Granted a blocked task")
        elif kind == "model_request":
            require(pending and pending.pop(0) == e["lease"], "Wrong worker")
            requests[e["id"]] = role
            messages = read(path/(e["id"]+".json"))
            packet = json.loads(messages[2]["content"])
            header = packet.get("board", packet)
            feedback = header["experiment"]
            require(packet.get("active", packet.get("policy")) == active and
                    "goals:refine" in header["guide"] and feedback.get("agenda") == view and
                    feedback["events"] == d["observations"]["timeline"] and
                    feedback["retained"] == ([] if role == "architect" else [dict(op="load")]),
                    "Changed policy, retained source or task packet")
        elif kind == "output" and role != "tool":
            require(e["exit"] == 0 and role not in observed, "Repeated or failed measurement")
            observed.add(role)
        elif kind == "signal":
            actor, step = signals[e["name"]]
            require(actor == role and actor in observed and step not in claims, "Unsupported report")
            if step == "unit":
                require({"reading", "format"} <= claims, "Owner finished before children")
            claims.add(step)
    require(not pending and len(requests) == 11 and claims == {v[1] for v in signals.values()} and
            observed == {"left", "right", "late"}, "Incomplete measurements")
    left = next(key for key, role in requests.items() if role == "left")
    answer, = [e for e in events if e["kind"] == "model_reply" and e["request"] == left]
    require(answer["seconds"] > split["seconds"], "Independent request did not overlap split")
    proof, = [e for e in events if e["kind"] == "verified"]
    checked, = [e for e in events if e["kind"] == "checked"]
    promoted, = [e for e in events if e["kind"] == "promoted"]
    require(checked["passed"] and checked["role"] == promoted["role"] == "tool" and
            checked["digest"] == promoted["digest"] == result["patch"] and
            proof["proof"]["premise-count"] == 3 and proof["seconds"] <= result["wall"],
            "Proof does not match product")
    return events, dict(calls=len(requests), wall=round(1000*result["wall"]),
                        proof=round(1000*proof["seconds"]),
                        cost=round(1000*sum(e["elapsed"] for e in orders)))


def replay(events, summary):
    from alongside_replay import document
    from observe_pilot import project

    rows = project([{k: v for k, v in e.items() if k != "usage"} for e in events], 0)
    for row in rows:
        if row["k"] == "order" and row["r"] in ("architect", "right"):
            row["source"] = AUTHOR if row["r"] == "architect" else SPLIT
        if "goals" in row:
            names = (["Value", "Unit", "Product"] if len(row["goals"]) == 3 else
                     ["Value", "Reading", "Format", "Unit", "Product"])
            for step, name in zip(row["goals"], names, strict=True):
                step["name"] = name
    return document([dict(pair=1, client="ddb", label="A worker splits the unit check",
                          events=rows, **summary)])


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if not args.audit:
        run(args.folder)
    events, summary = verify(args.folder)
    if args.replay:
        args.replay.write_text(replay(events, summary))
    print(summary)
