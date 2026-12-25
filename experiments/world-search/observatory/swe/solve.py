"""Fresh three-issue DDB pilot. The only model path uses Heuristic's traced transport."""
import argparse
import contextlib
import gzip
import briefings
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import threading
import time
import uuid

from score import ARCHIVE, HERE, OUT, digest, eligible, load, manifest, pinned, require, validate

pinned("pilot.py")
sys.path.insert(0, str(ARCHIVE))
import pilot

ROLES = ("reproduce", "implement")
SYSTEM = """Resolve the supplied issue offline. You have two hours including repairs.
Use exactly one JSON object per turn. Send {"command":"shell command"} to inspect,
edit or test the repository. Commands run in fresh offline containers with the
working tree persisted. Do not rely on files in /tmp surviving a turn. """
BRIEF = {
    "reproduce": """Design a standalone regression probe using only public issue information.
Return {"probe":"shell command"} to submit it. It must exit 1 on this clean broken
checkout and 0 on a correct fix. It must run from the repository root in a fresh
container without any files you edited. Test the behavior, not source text.""",
    "implement": """Find and fix the bug. Edit the working tree and test your work.
Return {"done":"summary"} to submit your working tree. A separate agent is
preparing a public check. Preserve other behavior.""",
}


@contextlib.contextmanager
def bridge(root):
    # Keep compiler output private to one interpreter. The opening clock
    # includes generation, even when the solve never needs an authoring JVM.
    with (tempfile.TemporaryDirectory(prefix="lain-compiler-") as classes,
          sp.Popen([HERE / "bridge.sh"], stdin=sp.PIPE, stdout=sp.PIPE,
                   env=dict(os.environ, LAIN_MODEL_TRACE_DIR=str(root / "model-traces"),
                            OBS_COMPILER_DIR=classes), text=True, encoding="utf-8") as jvm):
        def send(op, **payload):
            jvm.stdin.write(json.dumps(dict(op=op, **payload), ensure_ascii=False) + "\n")
            jvm.stdin.flush()
            line = jvm.stdout.readline()
            require(bool(line), "Lain driver exited")
            return json.loads(line)
        try:
            yield send
        finally:
            with contextlib.suppress(BrokenPipeError):
                jvm.stdin.close()
            try:
                jvm.wait(timeout=15)
            except sp.TimeoutExpired:
                jvm.kill()
                jvm.wait()


class BridgeSessions(contextlib.ExitStack):
    """Lease the trusted interpreter to one solve at a time.

    Start inside the first timed seek. Never retry a solve or send its
    inputs to an uncleared interpreter. Authoring workers are solve-local.
    """
    def __init__(self,root):
        super().__init__()
        self.root=root
        self.channel=None
        self.busy=False

    def __exit__(self,*args):
        self.channel=None
        return super().__exit__(*args)

    def _acquire(self,journal):
        start=time.monotonic()
        if self.channel is not None:
            try:
                idle=self.channel("ready").get("idle") is True
            except (OSError,ValueError):
                idle=False
            if not idle:
                self.close()
        fresh=self.channel is None
        if fresh:
            self.channel=self.enter_context(bridge(self.root))
            require(self.channel("ready").get("idle") is True,"New interpreter is busy")
        journal.event("architect","runtime",fresh=fresh,elapsed=time.monotonic()-start)

    @contextlib.contextmanager
    def issue(self,journal):
        require(not self.busy,"Concurrent bridge lease")
        self.busy=True
        scope=uuid.uuid4().hex
        started=finished=released=False

        def send(op,**fields):
            nonlocal started,finished
            require(not released and not finished and "scope" not in fields,"Invalid solve scope")
            require((op=="seek") == (not started),"Expected one opening seek")
            if not started:
                self._acquire(journal)
                started=True
            result=self.channel(op,scope=scope,**fields)
            if op=="cancel":
                require(result.get("cancelled") is True,"Solve was not closed")
                finished=True
            return result

        try:
            yield send
        finally:
            self.busy=False
            released=True
            if not finished:
                self.close()


def self_test():
    """Exercise the actual ticket and backjump path with controlled Booleans."""
    with tempfile.TemporaryDirectory() as tmp, bridge(Path(tmp)) as send:
        for fail_role in (None, "implement", "reproduce"):
            state = send("begin")
            pending = {r["role"]:r for r in state["pending"]}
            require(set(pending) == set(ROLES), "Missing initial branch")
            for role in sorted(ROLES, key=lambda r:r == fail_role):
                state = send("resume", ticket=pending[role]["ticket"], value=role != fail_role)
            if fail_role:
                retry, = state["pending"]
                original = pending[fail_role]
                require(retry["role"] == fail_role and retry["kind"] == "repair", "Wrong retry")
                require(retry["checkpoint"] == original["checkpoint"] and
                        retry["ticket"] != original["ticket"], "Incorrect recovery")
                state = send("resume", ticket=retry["ticket"], value=True)
            require(state["status"] == "completed" and state["support"] == 2, "Bad join")
            print(f"Controlled DDB path passed, failed branch = {fail_role}, final support = 2")


def preflight(tasks):
    """No trial is created until the deployment, sources and both images match."""
    errors = []
    m = manifest()
    pinned("eval_one.py")
    require(digest(ARCHIVE / "verified.parquet") == m["parquet_sha256"], "Dataset mismatch")
    require(sp.check_output(["git","-C",ARCHIVE / "upstream","rev-parse","HEAD"],
                            text=True).strip() == m["harness"], "Harness mismatch")
    try:
        models = pilot.http("/v1/models", timeout=4)["data"]
        if not any(d["id"] == pilot.MODEL and d.get("root") == m["model"] for d in models):
            errors.append("Flash deployment differs from the original pin")
    except (OSError, ValueError, KeyError) as error:
        errors.append("Flash unavailable: " + str(error))
    for task in tasks:
        iid = task["instance_id"]
        pin = load(ARCHIVE / "pins" / (iid + ".json"))
        require(eligible(iid) and pin["base_commit"] == task["base_commit"], "Bad controls")
        repo = ARCHIVE / "agent-sources" / iid
        def git(*args):
            return sp.check_output(["git","--no-optional-locks","-C",repo,*args],text=True).strip()
        require(git("rev-parse","HEAD") == task["base_commit"] and
                git("rev-list","--all","--count") == "1" and not git("status","--porcelain"),
                "Unexpected checkout for " + iid)
        proc = sp.run(["docker","image","inspect",pin["agent_image"],task["image"]],
                      text=True, capture_output=True, timeout=15)
        if proc.returncode:
            errors.append(iid + " Docker unavailable: " + proc.stderr.strip()[:160])
        else:
            agent, grader = json.loads(proc.stdout)
            require(agent["Id"] == pin["agent_image"] and pin["digest"] in grader["RepoDigests"],
                    "Unexpected Docker images")
    if errors:
        raise SystemExit("\n".join(errors))


def exploratory_action(value):
    if not isinstance(value,dict) or len(value)!=1:
        return False
    op,arg=next(iter(value.items()))
    if op=="try":
        return isinstance(arg,dict)
    if op=="split" and isinstance(arg,dict):
        return briefings.bound_plan(arg)
    return (op in ("command","probe","guard","split","revise","done","use","share","drop")
            and isinstance(arg,str) and bool(arg.strip()))


class Journal:
    def __init__(self, path):
        self.path = path
        self.last = {}
        self.at = {}
        self.start = time.monotonic()
        self.requests = []
        self.request_times = {}
        self.tokens = 0
        self.lock = threading.Lock()

    def event(self, role, kind, **fields):
        with self.lock:
            return self._append(role, kind, fields)

    def _append(self, role, kind, fields):
        event_id = str(uuid.uuid4())
        elapsed = time.monotonic() - self.start
        row = dict(id=event_id, after=self.last.get(role), seconds=elapsed,
                   role=role, kind=kind, **fields)
        with (self.path / "events.jsonl").open("a") as out:
            out.write(json.dumps(row) + "\n")
        self.last[role] = event_id
        self.at[role] = elapsed
        if kind == "model_request":
            self.requests.append(elapsed)
            self.request_times[event_id] = elapsed
        return event_id

    def progress(self, status, stages, elapsed=None):
        pilot.write(self.path / "progress.json",
                    dict(status=status, stages=stages, requests=self.requests, tokens=self.tokens,
                         seconds=time.monotonic()-self.start if elapsed is None else elapsed))


class Worker(pilot.Arm):
    """Use exactly the pinned campaign's offline Docker tools and patch exporter."""
    @staticmethod
    def repository(task):
        return ARCHIVE / "agent-sources" / task["instance_id"]

    def __init__(self, task, role, path, journal, *, brief=None, context=""):
        self.task, self.journal = task, journal
        iid = task["instance_id"]
        pin = load(ARCHIVE / "pins" / (iid + ".json"))
        super().__init__(path, role, self.repository(task), pin["agent_image"], False)
        self.messages = [dict(role="system", content=SYSTEM+(BRIEF[role] if brief is None else brief)),
                         dict(role="user", content=task["problem_statement"]+context)]
        self.start = time.monotonic()
        self.deadline = int(time.time()*1000)+7200000
        self.journal.event(role,"start",deadline=self.deadline)
        shutil.copytree(self.repo, self.work, symlinks=True)

    def record(self, **row):
        self.journal.event(self.arm, row.pop("event"), **row)

    def request(self):
        self.remaining()
        # Leave room for the direct Flash completion cap in the original window.
        while True:
            count = pilot.http("/tokenize",dict(model=pilot.MODEL, messages=self.messages,
                               chat_template_kwargs=pilot.SETTINGS["chat_template_kwargs"]),
                               timeout=self.remaining())["count"]
            if count <= 131072 - 12288:
                break
            require(len(self.messages)>4, "One turn exceeds the context budget")
            del self.messages[2:4]
            self.record(event="compaction",tokens=count)
        key = self.record_request(deadline=self.deadline)
        return dict(id=key, messages=self.messages, deadline=self.deadline)

    def record_request(self,**fields):
        # Check the surviving system and issue messages after compaction.
        if hasattr(self,"briefing"):
            text,receipt=self.briefing
            system=self.messages[0]["content"]
            if "guide" in receipt:
                require(sum(receipt["guide"].values())==len(system)-len(SYSTEM),
                        "Changed instruction length")
            require(system.startswith(SYSTEM) and
                    briefings.fingerprint(system[len(SYSTEM):])==receipt["instructions"] and
                    self.messages[1]["content"].endswith(text) and
                    briefings.fingerprint(text)==receipt["evidence"],"Lost current briefing")
            fields["briefing"]=receipt
        return self.journal.event(self.arm,"model_request",**fields)

    def feedback(self, text):
        # The compiler JSON decoder supports the common whitespace escapes.
        self.messages.append(dict(role="user",content="".join(
            c if ord(c)>=32 or c in "\t\r\n" else " " for c in text)))

    def step(self, reply, *, field=None, split=False, explore=False):
        self.remaining()
        usage = reply.get("usage") or {}
        self.journal.tokens += usage.get("total_tokens",0)
        self.record(event="model_response",usage=usage,finish=reply.get("finish-reason"),
                    **({"delivery":reply["delivery"]} if explore and "delivery" in reply else {}),
                    **({"requestId":reply["requestId"]} if "requestId" in reply else {}))
        if reply.get("kind") == "reply" and reply.get("finish-reason") == "tool_calls":
            # Native calls have no authority in the text protocol, even with text alongside.
            self.messages.append(dict(role="assistant",content="[unsupported native tool call]"))
            self.feedback("Nothing was run. Native tools are unavailable. Send one JSON object "
                          'as text, for example {"command":"pwd"}, or submit your result.')
            return None
        if reply.get("kind") == "reply" and reply.get("finish-reason") == "length":
            # A truncated prefix cannot authorize a command or a submission.
            self.messages.append(dict(role="assistant",content=reply.get("text") or "[truncated]"))
            self.feedback("Your response hit the token limit. Nothing was run. Send a shorter JSON action.")
            return None
        require(reply.get("kind") == "reply" and reply.get("finish-reason") == "stop"
                and not reply.get("truncated?"), "Incomplete model response")
        self.messages.append(dict(role="assistant",content=reply["text"]))
        try:
            text = reply["text"].strip()
            if text.startswith("```") and text.endswith("```"):
                text = text.partition("\n")[2][:-3].strip()
            value = ({"plan":text} if field=="plan" and text.startswith("(")
                     else json.loads(text))
            key = field or ("probe" if self.arm == "reproduce" else "done")
            if isinstance(value,dict) and len(value)==1:
                if explore:
                    op, arg = next(iter(value.items()))
                    resolved=briefings.resolve(value,getattr(self,"recall",{}))
                    if resolved is None:
                        self.feedback("Nothing ran. Only use a probe reference in your current briefing.")
                        return None
                    if (exploratory_action(resolved) or
                        (op=="alongside" and isinstance(arg,list) and len(arg)==2
                         and all(map(exploratory_action,resolved["alongside"])))):
                        self.record(event="submitted", action=op, submission=arg)
                        return resolved
                    self.feedback("Invalid exploratory action. Return one supported JSON object.")
                    return None
                if isinstance(value.get(key),str) and value[key].strip():
                    self.record(event="submitted",submission=value[key])
                    return value[key]
                if split and isinstance(value.get("split"), str):
                    return {"split": value["split"]}
                if isinstance(value.get("command"),str):
                    self.feedback(self.tool("cli",[value["command"]]))
                    return None
        except json.JSONDecodeError:
            pass
        self.feedback("Return one JSON object using the specified command or submission field.")
        return None

    def apply_draft(self, patch):
        args = self.docker_args
        self.docker_args = lambda: args()+["-v",f"{patch}:/candidate.patch:ro"]
        try:
            result = self.tool("cli",["git apply --whitespace=nowarn /candidate.patch"])
            require(result.startswith("exit 0\n"), "Cannot integrate draft")
        finally:
            self.docker_args = args

    def run_cli(self, arm, command):
        if hasattr(self, "tools"):
            return self.tools.run(arm, command)
        return arm.tool("cli", [command])

    @contextlib.contextmanager
    def checkout(self, patch=None, role=None):
        # Apply only a frozen patch to an independent clean checkout.
        with tempfile.TemporaryDirectory(dir=self.path) as tmp:
            check = pilot.Arm(Path(tmp), role or self.arm, self.repo, self.image, False)
            check.start = self.start
            check.record = lambda **row: self.journal.event(check.arm, row.pop("event"), **row)
            shutil.copytree(self.repo, check.work, symlinks=True)
            if patch and patch.stat().st_size:
                args = check.docker_args
                check.docker_args = lambda: args()+["-v",f"{patch}:/candidate.patch:ro"]
                output = self.run_cli(check,"git apply --whitespace=nowarn /candidate.patch")
                require(output.startswith("exit 0\n"), "Candidate patch failed to apply")
                check.docker_args = args
            yield check

    def experiment(self, role, command, patch):
        with self.checkout(patch, role) as child:
            output = self.run_cli(child, command)
            child.freeze(self.task["base_commit"])
            return output, (child.path / "submission.patch").read_bytes()

    def edit(self, command):
        output = self.run_cli(self, command)
        self.freeze(self.task["base_commit"])
        return output, (self.path / "submission.patch").read_bytes()

    def adopt(self, patch):
        with self.checkout(patch) as child:
            self.work.rename(child.path / "previous")
            child.work.rename(self.work)

    def timed_check(self, command, patch):
        # Measure the worker, including checkout and cleanup. The owner
        # may be processing other results when this one finishes.
        started = time.monotonic_ns()
        verdict, output = self.check(command,patch)
        return verdict, output, max(1,(time.monotonic_ns()-started+999999)//1000000)

    def check(self, command, patch=None):
        with self.checkout(patch) as check:
            output = self.run_cli(check, command)
            if not output.startswith(("exit 0\n","exit 1\n")):
                if output.startswith("exit 125\n"):
                    raise RuntimeError("Docker failed to start probe")
                return None, output
            return output.startswith("exit 0\n"), output


def audit_transport(root, requests):
    pending = {r["id"] for r in requests}
    for path in (root / "model-traces").glob("*/*.request.json.gz"):
        with gzip.open(path) as src:
            record = json.load(src)
        if record["requestId"] in pending:
            body = record["request"]
            require(body["model"] == pilot.MODEL and body["temperature"] == 1.0 and
                    body["max_tokens"] == 12288 and
                    body["chat_template_kwargs"]["enable_thinking"] is True and
                    body["chat_template_kwargs"]["reasoning_effort"] == "xhigh",
                    "Unexpected model settings")
            expected = next(r for r in requests if r["id"]==record["requestId"])
            if "messages" in expected:
                require(body["messages"]==expected["messages"],"Transport changed the agent context")
            pending.remove(record["requestId"])
    require(not pending, "Missing shared model trace")


def work(task, root, send, path, journal, stages, worker_type=Worker, audit=audit_transport):
    state = send("begin")
    journal.event("owner","opened",state=state)
    workers = {r:worker_type(task,r,path / r,journal) for r in ROLES}
    pending = {}
    first = True
    probe = None
    while state["status"] == "suspended":
        tickets = {r["role"]:r for r in state["pending"]}
        active = [r for r in ROLES if r in tickets and r not in pending]
        require(active, "No available task for a pending receipt")
        for r in active:
            stages[r] = "running"
        journal.progress("running", stages)
        requests = [workers[r].request() for r in active]
        journal.progress("running", stages)
        responses = send("complete", calls=requests)["replies"]
        require(len(responses)==len(active), "Missing model response")
        if first:
            audit(root, requests)
            first = False
        for role, response in zip(active, responses):
            submitted = workers[role].step(response)
            if submitted:
                pending[role] = submitted
        for role in ROLES:
            if role not in pending or (role=="implement" and probe is None):
                continue
            draft = pending.pop(role)
            worker = workers[role]
            if role=="reproduce":
                passes, output = worker.check(draft)
                require(passes is not None, "Probe execution error")
                ok = not passes
                if ok:
                    probe = draft
                else:
                    worker.feedback("The public check passed on the broken base. Repair it.\n"+output)
            else:
                worker.freeze(task["base_commit"])
                patch = worker.path / "submission.patch"
                ok, output = worker.check(probe,patch)
                require(ok is not None,"Probe execution error")
                if not ok:
                    worker.feedback("The following public check failed. Repair the patch.\n"+probe+"\n"+output)
            ticket = tickets[role]
            state = send("resume", ticket=ticket["ticket"], value=ok)
            stages[role] = "done" if ok else "pending"
            journal.event("owner","receipt",target=role,value=ok,request=ticket,
                          dependsOn=journal.last[role],state=state)
            if not ok:
                retry = next((r for r in state["pending"] if r["role"]==role),None)
                require(retry and retry["checkpoint"]==ticket["checkpoint"] and
                        retry["kind"]=="repair" and retry["ticket"]!=ticket["ticket"],
                        "Recovery failed to restore the contributing branch")
    require(state["status"]=="completed" and state["support"]==2, "Unverified integration")


def grade(root, iid, path):
    """Reuse the pinned harness under a fresh root with one infrastructure retry."""
    attempts = []
    patch = path / "submission.patch"
    fingerprint = digest(patch)
    for n in (1,2):
        tag = f"verified20-lain-{n}"
        evidence = root / "logs/run_evaluation" / tag / "lain" / iid / "evidence.json"
        start = time.monotonic()
        with (path / f"grader-{n}.log").open("w") as log:
            proc = sp.Popen([ARCHIVE/"venv/bin/python","-B",root/"eval_one.py",iid,"lain",str(n)],
                            cwd=root,stdout=log,stderr=sp.STDOUT,start_new_session=True)
            try:
                proc.wait(timeout=1800)
            except sp.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.wait()
                sp.run(["docker","rm","-f",f"sweb.eval.{iid}.{tag}"],capture_output=True)
        record = load(evidence) if evidence.exists() else {}
        attempt = dict(attempt=n,valid=False,patch_sha256=fingerprint,
                       elapsed_seconds=time.monotonic()-start,report=record.get("upstream",{}))
        if record:
            try:
                validate(path,attempt,evidence)
                attempt["valid"] = True
            except (ValueError, KeyError, OSError):
                pass
        attempts.append(attempt)
        pilot.write(path / "grades.json",attempts)
        if attempt["valid"]:
            return attempt["report"]["resolved"]
    return None


def solve(task, root, send):
    iid = task["instance_id"]
    path = root / "runs" / (iid + "-lain")
    path.mkdir(parents=True)
    journal = Journal(path)
    stages = {"reproduce":"pending","implement":"pending","grade":"pending"}
    status = "complete"
    try:
        try:
            work(task,root,send,path,journal,stages)
        except pilot.Stop as stop:
            status = str(stop)
            if status != "wall_timeout":
                raise
            # As in the original protocol, grade the working tree at the deadline.
            developer = pilot.Arm(path/"implement","implement",ARCHIVE/"agent-sources"/iid,
                                  load(ARCHIVE/"pins"/(iid+".json"))["agent_image"],False)
            developer.freeze(task["base_commit"])
        elapsed = time.monotonic() - journal.start
        submission = path / "submission.patch"
        shutil.copyfile(path / "implement/submission.patch",submission)
        stages["grade"] = "running"
        journal.event("owner","frozen",status=status,sha256=digest(submission))
        journal.progress("grading",stages,elapsed)
        resolved = grade(root,iid,path)
        stages["grade"] = "done" if resolved is not None else "stopped"
        journal.event("owner","graded",resolved=resolved)
        journal.progress("graded" if resolved is not None else "ungraded",stages,elapsed)
        print(iid, status, "resolved", resolved, "seconds", round(elapsed,2), flush=True)
    except BaseException as e:
        journal.event("owner","stopped",reason=type(e).__name__)
        journal.progress("stopped",stages)
        raise


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=("test","preflight","live"))
    parser.add_argument("--agents",type=int,help="Upper bound on simultaneous model requests")
    parser.add_argument("--planner-reserve",type=int,choices=(0,1),default=1,
                        help="Idle planner processes allowed to start before any plan")
    args = parser.parse_args()
    if args.agents is not None and (args.agents<1 or args.mode!="live"):
        parser.error("--agents requires live mode and a positive capacity")
    if args.mode=="test":
        self_test()
        return
    tasks = manifest()["tasks"][:3]
    preflight(tasks)
    if args.mode=="preflight":
        print("Verified Flash, three bases, controls, agent and grader image pins.")
        return
    from graph_solve import campaign
    campaign(tasks,capacity=args.agents,reserve=args.planner_reserve)


def initialize():
    OUT.mkdir(parents=True,exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=OUT,prefix="graph-"))
    print(root,flush=True)
    for name in ("pilot.py","eval_one.py"):
        shutil.copyfile(pinned(name),root/name)
    for name in ("upstream","verified.parquet","pins"):
        (root/name).symlink_to(ARCHIVE/name)
    return root


if __name__=="__main__":
    main()
