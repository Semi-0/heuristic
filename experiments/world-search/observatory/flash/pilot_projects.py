"""Paired Flash projects. Use the existing OpenSession cursor and external Wired grader."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
WIRED = Path(os.environ.get("WIRED_PROJECTS", "/home/lain/projects/wired-autolith-lain-20261219/benchmarks/goal-replication"))
ARCHIVE = WIRED / "results/2026-12-18-flash"
sys.path.insert(0, str(HERE.parent / "swe"))
import solve
from score import require, load, digest
sys.path.insert(0, str(WIRED))
import campaign as wired
import flash_actors as actors

LIMIT = 7200
OS_PROMPT = """Work in the supplied offline checkout. Return exactly one JSON object
{"command":"shell command"} per turn, or the literal word ready after the public checks pass.
Use bash, Python 3 and standard shell tools. No native tool calls or Markdown fences.
Only the checkout persists. Expect independent public feedback when the modules change.
Work within two hours. Keep each action short enough to fit in 8192 tokens."""


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def protocol(slots=None):
    for file, pin in [("protocol", "f0d8e2ba8809690937e3c96595c50eb8f7f693fafc706d318ca0f0f2f57053b2"),
                      ("verified", "b2e0e274c3f99d2fccdb76066ac8e573ce2d02171f7aa6708afa8b8648959d81")]:
        require(digest(ARCHIVE / (file + ".json")) == pin, "Changed archive " + file)
    spec = load(ARCHIVE / "protocol.json")
    require(spec["model"] == solve.pilot.MODEL and spec["workerSeconds"] == LIMIT, "Wrong protocol")
    for name, task in wired.PROJECTS.items():
        ref = spec["tasks"][name]
        case = actors.receipt_case(task)
        require(len(case.scopes) == 3 and wired.digest(case.checkout(case.scopes, True)) == ref["workspace"]
                and wired.digest(case.cases) == ref["public"]
                and wired.digest(actors.prompt(case, "autolith")) == ref["prompts"]["autolith"]
                and wired.digest(wired.cases(task, True)) == ref["hidden"], "Changed task " + name)
    if slots:
        require(slots in ([4], [8], [4, 8]), "Unsupported comparison")
        return [dict(block=r["block"], project=r["project"], arm=f"slots{n}", slots=n)
                for i, r in enumerate(spec["order"]) for n in (slots[::-1] if i % 2 else slots)]
    arms = ["parallel", "adaptive"]
    return [dict(block=r["block"], project=r["project"], arm=arm)
            for i, r in enumerate(spec["order"]) for arm in (arms[::-1] if i % 2 else arms)]


def checkout(work, case):
    work.mkdir()
    for name, text in case.checkout(case.scopes, True).items():
        target = work / name
        target.parent.mkdir(exist_ok=True)
        target.write_text(text)


def snapshot(work, case):
    files = actors.package(case)
    for scope in case.scopes:
        name = actors.module(scope)
        try:
            files[name] = actors.read_file(work, name) or case.stubs[scope]
        except (OSError, RuntimeError):
            files[name] = case.stubs[scope]
    return files


def cli(work, command, timeout):
    args = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin:/bin",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink",
            "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin", "--dev", "/dev",
            "--proc", "/proc", "--tmpfs", "/tmp", "--bind", str(work), "/repo",
            "--chdir", "/repo", "--", "/usr/bin/prlimit", "--cpu=30", "--as=536870912",
            "--nproc=32", "--fsize=2097152", "--", "/usr/bin/bash", "-c", command]
    with tempfile.TemporaryFile() as output:
        try:
            result = subprocess.run(args, timeout=timeout, stdin=subprocess.DEVNULL,
                                    stdout=output, stderr=subprocess.STDOUT)
        except subprocess.TimeoutExpired:
            return dict(exit=124, output="Command timed out.")
        output.seek(0)
        return dict(exit=result.returncode, output=output.read(6500).decode(errors="replace"))


def check(package, cases, port):
    result = wired.measure(package, wired.examples([port], cases))
    return actors.checks({port: result})[port]


def grade(package, cases):
    return {port: {k: v for k, v in check(package, cases, port).items() if k != "failures"}
            for port in cases}


def parse(reply):
    if (reply.get("kind") != "reply" or reply.get("finish-reason") != "stop"
            or reply.get("truncated?")):
        return None
    text = (reply.get("text") or "").strip()
    if text == "ready":
        return {"ready": True}
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if (isinstance(data, dict) and set(data) == {"command"} and isinstance(data["command"], str)
            and 0 < len(data["command"]) <= 65000 and "\0" not in data["command"]):
        return data


class Assignment:
    def __init__(self, path, case, arm, send, pool, slots=None):
        self.journal = solve.Journal(path)
        self.start = time.time()
        self.until = self.journal.start + LIMIT
        self.path, self.case, self.arm = path, case, arm
        self.send, self.pool = send, pool
        self.ports = [*case.scopes, "integration"]
        self.workers, self.calls, self.tests, self.memo = {}, {}, {}, {}
        self.elapsed = lambda: time.monotonic() - self.journal.start
        self.control = self.journal.event
        self.submissions = 0
        self.slots = slots
        self.capacity = slots or 2
        self.next_wake = self.refutations = self.truncated = self.peak = 0
        self.reconsider = False

    def policy(self, role, **event):
        start = time.monotonic()
        key = json.dumps(event, sort_keys=True)
        cached = key in self.memo
        if not cached:
            self.memo[key] = self.send("project", event=event)
        result = self.memo[key]
        self.control(role, "policy", input=event, decision=result, cached=cached,
                     elapsed=time.monotonic() - start)
        return result

    def proof(self, op, **args):
        state = self.send(op, **args)
        self.control("goal", op, input=args, state=state)
        self.pending = {row["role"]: row for row in state["pending"]}
        return state

    def refute(self, worker):
        ticket = self.pending["implement"]
        key = worker.key
        if self.send("known", ticket=ticket["ticket"], experiment=key)["known"]:
            self.control(worker.id, "known", candidate=key)
            return
        self.proof("resume", ticket=ticket["ticket"], value=False, experiment=key)
        retry = self.pending["implement"]
        require(retry["kind"] == "repair" and retry["checkpoint"] == ticket["checkpoint"]
                and retry["ticket"] != ticket["ticket"]
                and self.send("known", ticket=retry["ticket"], experiment=key)["known"],
                "Failed to retain refutation")
        self.refutations += 1
        self.reconsider = True
        self.control(worker.id, "backjump", candidate=key, checkpoint=retry["checkpoint"])

    def request(self, w, feedback=None):
        if feedback:
            note = feedback + f"\nRemaining wall time {max(0, int(self.until - time.monotonic()))}s."
            note = "".join(c for c in note if ord(c) >= 32 or c in "\t\r\n")
            self.control(w.id, "feedback", text=note)
            w.messages.append(dict(role="user", content=note))
        while len(w.messages) > 4 and len(json.dumps(w.messages)) > 108000:
            del w.messages[2:4]
            self.control(w.id, "compaction")
        if time.monotonic() >= self.until:
            return
        deadline = int((time.time() + self.until - time.monotonic()) * 1000)
        require(len(self.calls) < self.capacity and all(peer is not w for peer in self.calls.values()), "No free model slot")
        uid = self.control(w.id, "model_request", deadline=deadline, occupied=len(self.calls)+1)
        self.peak = max(self.peak, len(self.calls)+1)
        self.calls[uid] = w
        self.send("start", id=uid, call=dict(id=uid, messages=w.messages, deadline=deadline))

    def open(self):
        state = self.proof("seek", capacity=self.capacity, reserve=0)
        require(state["limits"]["agents"] == self.capacity, "Interpreter clamped requested capacity")
        base = actors.package(self.case)
        stub = check(base, self.case.cases, "integration")
        require(not stub["ok"], "Expected failing stub")
        self.control("goal", "reproduce", outcome=stub)
        self.proof("resume", ticket=self.pending["reproduce"]["ticket"], value=True)
        self.allocate()
        require(bool(self.workers), "No initial workers")

    def allocate(self):
        base = actors.package(self.case)
        if self.slots:
            plan = self.policy("goal", admitted=list(self.workers), capacity=self.capacity,
                               refutations=self.refutations, truncated=self.truncated,
                               green=sum(w.green for w in self.workers.values()),
                               seconds=int(self.elapsed()))
        else:
            plan = self.policy("goal", launch=True)
        self.next_wake = plan.get("wake", 0)
        self.reconsider = False
        require(plan["effect"] == "launch" and len(self.workers)+len(plan["workers"]) <= self.capacity,
                "Invalid project plan")
        text = actors.prompt(self.case, "autolith").replace("native editing tools", "shell commands")
        text = text.replace("the next native tool call, or a small batch of independent writes",
                            "one JSON command")
        for spec in plan["workers"]:
            role = spec["id"]
            require(role.isascii() and role.isalpha() and role not in self.workers, "Invalid new role")
            work = self.path / role
            checkout(work, self.case)
            w = SimpleNamespace(id=role, work=work, files=base, key=wired.digest(base), results={},
                                future=None, checks={}, green=False, messages=[
                                    dict(role="system", content=OS_PROMPT),
                                    dict(role="user", content=text + "\n" + spec["brief"])])
            self.control(role, "admitted", slot=len(self.workers)+1, ceiling=self.capacity)
            self.workers[role] = w
            self.request(w)

    def reply(self, done):
        w = self.calls.pop(done["id"])
        r = done["result"]
        self.control(w.id, "model_response", request=done["id"], queue=done["queue-ns"],
                     usage=r.get("usage"), finish=r.get("finish-reason"), outcome=r.get("kind"))
        require(r.get("kind") == "reply", "Transport failure")
        w.messages.append(dict(role="assistant", content=r.get("text") or "[empty response]"))
        action = parse(r)
        if not action:
            if r.get("finish-reason") == "length":
                self.truncated += 1
                self.reconsider = True
            self.request(w, 'Nothing executed. Use a short {"command":"..."} or the literal ready. '
                         'The last finish reason was ' + str(r.get("finish-reason")))
        elif action.get("ready"):
            self.submissions += 1
            self.control(w.id, "ready", candidate=w.key)
            return self.inspect(w, True, False, "")
        else:
            self.control(w.id, "command", command=action["command"])
            w.future = self.pool.submit(cli, w.work, action["command"], max(.1, min(45, self.until-time.monotonic())))

    def inspect(self, w, ready, changed, note):
        w.ready, w.changed, w.note = ready, changed, note
        rows = [dict(id=i, value=int(not r["ok"])) for i, r in w.results.items()]
        decision = self.policy(w.id, arm=self.arm, rows=rows, ready=ready, changed=changed)
        effect = decision["effect"]
        if effect == "check":
            for i in decision["ports"]:
                key = (w.key, i)
                require(i not in w.results and 0 <= i < len(self.ports), "Invalid public request")
                self.control(w.id, "check", candidate=w.key, port=self.ports[i], cached=key in self.tests)
                if key not in self.tests:
                    self.tests[key] = self.pool.submit(check, w.files, self.case.cases, self.ports[i])
                w.checks[i] = self.tests[key]
            return
        if effect == "deliver":
            require(ready and len(rows) == 4 and all(r["value"] == 0 for r in rows), "No public proof")
            state = self.proof("resume", ticket=self.pending["implement"]["ticket"], value=True)
            require(state["status"] == "completed" and state["support"] == 2, "Incomplete join")
            return w
        if effect == "repair":
            require(any(r["value"] == 1 for r in rows), "Refutation without failure")
            self.refute(w)
            note += "\nIndependent public results for " + w.key + " (repair failures):\n"
            note += json.dumps({self.ports[i]: r for i, r in w.results.items()})[:6500]
        elif effect == "verified":
            w.green = True
            self.reconsider = True
            note += "\nAll four public groups passed. Reply with the single word ready to submit."
        else:
            require(effect == "ask", "Unknown project decision")
        self.request(w, note)

    def collect(self, w):
        if w.future and w.future.done():
            result = w.future.result()
            w.future = None
            files = snapshot(w.work, self.case)
            key = wired.digest(files)
            changed = key != w.key
            if changed:
                if w.green:
                    self.reconsider = True
                    w.green = False
                w.files, w.key, w.results = files, key, {}
            self.control(w.id, "observation", candidate=w.key, changed=changed, **result)
            return self.inspect(w, False, changed, json.dumps(result))
        if w.checks and all(f.done() for f in w.checks.values()):
            for i, future in w.checks.items():
                w.results[i] = future.result()
                self.control(w.id, "receipt", candidate=w.key, port=self.ports[i], outcome=w.results[i])
            w.checks.clear()
            return self.inspect(w, w.ready, w.changed, w.note)

    def run(self):
        self.open()
        while time.monotonic() < self.until:
            for w in self.workers.values():
                winner = self.collect(w)
                if winner:
                    return winner, True
            if self.calls:
                for done in self.send("poll")["ready"]:
                    if time.monotonic() >= self.until:
                        break
                    winner = self.reply(done)
                    if winner:
                        return winner, True
            if self.slots and (self.reconsider or (self.next_wake and self.elapsed() >= self.next_wake)):
                if time.monotonic() < self.until:
                    self.allocate()
            time.sleep(.05)
        candidates = [dict(id=w.id, passed=sum(r["passed"] for r in w.results.values()))
                      for w in self.workers.values()]
        choice = self.policy("goal", candidates=candidates)
        return self.workers[choice["id"]], False


def preflight():
    assignments = protocol()
    require(len(assignments) == 12, "Unpaired assignments")
    case = actors.receipt_case(wired.PROJECTS["aplenty"])
    require(parse(dict(kind="reply", text="ready", **{"finish-reason": "length"})) is None,
            "Length stop was accepted")
    with tempfile.TemporaryDirectory() as tmp, solve.BridgeSessions(Path(tmp)) as sessions, \
            ThreadPoolExecutor(max_workers=4) as pool:
        def controlled(op, **payload):
            if op == "start":
                return {"started": payload["id"]}
            return send(op, **payload)

        a = Assignment(Path(tmp), case, "adaptive", controlled, pool)
        with sessions.issue(a.journal) as send:
            a.open()
            require(len(a.calls) == 2, "Two concurrent requests expected")
            def policy(rows, arm="adaptive", ready=False):
                return a.policy("test", arm=arm, changed=True, ready=ready,
                                rows=[dict(id=i, value=x) for i, x in rows])
            first = policy([])
            failed = policy([(3, 1)])
            passed = policy([(3, 0)])
            require(first["ports"] == [3] and failed["ports"] == [1] and passed["ports"] == [0]
                    and policy([], "parallel")["ports"] == [3, 0, 1, 2], "Bad split")
            print("Controlled choices", [x["choice"] for x in (first, failed, passed)])
            require(policy([(3, 1), (1, 1)])["effect"] == "repair", "Missing repair")
            complete = [(3, 0), (0, 0), (1, 0), (2, 0)]
            require(policy(complete)["effect"] == "verified"
                    and policy(complete, ready=True)["effect"] == "deliver", "Bad delivery")
            require(a.policy("test", candidates=[dict(id="a", passed=1), dict(id="b", passed=4)])["id"] == "b",
                    "Cutoff did not rank candidates")
            uid, w = next(iter(a.calls.items()))
            command = 'echo "# offline test" >> scheduler/syntax.py && python3 -I check.py'
            a.reply(dict(id=uid, result={"kind": "reply", "text": json.dumps({"command": command}),
                                         "finish-reason": "stop"}, **{"queue-ns": 0}))
            require(w.future.result()["exit"] in (0, 1) and "bwrap:" not in w.future.result()["output"],
                    "Offline CLI failed")
            a.collect(w)
            while w.checks:
                for future in w.checks.values():
                    future.result()
                a.collect(w)
            require("repair failures" in w.messages[-1]["content"] and len(w.results) == 2, "No feedback")
            a.refute(w)
            w.results = {i: {"ok": True} for i in range(4)}
            require(a.inspect(w, True, False, "") is w, "No controlled join")
            send("cancel")
        for capacity in (4, 8):
            folder=Path(tmp)/str(capacity)
            folder.mkdir()
            job=Assignment(folder, case, f"slots{capacity}", controlled, pool, capacity)
            with sessions.issue(job.journal) as send:
                job.open()
                require(len(job.calls)==2 and job.next_wake==45,"Incorrect opening")
                job.refutations=1
                job.allocate()
                require(len(job.calls)==4,"Failure did not open a second pair")
                first=next(iter(job.workers.values()))
                first.green=True
                job.refutations=3
                job.allocate()
                require(len(job.calls)==4 and job.next_wake==0,"Expanded after public success")
                first.green=False
                job.refutations=1
                job.truncated=1
                job.allocate()
                require(len(job.calls)==min(6,capacity),"Length stop did not increase demand")
                job.journal.start-=135
                job.allocate()
                job.allocate()
                require(len(job.calls)==job.peak==len(job.workers)==capacity,"Slot allocation mismatch")
                print("Controlled peak",job.peak,"roles",list(job.workers))
                send("cancel")
    print("Controlled preflight passed. No provider calls.")


def audit(root, job):
    found = set()
    for path in (root / "model-traces").glob("*/*.request.json.gz"):
        with gzip.open(path) as src:
            r = json.load(src)
        uid = r["requestId"]
        if uid not in job.journal.request_times:
            continue
        body = r["request"]
        require(uid not in found and body["model"] == solve.pilot.MODEL
                and body["temperature"] == 1 and body["max_tokens"] == 8192
                and body["chat_template_kwargs"] == {"enable_thinking": True, "reasoning_effort": "xhigh"}
                and body["messages"][0]["content"] == OS_PROMPT, "Unexpected request")
        found.add(uid)
    # A peer may have been cancelled before reaching transport.
    missing = set(job.journal.request_times) - found
    require(missing <= set(job.calls), "No trace for a consumed reply")
    return len(found)


def assignment(root, sessions, task):
    path = root / (task["block"] + "-" + task["arm"])
    path.mkdir()
    spec = wired.PROJECTS[task["project"]]
    case = actors.receipt_case(spec)
    job = Assignment(path, case, task["arm"], None, None, task.get("slots"))
    with sessions.issue(job.journal) as send, ThreadPoolExecutor(max_workers=4) as pool:
        job.send, job.pool = send, pool
        job.control("goal", "assignment", task=task, start=job.start, limit=LIMIT, ports=job.ports)
        winner, ready = job.run()
        job.control("goal", "selection", winner=winner.id, candidate=winner.key, ready=ready,
                    outstanding=list(job.calls))
        send("cancel")
        job.control("goal", "closed")
        save(path / "package.json", winner.files)
        public = grade(winner.files, case.cases)
        seconds = job.elapsed()
        frozen = dict(**task, winner=winner.id, candidate=winner.key, public=public, ready=ready,
                      start=job.start, end=time.time(), seconds=seconds, submissions=job.submissions)
        save(path / "frozen.json", frozen)
    pkg = load(path / "package.json")
    require(wired.digest(pkg) == winner.key and pkg["scheduler/__init__.py"] == case.driver, "Invalid freeze")
    hidden = grade(pkg, wired.cases(spec, True))
    correct = all(x["ok"] for x in [*public.values(), *hidden.values()])
    traces = audit(root, job)
    events = [json.loads(row) for row in (path / "events.jsonl").read_text().splitlines()]
    choices = [e for e in events if "choice" in e.get("decision", {})]
    summary = dict(**frozen, heldOut=hidden, correct=correct, delivered=correct and ready and seconds <= LIMIT,
                   includingGrading=job.elapsed(), requests=traces, consumed=sum(e["kind"] == "model_response" for e in events),
                   firstRequest=min(job.journal.requests), backjumps=sum(e["kind"] == "backjump" for e in events),
                   feedback=sum(e["kind"] == "feedback" for e in events),
                   choices=len(choices), informative=sum(e["decision"]["choice"]["selected"] != "none" for e in choices),
                   policySeconds=sum(e["elapsed"] for e in events if e["kind"] == "policy"))
    summary.update(peakOutstanding=job.peak, workers=list(job.workers), truncations=job.truncated,
                   measurements=len(job.tests))
    save(path / "result.json", summary)
    return summary


def compare(results, baseline=None):
    from flash_audit import compare as matched
    blocks = load(ARCHIVE / "verified.json")["results"]
    if baseline:
        for row in load(baseline)["results"]:
            if row["arm"] == "parallel":
                blocks[row["block"]]["parallel"] = row
    for row in results:
        blocks[row["block"]][row["arm"]] = row
    if results[0].get("slots"):
        pairs = [(a,b) for b in ("slots4","slots8") for a in ("parallel","legacy","autolith")
                 if all(a in v and b in v for v in blocks.values())]
        if all("slots4" in v and "slots8" in v for v in blocks.values()):
            pairs.append(("slots4","slots8"))
        return {f"{a}/{b}": {key: matched(blocks,a,b,key) for key in ("delivered","correct")}
                for a,b in pairs}
    return {f"{a}/{b}": {key: matched(blocks, a, b, key) for key in ("delivered", "correct")}
            for b in ("adaptive", "parallel") for a in ("parallel", "legacy", "autolith") if a != b}


def run(root, slots=None, baseline=None):
    root.mkdir(mode=0o700)
    started = time.time()
    completed = []
    terminal = dict(start=started, results=completed, status="interrupted")
    try:
        tasks = protocol(slots)
        baseline_pin = digest(baseline) if baseline else None
        models = solve.pilot.http("/v1/models", timeout=5)["data"]
        require(any(m["id"] == solve.pilot.MODEL and m["root"] == solve.manifest()["model"]
                    for m in models), "Unmatched model")
        save(root / "plan.json", dict(tasks=tasks, model=solve.manifest()["model"], seconds=LIMIT,
                                      tokens=8192, policy=digest(HERE / "policy.lain"),
                                      adapter=digest(Path(__file__)), baseline=baseline_pin,
                                      allocation=digest(HERE / "slots.lain")))
        with solve.BridgeSessions(root) as sessions:
            for task in tasks:
                print("Starting", task, time.time(), flush=True)
                save(root / "progress.json", dict(current=task, start=time.time(), completed=completed))
                row = assignment(root, sessions, task)
                completed.append(row)
                print("Finished", task, row["seconds"], row["delivered"], flush=True)
                save(root / "progress.json", dict(current=None, completed=completed))
        require(not baseline or digest(baseline)==baseline_pin, "Changed baseline")
        terminal.update(status="complete", comparisons=compare(completed, baseline))
    except BaseException as exc:
        terminal.update(error=type(exc).__name__)
        raise
    finally:
        terminal.update(end=time.time(), wall=time.time() - started)
        save(root / "terminal.json", terminal)


if __name__ == "__main__":
    os.umask(0o077)
    os.environ["LAIN_FLASH_PROJECTS"] = "1"
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--test", action="store_true")
    group.add_argument("--run", type=Path)
    parser.add_argument("--slots", type=int, nargs="+", choices=(4, 8))
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    if args.test:
        preflight()
    else:
        run(args.run.resolve(), args.slots, args.baseline)
