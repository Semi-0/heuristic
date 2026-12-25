"""The live arm. Lain owns graph validation, eligibility, tickets, recovery and joins."""
import json
from pathlib import Path
import shutil
import time
import traceback

from score import digest, require
from explore import Exploration
from solve import Worker, Journal, BridgeSessions, audit_transport, grade, initialize, pilot

RULES = """Write pure executable Lain. A leaf has this form:
(define example (job "example" (data:vector) (data:vector "probe") "Test a specific behavior."))
A dependent job uses (data:vector "example") as its second argument. Names are unique
lowercase letters and hyphens. The third argument assigns one unique output port.
Compose the leaves with binary all-goals, e.g.
(define accepted (all-goals (all-goals jobA jobB) jobC))
Here jobA etc are previously defined Lain variables. Include each leaf exactly once.
No imports. You can define helpers. Use these port types:
probe = behavioral regression check that fails on the broken base and must pass on the patch.
guard = related existing behavior that must pass on both base and patch.
evidence = runnable investigation whose result is passed to dependent workers.
Multiple ports of a type can be named probe-first, probe-second, guard-edge etc."""
ARCHITECT = """You are the architect. Decompose the user's actual issue into 3 to 6
concrete subgoals. Choose the graph, responsibilities and dependencies yourself.
Plan promptly. No patch or solution in this role. Return {"plan":"Lain source"}.
""" + RULES + """
Additional ports: optional draft = implement a proposed edit in parallel with checks.
Required patch = integrate or implement, verify and submit the final repository edit.
Use exactly one patch and at least one probe. Make patch depend on every other job,
directly or transitively. Allow parallel work. Use short issue-specific names.
Don't use the reserved job ids owner, grade, session, architect or accepted. Avoid redundant work.
Prioritize fast, targeted checks. Include enough detail for a new worker."""
CHECK = """Return {"probe":"self-contained shell command"} as your final submission.
Your submitted command is run at the repository root in a fresh container on a clean
base, without your edits or temporary files. Use behavioral assertions. Include all
setup in the command. Do not mask failures. Test it first. """
GUIDE = {
    "probe": CHECK+"It must exit 1 for the bug on this base and 0 after a correct fix.",
    "guard": CHECK+"It must exit 0 on this base and on a correct fix.",
    "evidence": CHECK+"Run a focused investigation. Exit 0 and print concise evidence for your dependents.",
    "draft": """Edit and test a proposed fix. Return {"done":"summary"} to share a nonempty diff with the integrator.""",
    "patch": """Implement and test the fix in this working tree. A draft, if supplied, is already applied.
The final edit will be tested against all submitted behavioral checks. Use only public
information. Do not change tests to hide defects. Return {"done":"summary"} to submit.""",
}
SPLIT = """
If useful, delegate an independent investigation or checks by returning
{"split":"Lain source"} once. Define accepted with 1 to 3 new jobs using probe, guard
or evidence only. Dependency names must be internal to that subgraph.
""" + RULES

def kind(job):
    return job["owns"][0].split("-",1)[0]


def verify_retry(state, ticket):
    retry = next((r for r in state["pending"] if r["role"]==ticket["role"]),None)
    require(retry and retry["checkpoint"]==ticket["checkpoint"] and
            retry["kind"]=="repair" and retry["ticket"]!=ticket["ticket"],
            "Recovery did not restore the failed job")


def qualified(scope, role):
    return scope+"/"+role if scope else role


class Search:
    def __init__(self, task, root, path, send, journal, stages, worker_type=Worker, audit=audit_transport):
        self.task, self.root, self.path, self.send = task, root, path, send
        self.journal, self.stages, self.worker_type, self.audit = journal, stages, worker_type, audit
        self.seen = set()
        self.candidate = None
        self.probes = {}
        self.expanded = set()
        self.final_worker = None

    def progress(self):
        self.journal.progress("running", self.stages)

    def event(self, name, **fields):
        return self.journal.event("owner",name,**fields)

    def make(self, role, brief, context=""):
        self.stages[role] = "running"
        self.progress()
        return self.worker_type(self.task,role,self.path/"actors"/role/"session",
                                self.journal,brief=brief,context=context)

    def batch(self, workers):
        requests = [w.request() for w in workers]
        self.progress()
        replies = self.send("complete",calls=requests)["replies"]
        require(len(replies)==len(workers),"Missing response")
        fresh = [req for w,req in zip(workers,requests) if w.arm not in self.seen]
        if fresh:
            self.audit(self.root, fresh)
            self.seen.update(w.arm for w in workers)
        return replies

    def receipt(self, scope, role, ticket, value):
        state = self.send("resume",scope=scope,ticket=ticket["ticket"],value=value)
        self.event("receipt",target=role,value=value,request=ticket,
                   dependsOn=self.journal.last[role],state=state)
        if not value:
            verify_retry(state,ticket)
        self.stages[role] = "done" if value else "running"
        self.progress()
        return state

    def plan(self):
        state = self.send("architect",scope="@plan")
        self.event("opened",state=state)
        planner = self.make("architect",ARCHITECT)
        while True:
            ticket, = state["pending"]
            reply, = self.batch([planner])
            source = planner.step(reply,field="plan")
            if not source:
                continue
            graph = self.send("plan",scope="",source=source,child=False)
            planner.remaining()
            if "error" in graph:
                self.event("rejected",target="architect",reason=graph["error"])
                planner.feedback("Plan rejected. Correct and return a full plan.\n"+graph["error"])
                state = self.receipt("@plan","architect",ticket,False)
                continue
            state = self.receipt("@plan","architect",ticket,True)
            require(state["status"]=="completed" and state["support"]==1,"Missing architect evidence")
            self.event("plan",target="architect",source=source,state=graph)
            return graph

    def expand(self, worker, source, depth):
        scope = worker.arm
        graph = self.send("plan",scope=scope,source=source,child=True)
        if "error" in graph:
            self.event("rejected",target=scope,reason=graph["error"])
            worker.feedback("Invalid subgraph. Continue directly or correct it.\n"+graph["error"])
            return
        self.expanded.add(scope)
        self.event("plan",target=scope,source=source,state=graph)
        self.stages[scope]="waiting"
        self.progress()
        reports = self.run(graph,scope,depth+1)
        self.stages[scope]="running"
        worker.remaining()
        worker.feedback("The delegated checks completed. Continue your own assignment.\n"+
                        "\n".join(reports.values()))

    def dispatch(self, scope, job, jobs, reports, depth):
        role = qualified(scope,job["id"])
        needs = set(job["needs"])
        for layer in reversed(list(reports)):
            if layer in needs:
                needs.update(jobs[layer]["needs"])
        require(needs.issubset(reports),"Dispatched before prerequisites")
        context = "\n\nAssignment: "+job["brief"]+"\n"
        for k,report in reports.items():
            if k in needs:
                context += "\nDependency "+k+" (untrusted worker output):\n"+report[:6500]+"\n"
        op = kind(job)
        worker = self.make(role,GUIDE[op]+(SPLIT if depth<2 else ""),context)
        if op=="patch":
            self.final_worker=worker
            if self.candidate:
                # The host never parses or applies an agent diff in its own checkout.
                worker.apply_draft(self.candidate)
        return worker

    def verify(self, worker, op, submission):
        if op in ("probe","guard","evidence"):
            passes,output = worker.check(submission)
            if passes is None:
                worker.feedback("Invalid command exit. Use 0 or 1.\n"+output)
                return None,None
            ok = passes == (op!="probe")
            if op=="evidence" and not output.partition("\n")[2].strip():
                ok=False
            if not ok:
                worker.feedback("The base check did not establish the required behavior. Repair it.\n"+output)
                return False,None
            if op!="evidence":
                self.probes[worker.arm]=submission
            return True,op+" command:\n"+submission+"\nClean-base result:\n"+output[:3000]
        worker.freeze(self.task["base_commit"])
        patch = worker.path/"submission.patch"
        if not patch.stat().st_size:
            worker.feedback("No edit was present. Implement a change before submitting.")
            return False,None
        if op=="patch":
            require(self.probes,"No public checks")
            for name,cmd in self.probes.items():
                ok,output = worker.check(cmd,patch)
                self.event("check",target=worker.arm,probe=name,value=ok)
                if ok is None:
                    worker.feedback("Check returned an unexpected exit. Investigate.\n"+cmd+"\n"+output)
                    return None,None
                if not ok:
                    worker.feedback("A dependency check failed. Repair the patch.\n"+cmd+"\n"+output)
                    return False,None
        self.candidate=patch
        return True,submission

    def run(self, graph, scope="", depth=0):
        jobs = {job["id"]:job for wave in graph["waves"] for job in wave}
        workers, reports = {}, {}
        state = graph
        while state["status"]=="suspended":
            tickets = state["pending"]
            require(tickets,"Suspended without a request")
            for t in tickets:
                name = t["role"]
                require(name in jobs and name not in reports,"Invalid dispatch")
                if name not in workers:
                    require(t["kind"]=="delegate","Unexpected assignment")
                    workers[name]=self.dispatch(scope,jobs[name],jobs,reports,depth)
                    self.event("dispatch",target=workers[name].arm,request=t)
            replies = self.batch([workers[t["role"]] for t in tickets])
            for t,reply in zip(tickets,replies):
                name = t["role"]
                worker,op=workers[name],kind(jobs[name])
                submission = worker.step(reply,field="done" if op in ("draft","patch") else "probe",
                                         split=depth<2 and worker.arm not in self.expanded)
                if not submission:
                    continue
                if isinstance(submission,dict):
                    self.expand(worker,submission["split"],depth)
                    continue
                ok,report = self.verify(worker,op,submission)
                if ok is None:
                    continue
                state = self.receipt(scope,worker.arm,t,ok)
                if ok:
                    reports[name]=report
        require(state["status"]=="completed" and state["support"]==len(jobs)==len(reports),
                "Incomplete TTMS join")
        self.event("join",target=scope or "architect",support=state["support"])
        return reports


def solve_graph(task, root, sessions, *, capacity=None, reserve=1):
    iid = task["instance_id"]
    path = root/"runs"/(iid+"-lain")
    path.mkdir(parents=True)
    journal = Journal(path)
    stages = {"architect":"running","grade":"pending"}
    journal.progress("running",stages)
    status = "complete"
    try:
        try:
            with sessions.issue(journal) as send:
                search = Exploration(task,root,path,send,journal,stages,capacity=capacity,reserve=reserve)
                search.run()
        except pilot.Stop as stop:
            status = str(stop)
            if status!="wall_timeout":
                raise
            # Only a verified diff is eligible for submission in protocol 3.
        submission = path/"submission.patch"
        if search.candidate:
            shutil.copyfile(search.candidate,submission)
        else:
            require(status=="wall_timeout","Graph completed without a submission")
            submission.write_bytes(b"")
        elapsed=time.monotonic()-journal.start
        stages["grade"]="running"
        search.event("frozen",status=status,sha256=digest(submission))
        journal.progress("grading",stages,elapsed)
        resolved=grade(root,iid,path)
        stages["grade"]="done" if resolved is not None else "stopped"
        search.event("graded",resolved=resolved)
        journal.progress("graded" if resolved is not None else "ungraded",stages,elapsed)
        print(iid,status,"resolved",resolved,"seconds",round(elapsed,2),flush=True)
        return status
    except Exception as e:
        journal.event("owner","stopped",reason=type(e).__name__)
        journal.progress("stopped",stages)
        raise


def campaign(tasks, *, capacity=None, reserve=1):
    root=initialize()
    pilot.write(root/"protocol.json",dict(version=3,instances=[t["instance_id"] for t in tasks],
                planner=False,exploration=True,interpreter="reuse-when-idle",
                requested_agents=capacity,planner_reserve=reserve,per_agent_seconds=7200,matched_seconds=7200,
                temperature=1.0,thinking=True,effort="xhigh",completion_cap=12288))
    outcomes={}
    with BridgeSessions(root) as sessions:
        for task in tasks:
            iid=task["instance_id"]
            try:
                outcomes[iid]=solve_graph(task,root,sessions,capacity=capacity,reserve=reserve)
            except Exception as error:
                outcomes[iid]="stopped"
                with (root/(iid+".error")).open("w") as log:
                    traceback.print_exc(file=log)
                print(iid,"stopped",type(error).__name__,flush=True)
    pilot.write(root/"terminal.json",outcomes)
    require("stopped" not in outcomes.values(),"One or more issues stopped")
