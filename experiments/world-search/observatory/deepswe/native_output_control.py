"""Replay the three fixed output-fixture commands via native ACP and a scripted model."""
import argparse
import asyncio
from dataclasses import replace
from pathlib import Path
import re
import tempfile
import time

from combined_control import (Attempt, LIMITS, Meter, exercise, message, relay_mounts,
                              require, script, write_task)
from dialogue_sample import PRIVATE, COMMIT
from inference import encode
from stream_sample import SHORT, LONG, MARKER, OFFSET

# All four or five native requests include the tool definitions. This is a diagnostic
# of the feedback, not a head-to-head run under the shorter DDB fixture's cap.
BUDGET = replace(LIMITS,tokens=131072)


async def check(root, case):
    private = root/"combined"
    private.mkdir(mode=0o700)
    write_task(root/"sample")
    commands = [SHORT if case=="short" else LONG, PRIVATE, COMMIT]
    if case=="page":
        commands.insert(2,None)
    seen = []

    def answer(body):
        turn = len(seen)
        require(turn<=len(commands), "Unexpected model request")
        with (private/f"request-{turn}.json").open("xb") as out:
            out.write(encode(body))
        tools = [m for m in body["messages"] if m["role"]=="tool"]
        require(body.get("tools") and body.get("tool_choice")=="auto" and len(tools)==turn,
                "Expected one new tool result per turn")
        seen.append(len(tools))
        if turn==2:
            require("private-marker" in tools[-1]["content"], "Missing private observation")
        if case=="page" and turn==3:
            require(MARKER in tools[-1]["content"], "Page did not recover the marker")
        if turn==len(commands):
            require(MARKER in tools[-1]["content"], "Missing committed content")
            return message("submitted")
        if commands[turn] is None:
            preview = tools[0]["content"]
            require(MARKER not in preview and f"Result at byte {OFFSET}" in preview,
                    "Expected the location but not the result")
            ref, = re.findall(r':REFERENCE "(shell-log:[A-Za-z0-9/_-]+/output)"',preview)
            tool = ("t_8_resource__read",{"uri":ref,"byte-offset":OFFSET,"byte-count":512})
        else:
            tool = ("t_5_shell__run",dict(command=commands[turn]))
        chunks = list(message(tools=[tool]))
        for chunk in chunks:
            for choice in chunk["choices"]:
                for call in choice["delta"].get("tool_calls",[]):
                    if "id" in call:
                        call["id"] = f"tool-call-{turn}"
        return chunks

    meter = Meter(private/"meter.jsonl",BUDGET)
    deadline = time.monotonic()+120
    with (Attempt(private/"attempt.jsonl",meter,deadline),
          script(private,"unix",meter,answer,deadline) as address):
        await exercise(root,root/"sample","autolith","combined_control:MeteredACP",relay_mounts(address))
    require(seen==list(range(len(commands)+1)), "Missing native turn")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("case",choices=("short","long","page"))
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix=opt.case+"-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    asyncio.run(check(root,opt.case))
