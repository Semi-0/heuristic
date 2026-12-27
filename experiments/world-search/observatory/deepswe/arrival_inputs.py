"""Sample recorded decisions and vary only the observed resource or timing condition."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import pilot


def sample(root, label):
    with (root/"events.jsonl").open() as f:
        orders = [e["decision"] for e in map(json.loads,f) if e["kind"]=="order"]
    boards = [d["observations"] for d in orders[:3]]
    b = boards[-1]
    controls = []

    def case(name, **changes):
        item = dict(deepcopy(b), **changes)
        controls.append(dict(name=label+"-"+name, board=item))
        return item

    size = len(orders[1]["brief"]["owners"])-orders[1]["brief"]["states"].count("outside")
    assert size == (2 if label=="two" else 1)
    case("slots", capacity=size)
    case("calls", **{"calls-free":size})
    case("turns", remaining=size)
    case("spare", capacity=size+1, **{"calls-free":size+1}, remaining=size+1)
    case("disabled")["roster"]["consultants"] = []
    worker, = b["roster"]["ready"]
    case("no-return")["clock"]["workers"][worker].pop("last-tool-ms")
    case("paused")["measurements"]["save-state"][b["roster"]["authors"].index(worker)] = 1
    repeat = case("reviewed")
    t = b["clock"]["elapsed-ms"]
    check = b["measurements"]["save-clock"][2]
    repeat["measurements"]["save-clock"] = [1,t,check+60000,t+120000]
    case("timer")["clock"]["elapsed-ms"] = check
    return dict(label=label, boards=boards, controls=controls)


if __name__ == "__main__":
    target,early,dual = map(Path,sys.argv[1:])
    client = pilot.client("ddb",assembly="arrival")
    runs = [sample(early,"one"), sample(dual,"two")]
    with target.open("x") as f:
        json.dump(dict(library=client.library,offer=client.assembly["offer"],
                       initial=client.initial,runs=runs),f)
