"""Exercise OpenSession and isolated Lain revision through the same fixture as ACP."""
import asyncio
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

from fixture import BASE, Control, SHELL
from handoff import checked, committed

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"flash"))


class DDB(Control):
    @staticmethod
    def name():
        return "lain-ddb-control"

    async def act(self, environment, instruction):
        loop = asyncio.get_running_loop()
        def effect(coroutine):
            return asyncio.run_coroutine_threadsafe(coroutine, loop).result(timeout=40)
        return await asyncio.to_thread(self.solve, environment, instruction, effect)

    def solve(self, environment, instruction, effect):
        private = self.logs_dir.parent.parent / "private-ddb"
        private.mkdir(mode=0o700)
        with patch.dict(os.environ, OBS_ALLOCATION_DIR=str(private)):
            from test_port import fixture, LIBRARY, a, SolveSession

        source = (HERE/"author.lain").read_text()
        writer = (HERE/"writer.lain").read_text()
        requests = []
        def answer(messages):
            requests.append(messages)
            return ["(define accepted 0)", writer, json.dumps({"command": SHELL}),
                    "submitted"][len(requests)-1]

        journal = a.solve.Journal(private)
        with fixture(answer), a.solve.BridgeSessions(private) as sessions, sessions.issue(journal) as send:
            if not os.environ.get("OBS_FIXTURE_PORT"):
                raise RuntimeError("Missing scripted endpoint")
            state = send("seek", capacity=4, reserve=0)
            if state["limits"]["agents"] != 4:
                raise ValueError("Unexpected slot budget")
            start = effect(committed(environment, BASE))
            if start["head"] != BASE or start["dirty"]:
                raise ValueError("Expected the clean control base")
            ticket, = [r for r in state["pending"] if r["role"] == "reproduce"]
            state = send("resume", ticket=ticket["ticket"], value=True)
            roles = ["architect", "writer"]
            port = SolveSession(send, private, journal.event, roles, 4, source, LIBRARY)
            facts = dict(roster=dict(authors=["writer"], goals=["commit"], done=[], repair=[]),
                         rejected=0, revisions=0, capacity=4, green=0, refutations=0,
                         admitted=0, truncated=0, seconds=0)
            # Controlled assertions on grants. Only the Lain source issues them.
            def receive(expected, messages):
                if list(port.pending) != [expected]:
                    raise ValueError(f"Unexpected grants: {list(port.pending)}")
                uid = journal.event(expected, "model_request", lease=port.pending[expected])
                port.start(expected, uid, messages, int(time.time()*1000)+20000)
                until = time.monotonic()+20
                while time.monotonic() < until:
                    batch = port.poll()["ready"]
                    if batch:
                        reply, = batch
                        if reply["id"] != uid or reply["status"] != "accepted":
                            raise ValueError("Missing issued reply")
                        result = reply["result"]
                        if result["finish-reason"] != "stop" or result["truncated?"]:
                            raise ValueError("Incomplete fixture reply")
                        return result["text"]
                    time.sleep(.02)
                raise TimeoutError("Missing local model receipt")

            def author():
                brief = port.author_brief("architect", facts)
                return receive("architect", [dict(role="system", content=brief["instruction"]),
                                              dict(role="user", content=instruction),
                                              dict(role="user", content=json.dumps(brief))])

            port.order(roles, facts)
            rejected = port.order(roles, facts, source=author(), author="architect")
            if rejected["status"] != "invalid":
                raise ValueError("Expected one failed proposal")
            port.order(roles, dict(facts, rejected=port.rejected))
            port.order(roles, dict(facts, rejected=port.rejected),
                       source=author(), author="architect")
            messages = [dict(role="user", content=instruction)]
            action = receive("writer", messages)
            if json.loads(action) != {"command": SHELL}:
                raise ValueError("Unknown fixture command")
            output = effect(checked(environment, json.loads(action)["command"]))
            messages += [dict(role="assistant",content=action), dict(role="user",content=output)]
            port.order(roles, dict(facts, rejected=port.rejected, revisions=port.revisions))
            final = receive("writer", messages)
            receipt = effect(committed(environment, BASE))
            if (final != "submitted" or receipt["head"] == BASE or port.remaining or port.active
                    or port.incumbent != writer or port.revisions != 1 or port.rejected != 1):
                raise ValueError("Incomplete DDB handoff")

            # The two observed premises concern the base and committed handoff.
            # Only the separate Harbor verifier decides whether the patch passes.
            submit, = state["pending"]
            port.verify(send("resume", ticket=submit["ticket"], value=True))
            send("cancel")

        for idx, request in enumerate(requests[:2]):
            brief = json.loads(request[-1]["content"])
            if (source != brief["active"] or "replaces the active policy" not in request[0]["content"]
                    or request[1]["content"] != instruction or brief["board"]["rejected"] != idx
                    or brief["board"]["remaining"] != 3-idx or brief["board"]["revisions"] != 0
                    or (idx and (not brief["validation-error"] or "unchanged" not in brief["diagnostic"]))):
                raise ValueError("Stale author request at transport")
        if len(requests) != 4 or "PATCH_RECORDED" not in requests[-1][-1]["content"]:
            raise ValueError("Missing worker feedback")
        return dict(revisions=port.revisions, rejected=port.rejected, calls=len(requests),
                    remaining=port.remaining, submitted=port.closed)
