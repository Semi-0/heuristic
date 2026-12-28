"""Audit an author changing the graph without replacing its source or event cursor."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import document
from audit_tracked import TASKS, verify
from evolving_control import PROGRAM, replies
from observe_pilot import project
from portfolio_source import installed
from task_adapter import require

REPLACEMENT = [
    TASKS[1],
    dict(TASKS[0], brief="Recheck the input directly"),
    dict(TASKS[3], needs=["value", "unit"]),
]
NAMES = {"value":"Input", "unit":"Unit", "derived":"Confirmation", "product":"Product"}
LABELS = {"direct":"First candidate passes", "fixed":"Repair on the original graph",
          "repair":"Replace the confirmation path", "evict":"Replace after the reports leave view"}


def recording(path, case):
    if case == "fixed":
        events, times = verify(path, "repair")
    else:
        events, times = verify(path, case, source=PROGRAM, scripted=replies, after=REPLACEMENT)
    digest = sha256(installed("open")["library"].encode()).hexdigest()
    view = project([{k:v for k,v in event.items() if k != "usage"} for event in events], 0)
    require(all("source" not in row and "brief" not in row for row in view), "Source in feed")
    orders = [(i,e) for i,e in enumerate(view) if e["k"] == "order"]
    raw = [e for e in events if e["kind"] == "order"]
    first = min(e["seconds"] for e in events if e["kind"] == "model_reply" and e["role"] != "architect")
    starts = [e["role"] for e in events if e["kind"] == "model_request" and e["seconds"] < first]
    require(starts == ["architect","left","right"], "Expected both readers before either reply")
    expected_guide, = [e["instruction"]["plan"]["guide"] for e in events
                       if e["kind"] == "effect" and e["instruction"]["op"] == "split"]
    require(isinstance(expected_guide,str) and "plan:evolve-goals" in expected_guide, "Missing author interface")
    for e in events:
        if e["kind"] == "model_request":
            header = json.loads(json.loads((path/(e["id"]+".json")).read_text())[2]["content"])
            guide = header.get("board",header)["guide"]
            require(guide == expected_guide, "Worker guide changed in transit")
    for (i,row), event in zip(orders, raw, strict=True):
        if event["source"]:
            require(event["library_sha256"] == digest, "Library changed")
            row["source"] = event["source"]
        tasks = event["decision"].get("agenda",{}).get("tasks",[])
        for task, step in zip(row.get("goals",[]), tasks, strict=True):
            task["name"] = NAMES[step["id"]]
    edits = [j for j,(_,r) in enumerate(orders) if "graphEdit" in r]
    require(edits == (times["withdrawn"] if case in ("repair","evict") else []), "Unexpected graph change")
    times["author"] = raw[1]["elapsed"]
    if times["withdrawn"]:
        j, = times["withdrawn"]
        i,row = orders[j]
        require(row["priorAgenda"] == orders[j-1][0] and view[row["recentJump"]]["k"]=="backjump",
                "Broken links to previous agenda or failed check")
        if edits:
            require(row["graphEdit"] == dict(added=[],removed=[2],changed=[1,2],kept=[0],lost=[])
                    and row["goals"][0]["state"]=="reported" and row["goals"][1]["state"]=="open"
                    and row["goals"][2]["state"]=="blocked", "Stale proof or task identity")
        else:
            require(row["withdrawnReports"] == [0,2], "Incorrect withdrawal")
        times.update(event=i+1, previous=row["priorAgenda"]+1, backjump=row["recentJump"]+1,
                     recovery=raw[j]["elapsed"])
    return times, dict(label=LABELS[case], client="ddb", events=view, calls=times["calls"],
                       proof=round(1000*times["proof"]), wall=round(1000*times["wall"]),
                       cost=round(1000*times["policy"]))


def compare(root):
    results, arms, patches = {}, [], set()
    for i,case in enumerate(LABELS,1):
        results[case], arm = recording(root/case, case)
        patches.add((root/case/"model.patch").read_bytes())
        arms.append(dict(pair=i, **arm))
    require(len(patches)==1, "Different products")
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
