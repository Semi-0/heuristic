"""Make a fixed pair of offline policy checks from saved observations."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from portfolio_source import installed


def inputs(events, order):
    with events.open() as f:
        opening, launch, receipt = [e["decision"]["observations"]
                                    for e in map(json.loads, f) if e["kind"] == "order"]
    request = {"team": [], "credits": [], "wake-ms": 0, "brief": {"watch-direct": True}}
    cases = []

    def case(label, board, origin=opening, offer=request):
        cases.append(dict(label=label, input=dict(board=board, origin=origin, offer=offer)))

    case("launch", launch)
    case("receipt", receipt)
    case("repeat", receipt)
    for name in ("pause", "resume", "focus", "hint", "interrupt", "stop", "refuted", "worker"):
        b = deepcopy(receipt)
        b["turn"] += 1
        b["measurements"]["save-clock"][3] = 100000
        if name == "resume":
            b["measurements"]["save-state"][3] = 1
        if name in ("interrupt", "focus"):
            b["busy"] = 1
            b["roster"].update(running=["late"], ready=[])
        source = "late" if name in ("refuted", "worker") else "architect"
        kind = {"worker": "signal-stop-late", "refuted": "refutation"}.get(name, f"signal-{name}-late")
        b["timeline"].append(dict(id=2, source=source, kind=kind, ms=b["clock"]["elapsed-ms"]))
        case(name, b)
    # The author requests one slot on a two-slot board. A second offer
    # changes the requested team with the accepted clock registers intact.
    exp = json.loads(order.read_text())["experiment"]
    roles = exp["monitor"]["owners"]
    guard = {"turn": 2, "capacity": 2, "remaining": 2, "calls-free": 2, "busy": 0,
             "focus": 1, "draining": 0, "unconfirmed": 0,
             "clock": {"elapsed-ms": 0, "remaining-ms": 7200000, "workers": {k: {} for k in roles}},
             "roster": {"authors": roles, "ready": roles, "goals": roles, "running": [],
                        "withdrawn": [], "repair": [], "done": []},
             "timeline": exp["events"]}
    case("guard", guard, guard,
         {"team": ["right"], "credits": ["right"], "wake-ms": 0, "brief": exp["brief"]})
    next_board = deepcopy(guard)
    next_board.update(turn=3, remaining=1, measurements={k: v for k, v in exp["monitor"].items()
                                                        if k.startswith("save-")})
    next_board["calls-free"] = 1
    next_board["clock"].update({"elapsed-ms": 1000, "remaining-ms": 7199000})
    case("reassign", next_board, guard, {"team": ["left"], "credits": ["left"], "wake-ms": 0})
    case("return", receipt)
    return cases


if __name__ == "__main__":
    events, order, out = map(Path, sys.argv[1:])
    for name in ("arrival", "prepared"):
        with (out / (name + ".json")).open("x") as f:
            json.dump(dict(assembly=installed(name)["assembly"]), f)
    with (out / "cases.json").open("x") as f:
        json.dump(inputs(events, order), f)
