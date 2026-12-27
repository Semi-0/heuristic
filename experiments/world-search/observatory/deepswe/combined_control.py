"""Offline Harbor control. Only scripted replies and the three fixed commands below."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
from unittest.mock import patch

from meter_control import HERE, LIMITS, Meter, script, message, relay_mounts
from fixture import BASE, COMMANDS, Control, INIT, SHELL, write_task
from race_control import collector, TOOLS
from race_acp import BudgetACP
from deepswe.controls import exercise
from effect_port import Effects, WorkspaceEffects
from metered_bridge import session
from attempt import Attempt, Unverified
from handoff import committed
from workspaces import Workspaces, require

ROLES = ["left", "right", "tool", "late"]
ACTIONS = (COMMANDS["bad"], COMMANDS["good"], TOOLS["left"])


class Replies:
    """Gate the fake responses to force an overlap, a duplicate and a repair."""
    initial = "author.lain"

    def __init__(self, winner, goal):
        self.winner, self.goal = winner, goal
        self.tool, self.repair, self.pruned, self.verified = [threading.Event() for _ in range(4)]
        self.refutation = None

    def close(self):
        for event in (self.tool, self.repair, self.pruned, self.verified):
            event.set()

    def observe(self, role, kind):
        if role=="tool" and kind=="launched":
            self.tool.set()
        if kind=="pruned":
            self.pruned.set()

    def adapter(self, port, work, meter, emit, base):
        return WorkspaceEffects(port,work,meter,emit,base=base,initialize=INIT,
            start=self.start,command=self.command,check=self.check,feedback=self.feedback)

    def verify(self, result, meter):
        require(meter.status()["active"]==1 and
                [lease[1] for lease in result["verification"]["cancel"]]==["late"],
                "Wrong outstanding balance or withdrawal")

    def answer(self, body):
        ms = body["messages"]
        if ms[0]["role"] == "system":
            board = json.loads(ms[-1]["content"])["board"]
            require(ms[1]["content"]==self.goal and "replaces the active policy" in ms[0]["content"]
                    and board["remaining"]==5 and board["tokens-free"]==LIMITS.tokens,
                    "Missing author instructions or fresh balance")
            return message((HERE/"resource_grants.lain").read_text())
        require(ms[0]["content"]==self.goal, "Wrong goal")
        role = ms[1]["content"]
        require(role in ROLES, "Unknown role")
        if role=="late":
            require(self.verified.wait(80), "No proof arrived")
            return message("obsolete")
        if role=="tool":
            command = TOOLS["left"]
        elif role!=self.winner:
            require(self.repair.wait(65), "No repair requested")
            command = COMMANDS["bad"]
        elif len(ms)==2:
            require(self.tool.wait(40), "Slow tool did not start")
            command = COMMANDS["bad"]
        else:
            require(self.refutation and ms[-1]==dict(role="user",content=self.refutation),
                    "Missing live refutation")
            self.repair.set()
            require(self.pruned.wait(40), "Duplicate was not pruned")
            command = COMMANDS["good"]
        return message(json.dumps(dict(command=command)))

    def feedback(self, solve, role, candidate, readers):
        self.refutation = "Public check rejected committed patch "+candidate.digest
        solve.remember(candidate.digest,"refutation","candidate",self.refutation,readers)

    def start(self, solve, role, uid, purpose, board):
        deadline = int(time.time()*1000)+90000
        if purpose=="author":
            return solve.start_author(role,uid,deadline,board=board,goal=self.goal,
                     contract="Return a complete Lain allocation policy. Each turn costs at most 15000 tokens.",
                     subject="candidate",limit=LIMITS.context)
        return solve.start_turn(role,uid,deadline,subject="candidate",limit=15000,
                 before=[dict(role="user",content=self.goal),dict(role="user",content=role)])

    @staticmethod
    def command(role, reply):
        command = json.loads(reply["text"])["command"]
        require(not reply["truncated?"] and command in ACTIONS, "Unknown command")
        return command

    @staticmethod
    def check(work, role, candidate):
        return work.run(role, "git show "+candidate.head+":result.bin")==bytes([0,42,255])


class Combined(Control):
    winner = "left"
    responses = Replies
    limits = LIMITS
    account = None
    log_bytes = 0
    interpreter = None
    meter_factory = Meter
    relay = staticmethod(script)

    async def act(self, environment, instruction):
        identity = await committed(environment, BASE)
        return await asyncio.to_thread(self.solve, await collector(environment), identity, instruction)

    def solve(self, cid, identity, instruction):
        private = self.logs_dir.parent.parent/"combined"
        private.mkdir(mode=0o700)
        return self.run_portfolio(private, cid, identity, instruction)

    def run_portfolio(self, private, cid, identity, instruction):
        sys.path.insert(0,str(HERE.parent/"flash"))
        with patch.dict(os.environ, OBS_ALLOCATION_DIR=str(private)):
            from test_port import a, LIBRARY, SolveSession
        log = a.solve.Journal(private)
        meter = self.meter_factory(private/"meter.jsonl",self.limits,supply=self.account)
        replies = self.responses(self.winner, instruction)
        until = time.monotonic()+120
        promoted = []

        def emit(role, kind, **fields):
            uid = log.event(role,kind,**fields)
            replies.observe(role,kind)
            if kind=="promoted":
                promoted.append(role)
            return uid

        with (Attempt(private/"attempt.jsonl",meter,until) as owner,
              self.relay(private,"http",meter,replies.answer,until) as address,
              session(a.solve.BridgeSessions,log,address,self.limits.slots,self.interpreter) as channel,
              Workspaces(cid,BASE,ROLES,emit,check=owner.check,account=self.account,
                         log_bytes=self.log_bytes) as work):
            send = owner.channel(channel)
            replies.owner = owner
            try:
                state = send("seek",runner="portfolio",capacity=self.limits.slots,reserve=0)
                emit("goal","opening",pending=[(p["role"],p["ticket"]) for p in state["pending"]])
                port = SolveSession(send,private,emit,["architect",*ROLES],self.limits.calls,
                                    (HERE/replies.initial).read_text(),
                                    LIBRARY+"\n"+(HERE.parent/"allowance.lain").read_text(),counted=True)
                adapter = replies.adapter(port,work,meter,emit,
                    lambda: identity["head"]==BASE and not identity["dirty"])
                result = Effects(send,emit,adapter.operations,adapter.receive,until,check=owner.check).run(state)
                if result["status"]=="failed":
                    raise Unverified("No verified candidate")
                port.verify(result)
                emit("goal","balance",balance=meter.status())
                require(result["support"]==3 and promoted==[self.winner], "Wrong proof or selection")
                replies.verify(result,meter)
                replies.close()
                adapter.drain(until)
            except BaseException as error:
                owner.abort(error)
                replies.close()
                raise
            finally:
                # The close handshake must remain available after cutoff.
                channel("cancel")
                owner.record("session-closed")
            emit("goal","settled",balance=meter.status())
        return dict(selection=promoted[0],refused=adapter.refused,calls=meter.status()["calls"],
                    revisions=port.revisions,remaining=port.remaining)


class Reverse(Combined):
    winner = "right"


class MeteredACP(BudgetACP):
    def prompt(self, container, instruction):
        with self.session(container,self.logs_dir/"acp.log",output=LIMITS.output) as (client,session,events):
            result,text = client.rpc("session/prompt",sessionId=session,
                                     prompt=[dict(type="text",text=instruction)])
            require(result.get("stopReason")=="end_turn" and text=="submitted", "Incomplete ACP handoff")
        return dict(acp=events)


async def acp(root):
    calls = []
    def answer(body):
        calls.append(len(body["messages"]))
        require(body.get("tools") and body.get("tool_choice")=="auto","Missing native tools")
        if len(calls)==1:
            return message(tools=[("t_5_shell__run", {"command": SHELL})])
        require(len(calls)==2 and any(m["role"]=="tool" and "PATCH_RECORDED" in m["content"]
                                      for m in body["messages"]), "Missing shell feedback")
        return message("submitted")
    private = root/"combined"
    private.mkdir(mode=0o700)
    meter = Meter(private/"meter.jsonl",LIMITS)
    deadline = time.monotonic()+120
    with (Attempt(private/"attempt.jsonl",meter,deadline),
          script(private,"unix",meter,answer,deadline) as address):
        await exercise(root,root/"sample","autolith","combined_control:MeteredACP",relay_mounts(address))


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("case",choices=("ddb","reverse","acp"))
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix=opt.case+"-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    write_task(root/"sample")
    if opt.case=="acp":
        await acp(root)
    else:
        agent = "combined_control:Reverse" if opt.case=="reverse" else "combined_control:Combined"
        await exercise(root,root/"sample","race",agent)


if __name__=="__main__":
    asyncio.run(main())
