"""Reconstruct every arm in a fresh trusted Lain session from archived receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import uuid

import portfolio_source
from audit_finished import journal
from check_grader import require
from direct_control import CASES
from metered_bridge import profile
from pilot import client
from swe.bridge_session import bridge


def completed(folder):
    """Snapshot a finished recording only after the producer wrote its result."""
    terminal = folder/"result.json"
    require(terminal.is_file(),f"No terminal result for {folder.name}")
    result = json.loads(terminal.read_text())
    rows = journal(folder/"events.jsonl")
    require(sum(r["kind"]=="verified" for r in rows)==1 and
            result["patch"]==sha256((folder/"model.patch").read_bytes()).hexdigest(),
            "Missing proof event or mismatched patch")
    return rows


def replay(send,folder,*,snapshot=None):
    rows = completed(folder) if snapshot is None else snapshot
    tasks = {r["ticket"]:r for r in rows if r["kind"]=="effect"}
    scope = uuid.uuid4().hex
    state = send("seek",scope=scope,runner="portfolio",capacity=4,**{"meter-port":1})
    aliases,active = {},{}
    n = 0

    def pending(names):
        actual = {x["role"]:x for x in state["pending"]}
        require(set(actual)==set(dict(names)), "Unexpected pending names")
        for role,original in names:
            fresh = actual[role]
            require(aliases.setdefault(original,fresh["ticket"])==fresh["ticket"] and
                    fresh["instruction"]==tasks[original]["instruction"] and
                    role==tasks[original]["role"], "Changed ticket or instruction")
        require(len(aliases)==len(set(aliases.values())), "Ticket reused")

    for row in rows:
        kind,role = row["kind"],row["role"]
        if kind=="opening":
            pending(row["pending"])
        elif kind=="effect":
            require(row["ticket"] in aliases and role not in active,"Unrequested action")
            active[role]=row["ticket"]
        elif kind=="withdraw":
            require(active.pop(role)==row["ticket"] and
                    role not in {x["role"] for x in state["pending"]}, "Premature withdrawal")
        elif kind=="receipt":
            require(active.pop(role)==row["ticket"] and tasks[row["ticket"]]["instruction"]["op"]==row["op"],
                    "Changed recipient")
            state = send("resume",scope=scope,ticket=aliases[row["ticket"]],value=row["value"])
            n += 1
            require(row["steps"]==state["steps"],"Different Lain transition")
            pending(row["pending"])
    require(not active and set(aliases)==set(tasks) and not state["pending"] and
            state["status"]=="completed" and state["support"]==3,"Missing proof")
    require(send("cancel",scope=scope)["cancelled"] and send("ready")==dict(idle=True),"Busy session")
    print(folder.name, n, "receipts",len(tasks)-n,"withdrawals, three premises",flush=True)


def main(root,cases=CASES):
    # Fail before any interpreter work if one input is still being written.
    inputs = [(case,completed(root/case)) for case in cases]
    env = portfolio_source.bind(profile("lease",4),client("ddb").assembly)
    with tempfile.TemporaryDirectory() as work, bridge(Path(work),environment=env) as send:
        for case,rows in inputs:
            if Path(case).parent!=Path("."):
                print(Path(case).parent,end=" ")
            replay(send, root/case, snapshot=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--cases",nargs="+",default=CASES)
    args = parser.parse_args()
    main(args.folder,args.cases)
