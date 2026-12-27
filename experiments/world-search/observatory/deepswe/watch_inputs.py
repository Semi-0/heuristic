"""Reuse frozen opening observations with two installations of the same watch."""
import json
from pathlib import Path
import sys

from question_flash import pilot, require, save


def export(path, destination, profile):
    old = pilot.client("ddb",assembly="questioned")
    agent = pilot.client("ddb",assembly=profile)
    require(agent.library == old.library and agent.author == old.author and
            all(agent.assembly[k] == old.assembly[k] for k in ("program","ports","review")),
            "Changed grants, reference or dialogue")
    events = [json.loads(s) for s in (path/"events.jsonl").read_text().splitlines()]
    orders = [r for r in events if r["kind"]=="order"]
    require(orders[0]["source"] == old.initial and all(not row["source"] for row in orders[1:]),
            "Expected one direct declaration")
    cases = []
    for index,row in enumerate(orders):
        d = row["decision"]
        require(d["status"]=="scheduled", "Expected an accepted history")
        cases.append(dict(board=d["observations"],source=agent.initial if index==0 else None,
                          expect={k:d[k] for k in ("offer","brief","alarm","from-sample","await-idle",
                                                   "resample","agenda","outputs","restart","rescue") if k in d}))
    save(destination,dict(library=agent.library,offer=agent.assembly["offer"],cases=cases))
    print(len(cases),profile,"decisions")


if __name__=="__main__":
    export(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
