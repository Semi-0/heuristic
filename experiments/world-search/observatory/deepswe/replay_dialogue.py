"""Replay typed receipts through a fresh OpenSession. No solver, model or shell."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"swe"))
from bridge_session import bridge, require


def recorded(root):
    return from_journal(root/"combined/events.jsonl")


def from_journal(path):
    original = {}
    for e in map(json.loads,path.read_text().splitlines()):
        if e["kind"]=="effect":
            original[e["ticket"]] = e["instruction"]
        if e["kind"]=="receipt":
            yield e["role"],e["op"],e["value"],original.pop(e["ticket"]),e
    require(not original, "Missing delivery")


def exercise(send, scope, steps, success):
    start = time.monotonic()
    state = send("seek",scope=scope,runner="portfolio",capacity=4)
    opened = time.monotonic()
    count = 0
    aliases = {}
    for who,op,value,expected,event in steps:
        pending = {p["role"]:p for p in state["pending"]}
        require(state["status"]=="suspended" and who in pending, "Missing arm")
        row = pending[who]
        require(row["instruction"]["op"]==op, "Different operation")
        if event:
            require(row["instruction"]==expected and aliases.setdefault(event["ticket"],row["ticket"])==
                    row["ticket"], "Ticket or instruction changed")
        if op=="order" and scope=="leave" and count>4:
            require("left" not in row["instruction"]["ready"], "Retired worker returned")
        state = send("resume",scope=scope,ticket=row["ticket"],value=value)
        count += 1
        if event:
            after = dict(event["pending"])
            require(set(after)=={p["role"] for p in state["pending"]} and event["steps"]==state["steps"],
                    "Changed continuation or parked count")
            for p in state["pending"]:
                prior = after[p["role"]]
                require(aliases.setdefault(prior,p["ticket"])==p["ticket"], "Changed parked ticket")
    require(not state["pending"] and state["status"]==("completed" if success else "failed")
            and state["support"]==(3 if success else 0), "Unproven finish")
    print(scope, state["status"], state["support"], count,
          round(opened-start,3),round(time.monotonic()-opened,3),flush=True)
    send("cancel",scope=scope)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("out","right","left"):
        parser.add_argument(name,type=Path)
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="replay-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    intro = [("collector","base",True),("collector","split","dialogue"),("order","order",1),
             ("inference","arrival","architect")]
    start = [("order","order",1),("inference","arrival","left")]
    negative = {
        "leave":start+[("left","intent","leave")],
        "empty":start+[("left","intent","submit"),("left","snapshot","empty")],
        "rejected":start+[("left","intent","submit"),("left","snapshot","f"*64),
                          ("left","check",False),("left","refuted",True)],
        "invalid":start+[("left","intent","invalid")],
        "no-rule":[("order","order",-1),("order","order",1),("inference","arrival","architect"),
                   ("order","order",-1)]}
    # Supply capacity without opening a solve. This driver sends only
    # seek, resume and cancel. No provider request is constructed.
    with patch.dict(os.environ,OBS_INFERENCE_PORT="1",OBS_INFERENCE_SLOTS="4",
                    LAIN_FLASH_PROJECTS="0"),bridge(root) as send:
        for label in ("right","left"):
            exercise(send,label,recorded(getattr(opt,label)),True)
        for label,seq in negative.items():
            steps = [(*s,None,None) for s in intro+seq+[("order","order",0)]]
            exercise(send,label,steps,False)


if __name__=="__main__":
    main()
