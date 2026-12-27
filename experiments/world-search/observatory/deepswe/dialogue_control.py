"""Two synthetic Harbor peers. A scripted worker changes the Lain allocation rule."""
import argparse
import asyncio
import json
from pathlib import Path
import tempfile
import threading
import time

from combined_control import Combined, Replies, HERE, LIMITS, message, require, write_task, exercise
from dialogue import Dialogue, FORMAT, worker_turn
from fixture import INIT
from dialogue_sample import DISCOVER, PRIVATE, COMMIT, policy

class Handoff:
    initial = "dialogue_initial.lain"
    feedback = Replies.feedback

    def __init__(self, winner, goal):
        self.peer, self.goal = winner, goal
        self.scout = "left" if winner=="right" else "right"
        # Reverse both roles and arrival order. In the second control,
        # private output exists before the scout requests its next turn.
        self.private_first = winner=="left"
        self.first, self.second = policy(self.scout,self.peer)
        self.shared, self.private = threading.Event(),threading.Event()

    def adapter(self, port, work, meter, emit, base):
        self.transport = Dialogue(port,work,meter,emit,base=base,initialize=INIT,
            start=self.start,check=Replies.check,feedback=self.feedback,
            authorize=lambda role,command:command in (DISCOVER,PRIVATE,COMMIT))
        return self.transport

    def observe(self, role, kind):
        if kind=="arrived":
            if role==self.scout:
                self.shared.set()
            elif role==self.peer:
                self.private.set()

    def close(self):
        self.shared.set()
        self.private.set()

    def verify(self, result, meter):
        require(not meter.status()["active"] and not result["verification"]["cancel"]
                and meter.status()["calls"]==6 and self.transport.solve.revisions==2,
                "Missing worker revision or unspent turn")

    def start(self, solve, role, uid, purpose, board):
        deadline = int(time.time()*1000)+90000
        if purpose=="author":
            return solve.start_author(role,uid,deadline,board=board,goal=self.goal,
                     contract="Return a Lain policy for parallel inspection. A worker can revise it.",
                     subject="candidate",limit=LIMITS.context)
        latest = self.transport.latest.get(role)
        return worker_turn(solve,role,uid,deadline,goal=self.goal,purpose=purpose,
                           board=board,limit=15000,pins=[latest] if latest else [],logs=self.transport.work.logs)

    def answer(self, body):
        ms = body["messages"]
        require(ms[1]["content"]==self.goal, "Wrong problem")
        if ms[0]["content"]!=FORMAT:
            require("replaces the active policy" in ms[0]["content"],"Missing revision contract")
            return message(self.first)
        header = json.loads(ms[2]["content"])
        role = header["worker"]
        data = [json.loads(m["content"]) for m in ms[3:]]
        require(role in (self.scout,self.peer), "Unallocated worker")
        def respond(action, **fields):
            return message(json.dumps(dict(action=action,**fields)))
        if not data:
            if role==self.scout:
                if self.private_first:
                    require(self.private.wait(45), "Peer never inspected")
                return respond("share",command=DISCOVER)
            # Release the pending model call just as the first tool arrives.
            if not self.private_first:
                require(self.shared.wait(45), "No discovery")
            return respond("inspect",command=PRIVATE)
        shared, = [v for v in data if v["worker"]==self.scout]
        require(shared["exit"]==7 and shared["stdout"].strip()=="00 2a ff" and
                shared["stderr"]=="shared-diagnostic\n",
                "Missing shared result")
        if role==self.scout:
            require(len(data)==1 and header["policy"]==self.first, "Reader isolation or rule drift")
            require(self.private.wait(45), "Peer never inspected")
            return respond("revise",source=self.second)
        private = data[0] if self.private_first else data[1]
        require(private["worker"]==self.peer and private["stdout"]=="private-marker\n" and
                header["policy"]==self.second and header["revisions"]==2, "Unconfirmed delegation")
        if len(data)==2:
            return respond("inspect",command=COMMIT)
        require(len(data)==3 and data[2]["exit"]==0 and data[2]["stdout"].strip()=="00 2a ff",
                "Missing commit result")
        return respond("submit")


class Left(Combined):
    responses = Handoff
    winner = "left"


class Right(Left):
    winner = "right"


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("peer",choices=("left","right"))
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix=opt.peer+"-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    write_task(root/"sample")
    await exercise(root,root/"sample","race","dialogue_control:"+opt.peer.title())


if __name__=="__main__":
    asyncio.run(main())
