"""Compare serialized and parallel counted setup from completed local journals only."""
import argparse
import json
from pathlib import Path

from alongside_replay import recording, document
from audit_endpoint import CASES, compare as audit_endpoint
from audit_finished import journal
from check_grader import require


def semantic(order):
    """Keep every dispatch and evidence field except measured intervals."""
    decision = order["decision"]
    result = {k:v for k,v in decision.items() if k not in ("preparation","phases-ns")}
    board = dict(result["observations"])
    board.pop("clock")
    board.pop("previous-ms")
    board["timeline"] = [{k:v for k,v in row.items() if k != "ms"} for row in board["timeline"]]
    return dict(result, observations=board, source=order["source"], role=order["role"])


def measure(root, case, parallel, stats, *, label=None):
    rows = journal(root/case/"events.jsonl")
    def events(kind):
        return [r for r in rows if r["kind"] == kind]
    runtime, = events("runtime")
    opened, = events("opening")
    prepared, = events("preparation")
    author, first = events("model_request")[:2]
    orders = events("order")
    order = orders[0]
    prep = prepared["timing"]
    timing = order["decision"]["preparation"]
    require(runtime["fresh"] is True and runtime["seconds"] < opened["seconds"] <
            prepared["seconds"] < order["seconds"]-order["elapsed"] <= order["seconds"] <=
            author["seconds"] < first["seconds"], "Unordered opening")
    require(timing["reserved"] is True and prep["reserved"] is True and
            [i for i,o in enumerate(orders) if "preparation" in o["decision"]] == [0] and
            ("preparing-turns" in prep) == parallel and ("turns-ns" in prep) != parallel and
            ("turns-ns" in timing) == parallel and ("turn-wait-ns" in timing) == parallel,
            "Different preparation")
    program = sum(opened["timing"][k] for k in ("configure","prepare","sample")) / 1e9
    port = prep["open-ns"]/1e9
    duration = (timing if parallel else prep)["turns-ns"]/1e9
    wait = timing.get("turn-wait-ns",0)/1e9
    startup = timing["startup-ns"]/1e9
    phases = order["decision"]["phases-ns"]
    evaluation = sum(phases[k] for k in ("world","bindings","source","result"))/1e9
    other = order["elapsed"]-startup-evaluation-wait
    split, = [e for e in events("effect") if e["instruction"]["op"]=="split"]
    latest = order if parallel else prepared
    require(0 < runtime["elapsed"] <= runtime["seconds"] and
            0 < program <= opened["seconds"]-runtime["seconds"] and
            split["seconds"] < prepared["seconds"] and
            0 < duration <= latest["seconds"]-split["seconds"]-port and
            min(wait, startup, evaluation, other, port) >= 0, "Opening costs do not reconcile")

    if label is None:
        label = CASES[case]+(" · Parallel" if parallel else " · Sequential")
    arm = recording(root, case, stats, label=label)
    view = arm["events"]
    i, = [i for i,r in enumerate(view) if "turnSetup" in r]
    shown = view[i]["turnSetup"]
    require(view[i]["k"]=="order" and view[shown["from"]]["k"]=="opening" and
            view[i]["granted"]==["architect"] and shown["duration"]==round(duration*1000) and
            shown.get("wait")== (round(wait*1000) if parallel else None), "Changed setup display")
    result = dict(stats, runtime=runtime["elapsed"], program=program, port=port, setup=duration,
                  wait=wait, startup=startup, evaluation=evaluation, other=other,
                  opening_order=order["elapsed"], author=author["seconds"], event=i+1)
    return result, arm, [semantic(o) for o in orders]


def compare(folder):
    modes = ["inline","concurrent"]
    saved = {mode:audit_endpoint(folder/mode)[0] for mode in modes}
    results, arms, patches = {}, [], set()
    for case in CASES:
        choices = []
        for mode in modes:
            path = folder/mode
            patches.add((path/case/"model.patch").read_bytes())
            stats, arm, decisions = measure(path, case, mode=="concurrent", saved[mode][case])
            results[case+"-"+mode] = stats
            arms.append(dict(pair=len(arms)+1,**arm))
            choices.append(decisions)
        require(choices[0] == choices[1], "Different work or observations")
    require(len(patches)==1, "Different patches")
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
