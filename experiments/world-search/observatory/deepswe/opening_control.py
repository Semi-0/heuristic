"""Replay a recorded prefix through the first allocation, without starting inference.

Two sequential scopes test cold and reused startup. An abandoned opening
in between must return the entire interpreter to an idle state.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
import uuid

from replay_dialogue import bridge, from_journal, require
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from metered_bridge import profile
from task_adapter import LEGACY_DIALOGUE, portfolio


def semantic(decision):
    return {k:v for k,v in decision.items() if k not in ("phases-ns","ledger","preparation")}


def check(journal, dest):
    starts = list(from_journal(journal))
    expected = next(row for row in map(json.loads,journal.read_text().splitlines()) if row["kind"]=="order")
    policy = portfolio(log_bytes=0, assembly=LEGACY_DIALOGUE)
    require(expected["source"]==policy.initial and expected["ready"]==["architect"] and
            [e[1] for e in starts[:3]]==["base","split","order"],"Wrong journal prefix")
    roles = starts[1][3]["plan"]["roles"]
    turns = expected["observations"]["calls-free"]
    seen = set()
    dest.mkdir(mode=0o700)
    def mark(event,**fields):
        with (dest/"events.jsonl").open("a") as out:
            out.write(json.dumps(dict(event=event,seconds=time.monotonic()-origin,**fields))+"\n")
    origin = time.monotonic()
    mark("begin",journal=sha256(journal.read_bytes()).hexdigest())
    # No operation below can provide a payload to a model. A lease is a
    # promise until start is called. The disposable route is never opened.
    with bridge(dest,environment=profile("lease",4)) as channel:
        require(channel("ready")==dict(idle=True),"Expected an idle interpreter")
        mark("ready")
        for run in ("cold","abandon","reuse"):
            scope = uuid.uuid4().hex
            def send(op,**fields):
                require(op in ("seek","solve","resume","order","cancel"),"Effect outside control")
                return channel(op,scope=scope,**fields)
            mark("issue",run=run,scope=scope)
            state = send("seek",runner="portfolio",capacity=4,reserve=0,**{"meter-port":1})
            require(state["trace-scope"]==scope and state["limits"]["agents"]==4,"Wrong trace or supply")
            mark("opened",opening=state["opening"],limits=state["limits"],
                 preparation=state.get("preparation"))
            if run!="abandon":
                for role,op,value,instruction,event in starts[:2]:
                    current, = state["pending"]
                    require(current["role"]==role and current["instruction"]==instruction and
                            current["ticket"] not in seen,"Unexpected arm or reused ticket")
                    seen.add(current["ticket"])
                    if op=="split":
                        opened = send("solve",roles=["architect",*roles],turns=turns,counted=True)
                        first, = opened["ledger"]
                        require(opened["opened"] and opened["counted"] and first["seq"]==0 and
                                first["remaining"]==turns and first["idle"]==4 and not first["busy"],
                                "Leaked capacity")
                        mark("solve",preparation=opened.get("preparation"),initial=first)
                    state = send("resume",ticket=current["ticket"],value=value)
                    require(state["steps"]==event["steps"],"Continuation steps differ")
                    mark(op,steps=len(event["steps"]),ticket=current["ticket"])
                pending, = state["pending"]
                require(pending["instruction"]==starts[2][3] and pending["ticket"] not in seen,
                        "Expected fresh order")
                seen.add(pending["ticket"])
                order = send("order",source=policy.library+"\n"+policy.initial,
                             external=dict(limit=4,unresolved=0,outside=0),
                             **{k:expected[k] for k in ("ready","protected","withdrawn","observations")})
                mark("order",ticket=pending["ticket"],decision=order)
                require(semantic(order)==semantic(expected["decision"]),"Different first grant")
            require(send("cancel").get("cancelled") is True,"Unclosed scope")
            require(channel("ready")==dict(idle=True),"Interpreter still draining")
            mark("closed",run=run)
    mark("exit")
    contexts = list((dest/"model-traces").glob("*/context-*"))
    require(len(contexts)==2 and len({p.name for p in contexts})==2 and
            not list((dest/"model-traces").rglob("*.gz")),"Unexpected context or effect")
    mark("verified",contexts=[p.name for p in contexts],tickets=len(seen))


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal",type=Path)
    parser.add_argument("dest",type=Path)
    options = parser.parse_args()
    check(options.journal.resolve(strict=True),options.dest.resolve())
