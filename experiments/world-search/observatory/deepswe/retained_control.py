"""Two scripted agents recover a fresh witness from outside the RAM windows."""
import argparse
import asyncio
import json
from pathlib import Path
import re
import secrets
import tempfile
import time

from combined_control import (Attempt, Meter, MeteredACP, exercise, message, relay_mounts,
                              require, script, write_task)
from native_output_control import BUDGET
from dialogue_control import Dialogue, FORMAT, Handoff, Right
from fixture import INIT
from handoff import checked
from inference import encode
from retained_sample import CAP, COMMAND, GOAL, PRIVATE, commit, install, location, verifier
from stream_sample import RULE


class Hidden(Handoff):
    def adapter(self, port, work, meter, emit, base):
        target = (meter.path.parent.parent/"target").read_text()
        allowed = {COMMAND,PRIVATE,commit(target+"\n")}
        self.transport = Dialogue(port,work,meter,emit,base=base,initialize=INIT+install(target),
            start=self.start,check=lambda w,r,c:w.run(r,"git show "+c.head+":result.bin")==bytes.fromhex(target),
            feedback=self.feedback,authorize=lambda role,command:command in allowed)
        return self.transport

    def verify(self, result, meter):
        require(not meter.status()["active"] and not result["verification"]["cancel"]
                and self.transport.solve.revisions==1 and meter.status()["calls"]==6,"Unsettled fixture")

    def answer(self, body):
        ms = body["messages"]
        require(ms[1]["content"]==GOAL,"Unexpected goal")
        if ms[0]["content"]!=FORMAT:
            require("replaces the active policy" in ms[0]["content"],"Not a planner")
            return message(RULE)
        header = json.loads(ms[2]["content"])
        role = header["worker"]
        require(header["policy"]==RULE and role in (self.scout,self.peer),"Unexpected grant")
        data = [json.loads(m["content"]) for m in ms[3:]]
        if not data:
            if role==self.scout:
                action = dict(action="share",command=COMMAND,retain=header["log_bytes"]["remaining"])
            else:
                require(self.shared.wait(45),"No scout")
                action = dict(action="inspect",command=PRIVATE)
        else:
            require(role==self.peer,"Wrong reader")
            shared,private,*rest = data
            require(shared["command"]==COMMAND and shared["exit"]==7 and private["command"]==PRIVATE,
                    "Missing observations")
            if not rest:
                action = dict(shared["read"],offset=location(shared["stdout"]))
            elif len(rest)==1:
                action = dict(action="inspect",command=commit(rest[0]["text"]))
            else:
                require(rest[1]["stdout"]=="committed\n","Missing commit receipt")
                action = dict(action="submit")
        return message(json.dumps(action))


class Agents(Right):
    instruction_text = GOAL
    responses = Hidden
    limits = BUDGET
    log_bytes = CAP


class Native(MeteredACP):
    instruction_text = GOAL

    async def setup(self, environment):
        await super().setup(environment)
        await checked(environment,install((self.logs_dir.parent.parent/"target").read_text()))


def native_reply(body):
    tools = [m["content"] for m in body["messages"] if m["role"]=="tool"]
    turn = len(tools)
    require(body.get("tools") and body.get("tool_choice")=="auto" and turn<=4,"Native dialogue")
    if turn==4:
        require(tools[-1].startswith("committed\n"),"Missing native commitment")
        return message("submitted")
    if turn==2:
        ref, = re.findall(r':REFERENCE "(shell-log:[A-Za-z0-9/_-]+/output)"',tools[0])
        tool = ("t_8_resource__read",{"uri":ref,"byte-offset":location(tools[0]),"byte-count":512})
    else:
        command = [COMMAND,PRIVATE][turn] if turn<2 else commit(tools[2].split("\nContent:\n",1)[1])
        tool = ("t_5_shell__run",dict(command=command))
    chunks = list(message(tools=[tool]))
    for chunk in chunks:
        for choice in chunk["choices"]:
            for call in choice["delta"].get("tool_calls",[]):
                if "id" in call:
                    call["id"] = f"tool-call-{turn}"
    return chunks


async def native(root):
    private = root/"combined"
    private.mkdir(mode=0o700)
    def answer(body):
        turn = sum(m["role"]=="tool" for m in body["messages"])
        with (private/f"request-{turn}.json").open("xb") as out:
            out.write(encode(body))
        return native_reply(body)
    meter = Meter(private/"meter.jsonl",BUDGET)
    deadline = time.monotonic()+120
    with (Attempt(private/"attempt.jsonl",meter,deadline),
          script(private,"unix",meter,answer,deadline) as address):
        await exercise(root,root/"sample","autolith","retained_control:Native",relay_mounts(address))


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    opt = parser.parse_args()
    pair = Path(tempfile.mkdtemp(prefix="pair-",dir=opt.out.resolve(strict=True)))
    print(pair,flush=True)
    target = "00"+secrets.token_hex(8)
    for name in ("ddb","native"):
        root = pair/name
        root.mkdir(mode=0o700)
        (root/"target").write_text(target)
        write_task(root/"sample")
        (root/"sample/instruction.md").write_text(GOAL)
        (root/"sample/tests/test.sh").write_text(verifier(target))
        if name=="ddb":
            await exercise(root,root/"sample","race","retained_control:Agents")
        else:
            await native(root)


if __name__=="__main__":
    asyncio.run(main())
