"""Build the replay inputs using the installed profile and unchanged bindings."""
import sys
from pathlib import Path
from check_overlap import client, source
from consult_planner import pilot, require, save, task_owner
import json


def export(path, output):
    agent = pilot.client("ddb", assembly="overlap")
    original = client()
    restored = task_owner.CLIENTS["ddb"](**json.loads(json.dumps(vars(agent))))
    require(pilot.settings(restored)==pilot.settings(agent)
            and agent.initial==original.initial
            and all(agent.assembly[k]==original.assembly[k] for k in ("program","ports","offer"))
            and all("plan:overlap" in guide for guide in (agent.author,agent.assembly["review"])),
            "Mismatched profile")
    extension = (Path(__file__).resolve().parents[1]/"overlap.lain").read_text()+"\n"
    require(source().startswith(extension) and agent.library.endswith(extension[:-1]),
            "Installed constructor differs from replay")
    declaration = source()[len(extension):]
    rows = [json.loads(line) for line in (path/"events.jsonl").read_text().splitlines()]
    orders = [e for e in rows if e["kind"]=="order" and e["decision"]["status"]=="scheduled"]
    require(orders[1]["source"]==source() and orders[0]["source"]==agent.initial, "Unexpected input")
    cases = []
    for op in orders[1:]:
        d = op["decision"]
        submitted = op["source"]
        cases.append(dict(board=d["observations"], source=declaration if submitted==source() else submitted,
                          expect={k:d[k] for k in ("offer","brief","alarm","from-sample","await-idle","resample")
                                  if k in d}))
    save(output,dict(library=agent.library,offer=agent.assembly["offer"],cases=cases))
    print(len(cases),"accepted inputs, including the original Flash revision")


if __name__=="__main__":
    export(*map(Path,sys.argv[1:]))
