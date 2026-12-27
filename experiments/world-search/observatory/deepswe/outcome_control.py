"""Offline Harbor control. Only the fixture scripts, a fixed commit and scripted inference."""
import argparse
import asyncio
from dataclasses import replace
import json
import os
from pathlib import Path
import secrets
import tempfile
import threading
import time
from unittest.mock import patch

from dialogue_control import (Dialogue, FORMAT, Handoff, INIT, LIMITS, Right, exercise,
                              message, require, worker_turn, write_task)
from outcome_sample import FIRST, GOAL, GRANTS, LOCAL, RANK, SECOND, SHARED, WINDOW, install
from retained_sample import commit, verifier


class Outcomes(Handoff):
    def __init__(self, winner, goal):
        super().__init__(winner,goal)
        self.received = {name: threading.Event() for name in (FIRST,SECOND)}

    def observe(self, role, kind):
        if role=="left" and kind=="output":
            key = SECOND if self.received[FIRST].is_set() else FIRST
            self.received[key].set()

    def close(self):
        for event in self.received.values():
            event.set()

    def adapter(self, port, work, meter, emit, base):
        target = (meter.path.parent.parent/"target").read_text()
        allowed = {FIRST,SECOND,LOCAL,SHARED,commit(target+"\n")}
        self.transport = Dialogue(port,work,meter,emit,base=base,initialize=INIT+install(target),
            start=self.start,check=lambda w,r,c:w.run(r,"git show "+c.head+":result.bin")==bytes.fromhex(target),
            feedback=self.feedback,authorize=lambda role,command:command in allowed)
        return self.transport

    def start(self, solve, role, uid, purpose, board):
        if purpose=="author":
            return super().start(solve,role,uid,purpose,board)
        return worker_turn(solve,role,uid,int(time.time()*1000)+90000,goal=self.goal,purpose=purpose,
                           board=board,limit=WINDOW,feedback="observed")

    def verify(self, result, meter):
        require(not meter.status()["active"] and not result["verification"]["cancel"]
                and self.transport.solve.revisions==1 and meter.status()["calls"]==8,
                "Unsettled fixture or wrong policy channel")

    def answer(self, body):
        ms = body["messages"]
        contract = ms[0]["content"]
        ranking = "Revise your evidence ranking" in contract
        expected = "Write the Lain ranking rule for the missed evidence in the final record." if ranking else GOAL
        require(ms[1]["content"]==expected, "Unexpected goal")
        if "replaces the active policy" in contract:
            return message(GRANTS)
        header = json.loads(ms[2]["content"])
        role = header["worker"]
        require(header["policy"]==GRANTS and role in ("left","right","tool"), "Unexpected grant")
        if ranking:
            brief = json.loads(ms[-1]["content"])
            require(role=="right" and len(brief["missed"])==1 and brief["missed"][0]["exit"]==7
                    and "feed:unsuccessful" in contract and FORMAT not in str(ms), "Missing failure hint")
            return message(RANK)
        require(contract==FORMAT, "Unexpected contract")
        data = [json.loads(m["content"]) for m in ms[3:]]
        if role=="left":
            action = dict(action="share",command=SECOND if data else FIRST)
        elif role=="tool":
            require(self.received[SECOND].wait(50),"Missing second diagnosis")
            action = dict(action="share",command=SHARED)
        elif not data:
            require(self.received[FIRST].wait(50),"Missing first diagnosis")
            action = dict(action="inspect",command=LOCAL)
        elif any(r["stdout"]=="committed\n" and r["exit"]==0 for r in data):
            action = dict(action="submit")
        else:
            diagnosis, = [r for r in data if r.get("exit")==9 and r["command"]==SECOND]
            action = dict(action="inspect",command=commit(diagnosis["stdout"]))
        return message(json.dumps(action))


class Agents(Right):
    instruction_text = GOAL
    responses = Outcomes
    limits = replace(LIMITS, tokens=131072, calls=8)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="failure-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    target = "00"+secrets.token_hex(8)
    (root/"target").write_text(target)
    write_task(root/"sample")
    (root/"sample/instruction.md").write_text(GOAL)
    (root/"sample/tests/test.sh").write_text(verifier(target))
    with patch.dict(os.environ, OBS_VIEW_TRACE=str(root/"replay")):
        await exercise(root,root/"sample","race","outcome_control:Agents")


if __name__=="__main__":
    asyncio.run(main())
