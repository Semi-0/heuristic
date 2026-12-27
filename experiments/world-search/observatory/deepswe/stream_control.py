"""Short and oversized command receipts on the same scripted Lain portfolio."""
import argparse
import asyncio
import json
from pathlib import Path
import tempfile

from dialogue_control import Handoff, Right, Dialogue, Replies, FORMAT, INIT, exercise, write_task
from dialogue_sample import PRIVATE, COMMIT
from stream_sample import SHORT, LONG, RULE, MARKER
from meter_control import message, require


class Read(Handoff):
    command = LONG

    def adapter(self, port, work, meter, emit, base):
        self.transport = Dialogue(port,work,meter,emit,base=base,initialize=INIT,
            start=self.start,check=Replies.check,feedback=self.feedback,
            authorize=lambda role,command:command in (self.command,PRIVATE,COMMIT))
        return self.transport

    def verify(self, result, meter):
        require(not meter.status()["active"] and not result["verification"]["cancel"]
                and self.transport.solve.revisions==1,"Unsettled fixture")

    def answer(self, body):
        ms = body["messages"]
        require(ms[1]["content"]==self.goal,"Wrong task")
        if ms[0]["content"]!=FORMAT:
            require("replaces the active policy" in ms[0]["content"],"Not an author")
            return message(RULE)

        header = json.loads(ms[2]["content"])
        role = header["worker"]
        require(header["policy"]==RULE and role in (self.scout,self.peer),"Unexpected grant")
        data = [json.loads(m["content"]) for m in ms[3:]]
        if not data:
            if role==self.scout:
                return message(json.dumps(dict(action="share",command=self.command)))
            require(self.shared.wait(45),"No scout")
            return message(json.dumps(dict(action="inspect",command=PRIVATE)))
        require(role==self.peer,"Wrong reader")
        if any(e.get("command")==COMMIT and e["exit"]==0 for e in data):
            return message(json.dumps(dict(action="submit")))
        shared, = [e for e in data if e["worker"]==self.scout]
        require(shared["exit"]==7 and any(e.get("command")==PRIVATE for e in data),
                "Missing observations")
        if MARKER not in shared["stdout"] and not any(MARKER in e.get("text","") for e in data):
            offset = int(shared["stdout"].splitlines()[0].split()[-1])
            return message(json.dumps(dict(shared["read"],offset=offset)))
        return message(json.dumps(dict(action="inspect",command=COMMIT)))


class Brief(Read):
    command = SHORT


class Long(Right):
    responses = Read


class Short(Right):
    responses = Brief


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("size",choices=("long","short"))
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix=opt.size+"-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    write_task(root/"sample")
    await exercise(root,root/"sample","race","stream_control:"+opt.size.title())


if __name__=="__main__":
    asyncio.run(main())
