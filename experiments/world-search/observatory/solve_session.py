"""One solve interface for effect drivers using a trusted OpenSession.

The driver supplies observations, messages, verifier receipts and a budget.
Only Lain supplies grants. Keep the source, messages and effect log private.
"""
import json
import re
import time
from copy import deepcopy
from hashlib import sha256


def measurement_columns(columns):
    """Snapshot aligned observations for a public policy board. No action fields."""
    if columns is None:
        return None
    if (type(columns) is not dict or not 1<=len(columns)<=12 or
            not all(type(k) is str and re.fullmatch(r"[a-z][a-z0-9-]{0,39}",k)
                    and type(v) is list and 1<=len(v)<=16
                    and all(type(x) is int and 0<=x<=9007199254740991 for x in v)
                    for k,v in columns.items()) or len(set(map(len,columns.values())))!=1):
        raise ValueError("Expected bounded numeric measurement columns of equal length")
    return deepcopy(columns)


class EffectPolicy:
    """Continuation cursor over observations. A sample confers no authority."""
    def __init__(self, session, source, *, observe=None):
        self.session, self.source = session, source
        self.observe = observe
        self.history, self.finished = [], False

    def sample(self, observations):
        if self.finished or self.session.closed:
            raise ValueError("Closed policy cursor")
        if self.observe is not None:
            observations = self.observe(observations)
        before = time.monotonic()
        answer = self.session.send("propose", source=self.source, observations=observations,
                                   origin=self.history or None)
        self.session.emit("goal", "proposal", observations=observations, decision=answer,
                          source=self.source if not self.history else None,
                          elapsed=time.monotonic()-before)
        if "plan" not in answer:
            raise ValueError("Unresolved effect policy")
        self.finished = not answer.get("continuation")
        if not answer.get("resample"):
            self.history.append(deepcopy(observations))
        return answer["plan"]


class SolveSession:
    def observed(self, board):
        if self.measurements is None:
            return board
        if "measurements" in board:
            raise ValueError("Duplicate measurement source")
        return dict(board, measurements=deepcopy(self.measurements))

    def policy(self, source):
        return EffectPolicy(self, source, observe=self.observed)

    def __init__(self, send, path, emit, roles, turns, source, library="", *, counted=False,
                 reviewers=None, memory=None, withdraw=None, measurements=None):
        self.measurements = measurement_columns(measurements)
        self.withdraw = withdraw
        self.memory = memory
        self.send, self.path, self.emit = send, path, emit
        self.library, self.source = library, source
        self.library_hash = sha256(library.encode()).hexdigest() if library else None
        self.incumbent = None
        self.author_receipt = dict(status="initial", truncated=False)
        self.turns, self.remaining = turns, turns
        self.pending, self.active, self.preparing = {}, {}, {}
        self.retracted = set()
        self.sequence = self.revisions = self.rejected = self.withdrawals = 0
        self.closed, self.counted = False, counted
        self.reviewers = dict(reviewers or {})
        if self.reviewers:
            peers = set(self.reviewers.values())
            if (not counted or not set(self.reviewers).issubset(roles) or peers.intersection(roles)
                    or len(peers)!=len(self.reviewers) or not all(isinstance(p,str) and p for p in peers)):
                raise ValueError("Expected distinct review leases for known readers")
            roles = [*roles,*self.reviewers.values()]
        reply = self.record(send("solve", roles=roles, turns=turns, **({"counted": True} if counted else {}),
                                 **({"abortable": True} if withdraw else {})))
        if reply.get("opened") is not True or (counted and reply.get("counted") is not True):
            raise ValueError("Missing solve session")
        if "preparation" in reply:
            self.emit("goal","preparation",timing=reply["preparation"])

    def record(self, reply):
        ids = reply.pop("withdraw-requests", [])
        if ids:
            cancelled = reply.get("cancel") or reply.get("verification",{}).get("cancel",[])
            if not self.withdraw or len(ids)!=len(set(ids)) or len(ids)!=len(cancelled):
                raise ValueError("Invalid withdrawal list")
            for uid in ids:
                self.withdraw(uid)
        rows = reply.pop("ledger", [])
        if rows:
            with (self.path / "leases.jsonl").open("a") as out:
                for row in rows:
                    if row["seq"] != self.sequence:
                        raise ValueError("Discontinuous lease history")
                    self.sequence += 1
                    out.write(json.dumps(row) + "\n")
        return reply

    def order(self, ready, observations, *, source=None, author=None, protected=(), withdrawn=(),
              truncated=False, recover=False):
        if self.closed or self.pending:
            raise ValueError("Closed solve or undelivered grants")
        if truncated and author is None:
            raise ValueError("Truncation requires an author receipt")
        # A partial response is never executable, even if its prefix parses.
        program = "" if truncated else (self.source if source is None else source)
        if recover and (program is not None or author is not None):
            raise ValueError("A recovery cannot replace the declaration")
        observations = self.observed(observations)
        if self.counted:
            observations = dict(observations, rejected=self.rejected, revisions=self.revisions)
        before = time.monotonic()
        result = self.record(self.send("order", ready=ready, protected=list(protected),
            withdrawn=list(withdrawn), observations=observations,
            source=[self.library,program] if self.library and program else program,
            **({"recover":True} if recover else {})))
        files = {"library_sha256":self.library_hash} if self.library and program else {}
        self.emit(author or "goal", "order", source=program, observations=observations, ready=ready,
                  protected=list(protected), withdrawn=list(withdrawn), decision=result,
                  elapsed=time.monotonic()-before, **files)
        status = result["status"]
        if status in ("exhausted", "consume"):
            return result
        if (status == "invalid" and author is None and program is None and not recover
                and "recoverable" in result):
            return result
        if status == "invalid" and author is not None:
            self.rejected += 1
            self.author_receipt = dict(status=status, truncated=truncated, error=result.get("error"))
            return result
        if status != "scheduled":
            raise ValueError(result.get("error", status))
        issued = result["issued"]
        if self.remaining - len(issued) != result["remaining"]:
            raise ValueError("Turn accounting diverged")
        self.remaining = result["remaining"]
        if program is not None:
            self.incumbent = program
        if author is not None:
            self.author_receipt = dict(status=status, truncated=False)
        self.source = None
        self.revisions += int(author is not None)
        self.withdrawals += len(result["cancel"])
        self.pending = {x["role"]: x["request"] for x in issued}
        return result

    def author_brief(self, role, board):
        """Render the most recent decision after grant accounting, before dispatch."""
        if self.closed or role not in self.pending or self.incumbent is None:
            raise ValueError("A current grant and an active program are required")
        receipt = dict(self.author_receipt, active=self.incumbent, remaining=self.remaining,
                       revisions=self.revisions, rejected=self.rejected)
        return self.send("brief", board=self.observed(board), receipt=receipt)

    def refute(self, key, subject, worker, reason, readers):
        """Bind the check's scope to the same entry as its result. A refutation
        is about this candidate, even when a peer submits identical bytes."""
        message = dict(ref=key, worker=worker, refuted=subject, reason=reason,
                       scope="Only this candidate was rejected. Other changes need their own check.")
        return self.remember(key, "refutation", subject, json.dumps(message, ensure_ascii=False),
                             readers, origin=worker, scoped=True)

    def remember(self, key, kind, subject, text, readers, *, needs=(), speaker="user", exit_code=None,
                 origin=None, label=None, scoped=False):
        if self.closed or not self.counted:
            raise ValueError("Expected an open counted session")
        start = time.monotonic()
        entry = dict(id=key, kind=kind, subject=subject, text=text,
                     readers=list(readers), needs=list(needs), role=speaker)
        if origin is not None and origin not in entry["readers"]:
            raise ValueError("Unknown observation owner")
        if scoped and (kind!="refutation" or origin is None or len(set(entry["readers"]))!=len(entry["readers"])):
            raise ValueError("Expected a refutation with an owner and distinct readers")
        if label is not None and (origin is None or not isinstance(label,str)
                                  or not label.strip() or len(label)>80 or not label.isprintable()):
            raise ValueError("Invalid observation label")
        if exit_code is not None:
            if speaker != "user" or type(exit_code) is not int or not -255 <= exit_code <= 255:
                raise ValueError("Invalid tool exit")
            entry["exit"] = exit_code
        if label is not None:
            entry["unverified_label"] = label
        receipt = self.send("remember", entry=entry)
        # Metadata is separate from the body measured by the turn projector.
        index = dict(entry)
        if origin is not None:
            index["worker"] = origin
        link = {} if self.memory is None else dict(memory=self.memory.save(index))
        if scoped and link:
            link["refutation"] = dict(worker=origin, readers=entry["readers"])
        self.emit("goal", "archive", receipt=receipt, elapsed=time.monotonic()-start, **link)
        return receipt

    def retract(self, *keys):
        if self.closed or not self.counted:
            raise ValueError("Expected an open counted session")
        receipt = self.send("retract", ids=list(keys))
        self.retracted.update(keys)
        if getattr(self, "memory", None) is not None:
            self.memory.withdrawn.update(keys)
        self.emit("goal", "retraction", receipt=receipt)
        return receipt

    def start_author(self, role, uid, deadline, *, board, contract, goal, subject, limit, pins=()):
        """Supply the shared goal independently of any worker tool or submission protocol."""
        if not self.counted:
            raise ValueError("Expected a counted session")
        brief = self.author_brief(role, board)
        return self.start_turn(role, uid, deadline, subject=subject, limit=limit, pins=pins,
            before=[dict(role="system", content=contract + "\n\n" + brief.pop("instruction")),
                    dict(role="user", content=goal)],
            after=[dict(role="user", content=json.dumps(brief, ensure_ascii=False))])

    def start_turn(self, role, uid, deadline, *, subject, limit, before, after=(), pins=(), view=False,
                   feedback=None, prepare=False, protocol=None, updates=(), prefer_labels=(),
                   prefer_kinds=(), kinds_for=None):
        """Supply optional evidence IDs. Lain may use this grant for a view revision.

        A projection with author=True routes its accepted reply to the
        view port. Never interpret that reply as a tool or task answer.
        With prepare=True, consume peer arrivals while the view runs.
        Call commit_turn once poll lists the request under prepared.
        Set feedback="observed" to let Lain derive citations. Pass the
        solver-only protocol separately from the durable goal. With a
        protocol the ranker supplies its own before and after messages.
        Keep shared budget observations in updates. The original task
        envelope remains frozen for the comparison and solver.
        """
        if not self.counted:
            raise ValueError("Expected a counted session")
        turn = dict(subject=subject, limit=limit, view=view, before=before,
                    after=list(after), pins=list(pins))
        if protocol is not None:
            turn["protocol"] = protocol
        if updates:
            turn["updates"] = list(updates)
        if prefer_labels:
            turn["prefer-labels"] = list(prefer_labels)
        if prefer_kinds:
            turn["prefer-kinds"] = list(prefer_kinds)
        if kinds_for is not None:
            turn["kinds-for"] = list(kinds_for)
        if feedback == "observed" and not view:
            turn["feedback"] = feedback
            if protocol is not None and role in self.reviewers:
                turn["reviewer"] = self.reviewers[role]
        elif feedback is not None:
            if view or isinstance(feedback, str):
                raise ValueError("Expected evidence IDs for an ordinary counted turn")
            turn["feedback"] = list(feedback)
        return self._start(role, uid, deadline, turn=turn, **({"prepare": True} if prepare else {}))

    def offer_reviews(self, invitations, observations):
        """Publish the eligible review roles to the same Lain allocation policy.

        Invitations are (request id, context) pairs from the current batch.
        No extra credit, wait, replacement of active work or independent budget.
        """
        eligible = {}
        for uid,context in invitations:
            lease = self.active.get(uid)
            peer = context.get("reviewer")
            if not (lease and peer and self.reviewers.get(lease[1])==peer and peer not in eligible):
                raise ValueError("Missing or repeated invitation")
            eligible[peer] = (uid,lease,context["limit"])
        if not eligible:
            return 0
        board = dict(observations, reviewing=1, **{"review-window":max(v[2] for v in eligible.values())})
        active = [lease[1] for lease in self.active.values()]
        decision = self.order(list(eligible),board,protected=active)
        if decision["status"] in ("consume","exhausted"):
            return 0
        issued = list(self.pending)
        for peer in issued:
            parent,origin,_ = eligible[peer]
            lease = self.pending[peer]
            uid = self.emit(peer,"model_request",lease=lease,purpose="review",origin=parent)
            start = time.monotonic()
            result = self.send("start",id=uid,lease=lease,call=dict(id=uid,review=origin))
            self._handoff(peer,uid,lease,start,result)
        return len(issued)

    def commit_turn(self, uid):
        """Publish the measured packet once. A stale snapshot never launches inference."""
        if self.closed or uid not in self.preparing:
            raise ValueError("No matching preparation")
        role, lease, start = self.preparing[uid]
        if self.pending.get(role) != lease:
            raise ValueError("Stale preparation lease")
        result = self.send("start", id=uid, lease=lease, call=dict(id=uid, collect=True))
        del self.preparing[uid]
        return self._handoff(role, uid, lease, start, result)

    def trial_view(self, role, uid, *, required, subject, limit, before, after=(), pins=()):
        """Evaluate the latest accepted view reply on the current reader's journal."""
        if self.closed or not self.counted:
            raise ValueError("Expected an open counted session")
        start = time.monotonic()
        trial = self.send("view-trial", reader=role, id=uid, subject=subject, limit=limit,
                          before=before, after=list(after), pins=list(pins), required=list(required))
        self.emit(role, "view-trial", request=uid, trial=trial, elapsed=time.monotonic()-start)
        return trial

    def start(self, role, uid, messages, deadline):
        if self.counted:
            raise ValueError("Use a counted turn")
        self._start(role, uid, deadline, messages=messages)

    def _start(self, role, uid, deadline, **payload):
        lease = self.pending[role]
        if (self.closed or uid in self.active or role != lease[1] or uid in self.preparing
                or any(item[0] == role for item in self.preparing.values())):
            raise ValueError("Duplicate or mismatched dispatch")
        start = time.monotonic()
        result = self.send("start", id=uid, lease=lease,
                           call=dict(id=uid, deadline=deadline, **payload))
        if payload.get("prepare"):
            if result.get("preparing") != uid:
                raise ValueError("No matching preparation")
            self.preparing[uid] = (role, lease, start)
            self.emit(role, "preparing", request=uid, lease=lease)
            return dict(status="preparing")
        return self._handoff(role, uid, lease, start, result)

    def _handoff(self, role, uid, lease, start, result):
        if self.counted:
            context = result["context"]
            self.emit(role, "context", request=uid, lease=lease, projection=context,
                      elapsed=time.monotonic()-start)
            if context["status"] in ("missing", "overflow", "stale") and "started" not in result:
                # The provider promise is still outstanding. Preserve this exact grant.
                return context
        if result.get("started") != uid:
            raise ValueError("No matching launch")
        self.active[uid] = self.pending.pop(role)
        return result.get("context")

    def poll(self):
        reply = self.record(self.send("poll"))
        if not set(reply.get("prepared", ())).issubset(self.preparing):
            raise ValueError("Unexpected prepared turn")
        for done in reply["ready"]:
            if self.active.pop(done["id"]) != done["lease"]:
                raise ValueError("Stale transport completion")
            if done["status"] not in ("accepted", "retired"):
                raise RuntimeError("Missing terminal provider evidence")
        return reply

    def verify(self, state):
        self.record(state)
        proof = state["verification"]
        if proof["status"] != "verified" or proof["premise-count"] != state["support"]:
            raise ValueError("Incomplete solve witness")
        self.closed = True
        self.emit("goal", "verified", proof=proof, remaining=self.remaining)
