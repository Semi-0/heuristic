"""Offline known commands only. Compare the same Harbor task and collector."""
import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

from fixture import BASE, COMMANDS, Control, INIT, write_task
from handoff import committed

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from deepswe.controls import exercise
from workspaces import Workspaces, HOME, require

ROLES = ["left", "middle", "right"]
TOOLS = {
    # Two losing worlds solve different problems. A dirty correction does
    # not turn a bad commitment into a publishable result.
    "left": "touch /tmp/peer-marker; echo decoy >decoy; git add decoy; git commit -qm decoy; "
            "trap '' TERM; sleep 60; echo OBSOLETE",
    "middle": COMMANDS["bad"],
    "right": "sleep 2; test ! -e /tmp/peer-marker; test ! -e decoy; "+COMMANDS["good"],
}
EXPECTED = sha256(bytes([0,42,255])).hexdigest()


async def collector(environment):
    ps = await environment._run_docker_compose_command(["ps","-q","main"])
    return ps.stdout.strip()


def facts(done, live, failed):
    return dict(roster=dict(authors=ROLES,goals=["binary"]*len(ROLES), ready=[],
                            running=live, repair=failed, done=done, withdrawn=[]))


def run_race(port, send, ticket, policy, work, journal, instruction, tools, expected):
    """Drive the fixture's real effects. The isolated policy selects and releases roles."""
    initial = policy.sample(facts([],[],[]))
    require(initial["effect"] == "split", "Expected opening allocation")
    work.split(initial, INIT)
    grant = port.order(initial["roles"], facts([],[],[]))
    require(grant["idle"] == 1 and set(port.pending) == set(initial["roles"]), "Wrong model grants")
    for role, lease in list(port.pending.items()):
        uid = journal.event(role,"model_request",lease=lease)
        port.start(role,uid,[dict(role="user",content=instruction),dict(role="user",content=role)],
                   int(time.time()*1000)+30000)
    until = time.monotonic()+30
    while port.active:
        require(time.monotonic()<until, "Missing scripted completion")
        for ready in port.poll()["ready"]:
            require(ready["status"]=="accepted", "Unexpected model withdrawal")
            role = ready["lease"][1]
            reply = ready["result"]
            require(reply["finish-reason"]=="stop" and not reply["truncated?"] and
                    json.loads(reply["text"]) == dict(command=tools[role]), "Unknown tool")
            work.launch(role, json.loads(reply["text"])["command"])
        if port.active:
            time.sleep(.01)

    checked, failed, refused = {}, [], []
    while True:
        role,(code,_,_) = work.receive(20)
        require(code == 0, "Control shell failed")
        receipt = work.snapshot(role)
        content = work.run(role, "git show HEAD:result.bin")
        good = sha256(content).hexdigest() == EXPECTED
        journal.event(role,"checked",passed=good,head=receipt.head,digest=receipt.digest)
        if good:
            checked[role] = receipt
        else:
            failed.append(role)
            refused.append(receipt.digest)
            old = ticket
            ticket, = send("resume", ticket=old["ticket"], value=False,
                           experiment=receipt.digest)["pending"]
            require(ticket["ticket"]!=old["ticket"] and ticket["checkpoint"]==old["checkpoint"],
                    "Expected a selective repair")
            journal.event(role, "backjump", previous=old["ticket"], ticket=ticket["ticket"])
        plan = policy.sample(facts(list(checked),list(work.jobs),failed))
        if plan["effect"] == "await":
            continue
        require(plan["effect"]=="retain" and plan["id"] in checked, "No supported selection")
        work.retain(plan, checked[plan["id"]])
        break

    final = policy.sample(facts(list(checked),list(work.jobs),failed))
    require(final["effect"]=="promote" and policy.finished, "Incomplete handoff")
    selected = final["id"]
    result = work.publish(selected, checked[selected])
    require(all(send("known",ticket=ticket["ticket"],experiment=d)["known"] for d in refused),
            "Lost a refuted experiment")
    port.verify(send("resume",ticket=ticket["ticket"],value=result.digest==checked[selected].digest))
    require(failed == ["middle"] and selected == expected and len(refused)==1 and
            not port.remaining and not port.active and port.closed, "Unexpected controlled path")
    send("cancel")
    return dict(selection=selected, refused=refused, digest=result.digest, calls=port.turns)


class Race(Control):
    winner = "right"

    @staticmethod
    def name():
        return "lain-workspace-control"

    async def act(self, environment, instruction):
        first = await committed(environment, BASE)
        require(first["head"]==BASE and not first["dirty"], "Modified start")
        return await asyncio.to_thread(self.solve, await collector(environment), instruction)

    def solve(self, cid, instruction):
        private = self.logs_dir.parent.parent/"branch-trace"
        private.mkdir(mode=0o700)
        sys.path.insert(0,str(HERE.parent/"flash"))
        with patch.dict(os.environ, OBS_ALLOCATION_DIR=str(private)):
            from test_port import a, fixture, SolveSession, LIBRARY
        log = a.solve.Journal(private)
        tools = dict(TOOLS)
        if self.winner == "left":
            tools["left"], tools["right"] = tools["right"], tools["left"]
        def answer(messages):
            require(messages[0]["content"]==instruction, "Incorrect problem")
            return json.dumps(dict(command=tools[messages[1]["content"]]))

        with (Workspaces(cid,BASE,ROLES,log.event) as work,
              fixture(answer), a.solve.BridgeSessions(private) as sessions, sessions.issue(log) as send):
            require(os.environ.get("OBS_FIXTURE_PORT"), "Missing scripted model")
            state = send("seek",capacity=4,reserve=0)
            root, = [r for r in state["pending"] if r["role"]=="reproduce"]
            ticket, = send("resume",ticket=root["ticket"],value=True)["pending"]
            source = (HERE/"grants.lain").read_text()
            port = SolveSession(send,private,log.event,ROLES,3,source,LIBRARY)
            policy = port.policy((HERE.parent/"workspaces.lain").read_text() + (HERE/"race.lain").read_text())
            return run_race(port,send,ticket,policy,work,log,instruction,tools,self.winner)


class Reverse(Race):
    winner = "left"


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--case",choices=("race","reverse","autolith"),required=True)
    opt = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="branch-",dir=opt.out.resolve(strict=True)))
    print(root,flush=True)
    write_task(root/"sample")
    if opt.case in ("race","reverse"):
        agent = "race_control:Reverse" if opt.case=="reverse" else "race_control:Race"
        await exercise(root, root/"sample", "race", agent)
    else:
        from acp_control import channel
        with channel(root) as mounts:
            await exercise(root, root/"sample", opt.case, "race_acp:BudgetACP", mounts)


if __name__=="__main__":
    asyncio.run(main())
