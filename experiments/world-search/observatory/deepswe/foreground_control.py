"""Offline arithmetic search through the existing portfolio and metered OpenSession.

The local tokenizer counts both scripted clients' requests. Generation is
scripted, including the author. There are no benchmark tasks, shell tools,
grading inputs or Docker calls.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import threading
import time
from types import SimpleNamespace

from meter_control import HERE, Limits, Meter, Attempt, script, message, require
from effect_port import Effects, WorkspaceEffects
from metered_bridge import session
from solve_session import SolveSession
from swe import bridge_session as bridge
from task_adapter import LEGACY_DIALOGUE, portfolio
from portfolio_source import bind

GOAL = "Return the single nonnegative integer n such that 3*n+1=22."
PROPOSAL = """(define choose (portfolio:front 2))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))"""


class Numbers:
    def __init__(self):
        self.jobs, self.values, self.checked = {}, {}, []
        self.winner = None

    def split(self, plan, initialize):
        self.roles = set(plan["roles"])

    def check(self):
        pass

    def launch(self, role, value):
        require(role in self.roles and role not in self.jobs and value.isdecimal() and len(value)<=4,
                "Invalid numeric reply")
        self.jobs[role] = value

    def receive(self, timeout):
        role, value = self.jobs.popitem()
        raw = str(int(value)).encode()
        key = sha256(raw).hexdigest()
        self.values[role] = SimpleNamespace(head=key, digest=key, patch=raw)
        return role,(0,raw,b"")

    def snapshot(self, role):
        return self.values[role]

    def test(self, role, candidate):
        self.checked.append(candidate.digest)
        return 3*int(candidate.patch)+1 == 22

    def retain(self, plan, candidate):
        role = plan["id"]
        require(self.winner is None and role in self.values
                and set(plan["release"]) == self.roles-{role}
                and self.values[role] == candidate, "Incorrect survivor")
        self.winner = role

    def publish(self, role, candidate):
        require(self.winner == role and self.values[role] == candidate, "Publication drift")
        return candidate


class Replies:
    def __init__(self, mode):
        self.mode = mode
        self.author, self.changed, self.release = (threading.Event() for _ in range(3))
        self.left = 0

    def __call__(self, body):
        ms = body["messages"]
        if ms[0]["role"] == "system":
            require("replaces the active policy" in ms[0]["content"] and ms[1]["content"] == GOAL
                    and not self.author.is_set(), "Unexpected author request")
            self.author.set()
            if self.mode in ("serial","parallel"):
                time.sleep(4)
                return message(PROPOSAL.replace("front 2","front 1"))
            if self.mode == "early":
                require(self.release.wait(55), "Worker waited for the author")
            return message("(define accepted false)" if self.mode == "reject" else PROPOSAL)
        require(ms[0]["content"] == GOAL, "Wrong problem")
        role = ms[1]["content"]
        if role == "right":
            require(self.mode == "revise" and self.changed.is_set(), "Unauthorised peer")
            return message("7")
        require(role == "left", "Unexpected worker")
        self.left += 1
        if self.mode in ("serial","parallel"):
            time.sleep(2)
        if self.mode == "early":
            require(self.author.wait(35), "No concurrent advice")
        elif self.mode == "revise":
            require(self.release.wait(55), "Revised team could not finish")
        elif self.mode == "reject":
            require(self.changed.wait(35), "No strategy refusal")
            if self.left == 1:
                return message("6")
            require("rejected 6" in str(ms), "Missing failure evidence")
        return message("7")


def exercise(path, mode):
    path.mkdir(mode=0o700)
    limits = Limits(tokens=131072, calls=5, slots=1 if mode=="single" else 2)
    responses = Replies(mode)
    work = Numbers()
    config = portfolio(log_bytes=0, assembly=LEGACY_DIALOGUE if mode=="serial" else "foreground")
    log = bridge.Journal(path)
    meter = Meter(path/"meter.jsonl",limits)
    end = log.start+150

    def emit(role, kind, **fields):
        uid = log.event(role,kind,**fields)
        if kind == "order" and role == "architect":
            responses.changed.set()
        if kind == "verified":
            log.event("goal","at-proof",balance=meter.status())
            responses.release.set()
        return uid

    def start(solve, role, uid, purpose, board):
        deadline = int((time.time()+end-time.monotonic())*1000)
        if purpose=="author":
            return solve.start_author(role,uid,deadline,board=board,goal=GOAL,contract=config.author,
                                      subject="candidate",limit=limits.context)
        return solve.start_turn(role,uid,deadline,subject="candidate",limit=30000,
                                before=[dict(role="user",content=GOAL), dict(role="user",content=role)])

    def reject(solve, role, candidate, readers):
        solve.remember(candidate.digest,"refutation","candidate","rejected "+candidate.patch.decode(),readers)

    def traced(root, *, environment):
        env = bind(environment, getattr(config,"assembly",None))
        return bridge.BridgeSessions(root, environment=dict(env,OBS_VIEW_TRACE=str(path/"replay")))

    with (Attempt(path/"attempt.jsonl",meter,end) as owner,
          script(path,"http",meter,responses,end) as address,
          session(traced,log,address,limits.slots) as channel):
        send = owner.channel(channel)
        try:
            state = send("seek",runner="portfolio",capacity=limits.slots,reserve=0)
            emit("goal","opening",timing=state["opening"])
            plan = state["pending"][0]["instruction"]
            require(plan["op"]=="base","Missing base")
            # Bind the actual roster supplied by the Lain split effect.
            def split(_, request):
                roles = request["plan"]["roles"]
                port = SolveSession(send,path,emit,["architect",*roles],limits.calls,config.initial,
                                    config.library,counted=True)
                interface = WorkspaceEffects(port,work,meter,emit,base=lambda:True,initialize=None,
                    start=start,command=lambda _,reply:reply["text"] if not reply["truncated?"] else "",
                    check=Numbers.test,feedback=reject)
                bound.append(interface)
                operations.update(interface.operations)
                return interface.split(request["plan"],None)
            bound = []
            operations = dict(base=lambda *_:True,split=split)
            state = Effects(send,emit,operations,lambda *a:bound[0].receive(*a),end,check=owner.check).run(state)
            handler, = bound
            solve = handler.solve
            solve.verify(state)
            handler.drain(end)
        finally:
            responses.release.set()
            channel("cancel")
    result = dict(mode=mode,wall=time.monotonic()-log.start,limits=vars(limits),terminal=meter.status(),
                  winner=work.winner,checked=work.checked,refuted=handler.refused,
                  revisions=solve.revisions,rejected=solve.rejected,support=state["support"])
    with (path/"result.json").open("x") as out:
        json.dump(result,out,indent=2)
    print(json.dumps(result),flush=True)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("mode",choices=("early","reject","revise","single","serial","parallel"))
    args = parser.parse_args()
    os.umask(0o077)
    exercise(args.path.resolve(),args.mode)
