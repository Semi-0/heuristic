"""Run the effects named by an OpenSession. Only its current tickets can resume it."""
from collections import deque
import queue
import re
import time

from workspaces import require


class Effects:
    """Transport a continuation's requests without choosing its next action.

    Each operation returns a scalar observation, or None to await an asynchronous
    completion. An unrelated receipt can leave the exact same ticket pending.
    """

    def __init__(self, send, emit, operations, receive, deadline, *, check=None):
        self.send, self.emit = send, emit
        self.operations, self.receive, self.deadline = operations, receive, deadline
        self.started, self.waiting = set(), {}
        self.check = check

    def admit(self):
        if self.check:
            self.check()
        if time.monotonic() >= self.deadline:
            raise TimeoutError("Effect deadline reached")

    def dispatch(self, pending):
        by_name = {r["role"]:r for r in pending}
        require(len(by_name)==len(pending) and len({r["ticket"] for r in pending})==len(pending),
                "Duplicate arm or ticket")
        for key, old in list(self.waiting.items()):
            if old != by_name.get(key):
                self.emit(key, "withdraw", ticket=old["ticket"], op=old["instruction"]["op"])
                del self.waiting[key]
        for key, row in by_name.items():
            ticket, instruction = row["ticket"], row["instruction"]
            if key in self.waiting:
                continue
            require(row["kind"]=="effect" and ticket not in self.started, "Stale effect")
            self.started.add(ticket)
            self.waiting[key] = row
            self.emit(key,"effect",ticket=ticket,instruction=instruction)
            self.admit()
            result = self.operations[instruction["op"]](key, instruction)
            if result is not None:
                return key, ticket, result
        require(self.waiting, "No active effect")
        return self.receive(self.waiting, self.deadline)

    def run(self, state):
        while state["status"]=="suspended":
            self.admit()
            key, ticket, value = self.dispatch(state["pending"])
            row = self.waiting.get(key)
            require(row and row["ticket"]==ticket, "Late or unsolicited effect")
            self.admit()
            del self.waiting[key]
            start = time.monotonic()
            state = self.send("resume", ticket=ticket, value=value)
            self.admit()
            self.emit(key,"receipt",ticket=ticket,op=row["instruction"]["op"],value=value,
                      elapsed=time.monotonic()-start, steps=state["steps"],
                      pending=[(p["role"],p["ticket"]) for p in state["pending"]])
        require(state["status"] in ("completed","failed") and not self.waiting and not state["pending"],
                "Unsettled continuation")
        if state["status"]=="failed":
            require(not state.get("verification") and not state["support"], "Failure with proof")
            self.emit("goal","unverified")
        return state


class ObservationWindow:
    """Last eight public events supported by the isolated event reader.

    The producer owns identity, order and clock. No output, command, digest
    or proposed evidence from an author can enter the timeline. Voluntary
    labels have their own namespace and can never carry a tool exit.
    """
    def __init__(self):
        self.start = time.monotonic_ns()
        self.rows = deque(maxlen=8)
        self.elapsed = 0
        self.actions = []
        self.observe("session", "open")

    def observe(self, role, kind, **detail):
        index = 1 + (self.rows[-1]["id"] if self.rows else 0)
        self.rows.append(dict(id=index, source=role, kind=kind,
                              ms=(time.monotonic_ns()-self.start)//1_000_000, **detail))

    def snapshot(self):
        return {"timeline":list(self.rows), "previous-ms":self.elapsed}

    def feedback(self, decision, started):
        self.elapsed = (time.monotonic_ns()-started)//1_000_000
        if "retained" in decision:
            self.actions = [{k:v for k,v in action.items() if k in ("op","name")}
                            for action in decision["retained"]]
        packet = dict(events=list(self.rows), turn=decision["observations"]["turn"],
                      order_ms=self.elapsed, trials=decision.get("trials",[]), retained=self.actions)
        if "agenda" in decision:
            packet["agenda"] = decision["agenda"]
        if "brief" in decision:
            packet["brief"] = decision["brief"]
        if "reentry" in decision:
            packet["reentry"] = decision["reentry"]
        return packet


def review_question(board):
    """Only the current grant's public brief can enable a short answer."""
    question = board.get("experiment",{}).get("brief",{}).get("question")
    return isinstance(question,str) and bool(question.strip())


class WorkspaceEffects:
    """Caller-supplied checks and request formatting, shared model and tool transport."""

    def __init__(self, solve, work, meter, emit, *, base, initialize, start, command, check, feedback,
                 clock=None):
        self.solve, self.work, self.meter, self.emit = solve, work, meter, emit
        self.start, self.command, self.check, self.feedback = start, command, check, feedback
        self.replies, self.snapshots, self.accepted = {}, {}, {}
        self.reserves = {}
        self.completions = deque()
        self.alarm = self.grant_count = None
        self.await_idle = False
        self.roles, self.refused = [], []
        self.consultants = []
        self.refutation_readers = []
        self.review_basis = {}
        self.window = None
        self.guide = None
        self.clock = clock
        self.show_clock = False
        self.operations = dict(base=lambda *_: base(), split=lambda _, request:
                               self.split(request["plan"], initialize),
                               order=self.order, arrival=lambda *_:None, execute=self.execute,
                               timer=lambda *_:None, grants=self.grants,
                               check=self.test, refuted=self.reject, pruned=self.skip,
                               retain=self.retain, publish=self.publish)

    def split(self, plan, initialize):
        if plan.get("reconsider") is True:
            require("architect" not in plan["roles"],"Consultant cannot own a workspace")
            self.consultants = ["architect"]
        readers = plan.get("refutation-readers",plan["roles"])
        require(isinstance(readers,list) and all(isinstance(s,str) for s in readers)
                and len(set(readers))==len(readers)
                and set(plan["roles"])<=set(readers)<=set(plan["roles"]+self.consultants),
                "Unknown or missing public check reader")
        self.refutation_readers = list(readers)
        self.show_clock = plan.get("clock") is True
        if self.show_clock:
            require(callable(self.clock), "Missing solve clock")
        if plan.get("timeline") is True:
            require(all(re.fullmatch(r"[a-z][a-z-]{0,40}", r) for r in plan["roles"]),
                    "Expected timeline role names")
            self.window = ObservationWindow()
        if "guide" in plan:
            # The counted turn budgets the guide with the rest of the prompt.
            require(isinstance(plan["guide"],str) and plan["guide"],
                    "Expected a non-empty worker interface description")
            self.guide = plan["guide"]
        self.work.split(plan, initialize)
        self.roles = plan["roles"]
        return True

    def order(self, key, request):
        require(self.grant_count is None, "Undelivered grant count")
        ready, purpose = request["ready"], request["purpose"]
        proposal = {}
        if purpose=="revision":
            author = request.get("author","architect")
            result = self.replies.pop(author)
            proposal = dict(source=result["text"],author=author,truncated=result["truncated?"])
        elif request.get("recover") is True:
            proposal = dict(recover=True)
        # A lease can be settled in a batch while the corresponding arrival
        # still awaits its own continuation. Don't give that arm a second turn.
        occupied = set(self.replies) | set(self.work.jobs)
        occupied.update(item["lease"][1] for item in self.completions)
        ready = [role for role in ready if role not in occupied]
        extra = request.get("consultants",[])
        require(not extra or (extra==self.consultants and not set(extra).intersection(ready)),
                "Unknown or duplicate consultant")
        extra = [role for role in extra if role not in occupied]
        board = self.meter.observe(dict(
            roster=dict(authors=self.roles, goals=["candidate"]*len(self.roles),
                        done=list(self.accepted), repair=ready if purpose=="repair" else []),
            refutations=len(self.refused)))
        if extra:
            board["roster"]["consultants"] = extra
        if self.show_clock:
            # A busy consultant is absent from the available roster. Keep
            # observing its request until the matching receipt, without
            # adding a workspace, an eligible name or a grant.
            timed = self.roles + self.consultants
            if self.consultants:
                board["roster"]["clock-roles"] = timed
            board["clock"] = self.clock(timed)
        if self.window:
            board.update(self.window.snapshot())
            started = time.monotonic_ns()
        decision = self.solve.order(ready+extra, board, **proposal)
        if decision["status"]=="consume":
            require(self.solve.active or self.completions, "Missing requested feedback")
            return -2
        if decision["status"]=="invalid":
            return "recoverable" if "recoverable" in decision else -1
        if decision["status"]=="exhausted":
            self.alarm = None
            self.await_idle = False
            return 0
        require(decision["status"]=="scheduled", "Order did not grant or defer work")
        issued = list(self.solve.pending)
        # Report the same lease snapshot to every recipient. A pending
        # cancellation still occupies capacity. Keep per-grant observations
        # out of the next policy evaluation, including review invitations.
        facts = decision["observations"]
        grant = dict(capacity=facts["capacity"], busy_before=facts["busy"],
                     running_before=facts["roster"]["running"], draining_before=facts["draining"],
                     issued=issued, idle_after=decision["idle"])
        if decision.get("cancel"):
            grant["withdrawn_now"] = [role for _,role in decision["cancel"]]
        if "outputs" in decision:
            grant["output_limits"] = {r["role"]:r["tokens"] for r in decision["outputs"]
                                      if r["role"] in issued}
        dispatch = dict(board, allocation=grant)
        if self.guide is not None:
            dispatch["guide"] = self.guide
        if self.window:
            dispatch["experiment"] = self.window.feedback(decision,started)
        invitations = []
        for role in issued:
            endpoint = "consult" if role in extra else purpose
            if endpoint=="consult":
                self.review_basis[role] = (self.solve.revisions,review_question(dispatch))
            uid = self.emit(role,"model_request",lease=self.solve.pending[role],purpose=endpoint)
            context = self.start(self.solve,role,uid,endpoint,dispatch)
            require(context["status"]=="ready" and role not in self.solve.pending,
                    "No eligible context for grant")
            # Keep the actual counted reserve per role through delivery.
            # A different grant can settle first or change the next policy.
            reserve = context.get("reserve")
            expected = grant.get("output_limits",{}).get(role,board.get("output-max",board.get("output-fixed")))
            if expected is not None:
                require(reserve == expected, "Counted reserve differs from the grant")
            self.reserves[role] = reserve
            if context.get("reviewer"):
                invitations.append((uid,context))
        total = len(issued)
        if invitations:
            total += self.solve.offer_reviews(invitations,self.meter.observe(board))
        self.alarm = None
        self.await_idle = decision.get("await-idle") is True
        require(not self.await_idle or decision.get("alarm") is True, "Missing idle alarm")
        if decision.get("alarm"):
            require(self.window is not None, "Timer requires a timeline")
            self.alarm = dict(turn=facts["turn"], delay=decision["wake-ms"])
            # The mailbox accepts one scalar per ticket. The next receipt
            # reads this count, without a second scheduling decision.
            self.grant_count = total
            return "timed"
        return total

    def grants(self, key, request):
        require(self.grant_count is not None and key == "order", "No pending count")
        count, self.grant_count = self.grant_count, None
        return count

    def execute(self, role, request):
        reply = self.replies.pop(role)
        self.work.launch(role, self.command(role, reply))

    def receive(self, waiting, deadline):
        """Observe either channel without joining a whole batch."""
        while time.monotonic()<deadline:
            self.work.check()
            clock = waiting.get("@clock")
            if clock:
                # Ready work wins ties. Only a plan that explicitly awaits
                # this alarm can keep an otherwise idle session open.
                if not self.alarm or not (self.await_idle or self.work.jobs or self.solve.active
                                          or self.completions):
                    self.alarm = None
                    self.await_idle = False
                    return "@clock",clock["ticket"],False
                if self.work.jobs:
                    try:
                        return self.receive_tool(waiting, 0)
                    except queue.Empty:
                        pass
            if not self.completions and (clock or ("inference" in waiting and self.solve.active)):
                batch = self.solve.poll()
                self.completions.extend(batch["ready"])
                if "alarm" in batch:
                    require(clock and self.alarm == batch["alarm"] and not self.completions
                            and self.window is not None, "Unexpected timer")
                    self.window.observe("session", "timer")
                    self.emit("goal", "timer", **self.alarm)
                    self.alarm = None
                    self.await_idle = False
                    return "@clock",clock["ticket"],True
            if "inference" in waiting:
                if self.completions:
                    result = self.completions.popleft()
                    role = result["lease"][1]
                    if result["status"]=="retired":
                        self.retired(result)
                        if self.window:
                            self.window.observe(role,"retired")
                        return "inference",waiting["inference"]["ticket"],"withdrawn"
                    require(result["status"]=="accepted" and role not in self.replies
                            and role not in ("withdrawn","reviewed"), "Unconsumed or unexpected reply")
                    # The counted port has already bound this completion to
                    # a view experiment. It cannot also supply a tool action.
                    review = result.get("author") is True
                    if not review:
                        self.replies[role] = result["result"]
                    self.emit(role,"model_reply",request=result["id"],lease=result["lease"],
                              status=result["status"],usage=result["result"]["usage"],
                              **({"author":True} if review else {}))
                    return "inference",waiting["inference"]["ticket"],"reviewed" if review else role
            if self.work.jobs:
                try:
                    return self.receive_tool(waiting, .01)
                except queue.Empty:
                    continue
            require(self.solve.active or (clock and self.await_idle and self.alarm), "No matching external work")
            time.sleep(.01)
        raise TimeoutError("Outstanding workspace effects")

    def receive_tool(self, waiting, timeout):
        role, (code, out, err) = self.work.receive(timeout)
        require(role in waiting, "No current tool arm")
        row = waiting[role]
        return role,row["ticket"],self.tool_result(role,row["instruction"],code,out,err)

    def tool_result(self, role, request, code, out, err):
        require(request["op"]=="execute", "Unexpected tool result")
        return self.capture(role,exit=code,stdout=len(out),stderr=len(err)).digest

    def capture(self, role, **fields):
        candidate = self.work.snapshot(role)
        self.snapshots[role] = candidate
        self.emit(role,"snapshot",head=candidate.head,digest=candidate.digest,**fields)
        return candidate

    def snapshot(self, role, request):
        candidate = self.snapshots[role]
        require(candidate.digest==request["digest"] and candidate==self.work.snapshot(role),
                "Committed candidate changed")
        return candidate

    def test(self, role, request):
        candidate = self.snapshot(role,request)
        passed = self.check(self.work,role,candidate)
        require(type(passed) is bool, "Expected public check result")
        self.emit(role,"checked",head=candidate.head,digest=candidate.digest,passed=passed)
        if passed:
            self.accepted[role] = candidate
        return passed

    def reject(self, role, request):
        candidate = self.snapshot(role,request)
        self.refused.append(candidate.digest)
        self.emit(role,"backjump",digest=candidate.digest,supports=request["supports"])
        self.feedback(self.solve,role,candidate,self.refutation_readers)
        if self.window:
            self.window.observe(role,"refutation")
        return True

    def skip(self, role, request):
        candidate = self.snapshot(role,request)
        self.emit(role,"pruned",digest=candidate.digest)
        if self.window:
            self.window.observe(role,"pruned")
        return True

    def retain(self, role, request):
        self.work.retain(request["plan"],self.accepted[role])
        return True

    def publish(self, role, request):
        candidate = self.accepted[role]
        result = self.work.publish(role,candidate)
        return result.digest==candidate.digest and result.patch==candidate.patch

    def retired(self, item):
        require(item["status"]=="retired" and "result" not in item, "Late reply exposed")
        self.review_basis.pop(item["lease"][1],None)
        self.emit(item["lease"][1],"retired",request=item["id"],lease=item["lease"])

    def drain(self, deadline):
        require(self.solve.closed, "Cannot discard completions before verification")
        while self.completions:
            item = self.completions.popleft()
            if item["status"]=="retired":
                self.retired(item)
            else:
                self.emit(item["lease"][1],"ignored",request=item["id"],lease=item["lease"])
        while self.solve.active:
            require(time.monotonic()<deadline, "Missing model retirement")
            for item in self.solve.poll()["ready"]:
                self.retired(item)
            if self.solve.active:
                time.sleep(.01)
        require(not self.completions and not self.solve.pending,"Unaccounted model work")
        # A retired consumer can precede its provider's final usage. Only
        # wait after verification and never treat a timeout as a release.
        while True:
            balance = self.meter.status()
            if balance.get("unresolved"):
                raise ConnectionError("Missing terminal inference receipt")
            if not balance["active"] and not balance.get("preparing"):
                require(not balance.get("held"),"Unreleased reservation")
                return
            left = deadline-time.monotonic()
            if left<=0:
                raise TimeoutError("Provider still draining")
            time.sleep(min(left,.05))
