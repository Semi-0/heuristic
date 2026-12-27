"""Prepare offline planner turns from one recorded rejection and a controlled ledger.

PYTHONPATH points at the staged observatory. Nothing is sent to a solver.
"""
from pathlib import Path
import json
import sys
import time

from dialogue import worker_turn
from effect_port import ObservationWindow
from journal_tree import Memory
from portfolio_ports import bind
from solve_session import SolveSession


class Capture:
    start_turn = SolveSession.start_turn
    counted = True
    reviewers = {}
    revisions = 0

    def __init__(self, source, memory, assembly):
        self.incumbent, self.memory = source, memory
        self.send = bind(self.capture, assembly)

    def capture(self, op, *, lease, call):
        assert op == "start" and lease[1] == "architect"
        self.turn = call["turn"]
        return {"status": "ready"}

    def _start(self, role, uid, deadline, *, turn):
        return self.send("start", lease=self.lease, call=dict(turn=turn))


def inputs(archive, root):
    rows = {r["case"]: r for r in map(json.loads, (root / "after.jsonl").open()) if "case" in r}
    history = list(map(json.loads, (archive / "events.jsonl").read_text().splitlines()))
    request = next(r for r in history if r["kind"] == "model_request" and r["purpose"] == "consult")
    messages = json.loads((archive / (request["id"] + ".json")).read_text())
    jump = next(r for r in history if r["kind"] == "backjump")
    evidence = [r for r in history if r["kind"] == "archive" and r["seconds"] < request["seconds"]]
    assert len(evidence) == 3 and evidence[-1]["receipt"]["id"] == jump["digest"]
    memory = Memory(archive)
    assembly = json.loads((root / "policy.json").read_text())["assembly"]
    plan = json.loads((root / "inputs.json").read_text())["initial"]
    solve = Capture(plan, memory, assembly)
    frames = []
    for case in ("return", "yield"):
        r = rows[case]
        board, reply = r["sample"], r["reply"]
        for item in evidence:
            key = item["receipt"]["id"]
            if item["seconds"] * 1000 <= r["at"] and key not in memory.entries:
                memory.index(key, item["memory"])
        assert len(memory.entries) == (2 if case == "return" else 3)
        window = ObservationWindow()
        window.rows.clear()
        window.rows.extend(board["timeline"])
        packet = window.feedback(dict(reply, observations=board), time.monotonic_ns())
        packet["order_ms"] = sum(reply["phases-ns"][k] for k in ("result", "transform")) // 1000000
        issued = r["issued"]
        outputs = {o["role"]: o for o in reply["outputs"] if o["role"] in issued}
        grant = dict(capacity=board["capacity"], busy_before=board["busy"],
                     running_before=board["roster"]["running"], draining_before=board["draining"],
                     issued=issued, idle_after=board["capacity"] - board["busy"] - len(issued),
                     output_limits={k: o["tokens"] for k, o in outputs.items()},
                     thinking_limits={k: o["thinking"] for k, o in outputs.items()},
                     json_objects=[k for k, o in outputs.items() if o["json-object"]])
        solve.remaining, solve.lease = r["remaining"], r["held"]["architect"]
        roles = board["roster"]["authors"]
        worker_turn(solve, "architect", case, None, goal=messages[1]["content"],
                    board=dict(board, experiment=packet, allocation=grant), purpose="consult",
                    limit=131072, feedback="observed", review_peers=roles)
        turn = dict(solve.turn, remaining=r["remaining"], output=grant["output_limits"]["architect"])
        header = json.loads(turn["updates"][0]["content"])
        assert header["policy"] == plan and header["plan_reference"] == assembly["review"]
        assert header["history"]["recent"] == memory.refs("architect")
        assert header["clock"]["elapsed-ms"] == r["at"]
        assert turn["pins"] == [] and turn["after"][0]["content"].endswith(reply["brief"]["question"])
        frames.append(dict(label=case, turn=turn))
    entries = list(memory.entries.values())
    assert [r["kind"] for r in entries] == ["dispatch", "shell", "refutation"]
    assert messages[3]["content"] == entries[0]["text"] and messages[4]["content"] == entries[2]["text"]
    assert "architect" not in entries[1]["readers"]
    return dict(roles=[*roles, "architect"], entries=entries, frames=frames)


if __name__ == "__main__":
    archive, root = map(Path, sys.argv[1:])
    result = inputs(archive, root)
    with (root / "context-input.json").open("x") as out:
        json.dump(result, out)
