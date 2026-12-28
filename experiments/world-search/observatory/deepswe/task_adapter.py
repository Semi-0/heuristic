"""One timed submission endpoint for OpenSession or native ACP.

The caller supplies a connected, supervised meter and an absolute monotonic
deadline. No campaign, retry loop, solution, or grading input lives here.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
import math
from pathlib import Path
import subprocess
import time

from submission import collect, write
from registered import registered, remaining
from task_input import Task
from attempt import Attempt, Unverified
from dialogue import Dialogue, worker_turn
from effect_port import Effects
from metered_bridge import session
from solve_session import SolveSession, measurement_columns
from journal_tree import Memory
import portfolio_source
import scratch as storage
from swe.bridge_session import BridgeSessions, Journal
from workspaces import (HOME, TOTAL, Workspaces, args, docker, inspect, limits,
                        require, retire_container)

HERE = Path(__file__).resolve().parent
OBS = HERE.parent
DEFAULT_ASSEMBLY = "open"
# Explicit selection for reproducing the original unnamed dialogue contract.
# A missing or null option always selects the installed default for a new solve.
LEGACY_DIALOGUE = object()
SETUP = r'''
set -euo pipefail
test "$(ls /sys/class/net)" = lo
test ! -e /tests
test ! -e /solution
cd /app
git config user.name Worker
git config user.email worker@example.invalid
git config core.hooksPath /dev/null
test -z "$(git remote)"
'''


def lifetime(deadline):
    remaining = deadline-time.monotonic()
    if remaining<=0:
        raise TimeoutError("Task deadline reached")
    return math.ceil(remaining)


@contextmanager
def collector(store, log, task, mounts, deadline, options):
    if store is None:
        cid = docker("run","--rm","--detach","--label=lain.workspace=collector",
                     *options).decode().strip()
        try:
            yield cid
        finally:
            retire_container(cid)
    else:
        with registered(store,log.path,"collector",task.image,["docker","run","--rm",*options],
                        deadline,mounts=mounts) as cid:
            docker("start",cid,timeout=min(30,remaining(deadline)))
            yield cid


@contextmanager
def sandbox(task, mounts, deadline, log, *, initialize=SETUP, store=None, scratch=None):
    # Native ACP runs as the image user. Its immutable 0700 seed and
    # Unix socket directory belong to the host operator. Keep only the
    # file access capability from Docker's defaults for this client.
    disk = scratch.volume(HOME) if scratch is not None else None
    opts = ["--cap-add=DAC_OVERRIDE"] if mounts and disk is None else []
    if scratch is not None:
        opts.extend(storage.options(scratch.collector,disk))
    for m in mounts:
        require(m["read_only"] and m["type"]=="bind","Expected read-only ACP resources")
        opts.extend(["--mount",f"type=bind,src={m['source']},dst={m['target']},readonly"])
    if disk is not None:
        mounts = [*mounts,disk.mount()]
    ttl = lifetime(deadline)+task.collect_seconds+15
    options = ["--network=none","--pull=never","--cap-drop=ALL","--security-opt=no-new-privileges",
               "--ulimit=core=0",*args(TOTAL),*opts,"--entrypoint=/usr/bin/sleep",task.image,str(ttl)]
    with collector(store,log,task,mounts,deadline,options) as cid:
        def retire(owned):
            require(owned==cid,"Foreign task container")
            retire_container(cid)
        info = inspect(cid,timeout=min(30,remaining(deadline)))
        require(info["Image"]==task.image and
                sorted((r["Source"],r["Destination"],r["RW"]) for r in info["Mounts"])==
                sorted((m["source"],m["target"],False) for m in mounts), "Task image or mount changed")
        if scratch is not None:
            log.event(HOME,"mounts",limit=scratch.limit,**storage.check(docker,cid,info,scratch.collector,disk))
        log.event(HOME,"created",container=cid,limits=limits(cid,TOTAL),lifetime=ttl)
        docker("exec",cid,"/bin/bash","-c",initialize+
               '\ntest "$(git rev-parse HEAD)" = '+task.base+'\ntest -z "$(git status --porcelain)"',
               timeout=min(30,remaining(deadline)))
        log.event(HOME,"clean",base=task.base)
        try:
            yield cid, retire
        except BaseException:
            log.event(HOME,"aborted",container=cid)
            raise
    log.event(HOME,"removed",container=cid)


@dataclass(frozen=True)
class Delivery:
    expected: str | None
    details: dict


def run_client(task, log, client, meter, deadline, cid, retire):
    with Attempt(log.path/"attempt.jsonl",meter,deadline) as owner:
        owner.check()
        delivery = client.run(task,log,owner,cid,retire)
        owner.check()
    return delivery


def submit(task: Task, path, client, meter, deadline, *, execute=run_client, store=None, layer=None):
    """Time one attempt through physical retirement. The caller owns provider settlement."""
    path = Path(path)
    path.mkdir(mode=0o700)
    log = Journal(path)
    require(0<deadline-log.start<=task.seconds and 0<meter.limits.output<meter.limits.context,
            "Incompatible task budget")
    write(path/"opened.json",dict(task=task.identity(),client=client.name,
                                 limits=asdict(meter.limits),seconds=deadline-log.start))
    try:
        layout = scratch_for(client)
        tool = task
        if layer is not None:
            from volume_image import solver_image
            require(layout and layout.volumes,"Solver layer needs bounded volumes")
            tool = replace(task,image=solver_image(task,layer))
            write(path/"solver-image.json",layer)
        with sandbox(tool,client.mounts(meter.address),deadline,log,
                     initialize=client.initialize,store=store,scratch=layout) as (cid,retire):
            delivery = execute(task,log,client,meter,deadline,cid,retire)
            remaining(deadline)
            log.event(HOME,"submitted",**delivery.details)
            submitted = time.monotonic()-log.start
            receipt = collect(task,cid,path,expected=delivery.expected,layer=layer)
        write(path/"retired.json",dict(producer=cid,patch=receipt.patch))
        write(path/"delivery.json",dict(submit_seconds=submitted,wall=time.monotonic()-log.start,
                                       **delivery.details))
        return receipt
    except BaseException as exc:
        meter.stop()
        log.event(HOME,"interrupted",reason=type(exc).__name__)
        raise


def scratch_for(client):
    return storage.Scratch(**client.scratch) if hasattr(client,"scratch") else None


class Native:
    name = "autolith"
    initialize = SETUP

    def __init__(self, *, scratch=None):
        if scratch is not None:
            self.scratch = scratch

    def mounts(self,address):
        from acp_control import relay_mounts
        return relay_mounts(address)

    def run(self,task,log,owner,cid,retire):
        from acp_control import Autolith
        docker("exec",cid,"/bin/bash","-ec",
               "test -S /bridge/model && test -r /home/agent/.local/share/autolith/release-images || exit 1\n"
               +Autolith.setup_script())
        def observe(kind,fields):
            log.event("autolith",kind,fields=fields)
        until = time.time()+(owner.deadline-time.monotonic())
        with Autolith.session(cid,log.path/"acp.log",observe=observe,retire=retire,
                              output=owner.meter.limits.output,deadline=until) as (client,key,events):
            result,text = client.rpc("session/prompt",sessionId=key,
                                     prompt=[dict(type="text",text=task.goal)])
            if result.get("stopReason")!="end_turn":
                raise Unverified("Incomplete native handoff")
        write(log.path/"answer.json",dict(text=text,stop=result["stopReason"]))
        return Delivery(None,dict(stop=result["stopReason"],events=len(events)))


class Branches(Workspaces):
    def __init__(self, *args, deadline, **kwargs):
        self.deadline = deadline
        super().__init__(*args,**kwargs)

    def split(self,plan,initialize):
        super().split(plan,initialize,lifetime=lifetime(self.deadline)+15)


def exportable(work, role, candidate):
    """Check only whether this exact committed patch applies to the clean collector."""
    try:
        work.run(HOME,"git apply --check --cached --binary --whitespace=nowarn -",candidate.patch)
        return True
    except subprocess.CalledProcessError as error:
        if error.returncode!=1:
            raise
        return False


def rejected(solve, role, candidate, readers):
    solve.refute(candidate.digest,"candidate",role,
                 "Committed diff does not apply to the clean base.",readers)


class DDB:
    name = "ddb"
    initialize = SETUP

    def __init__(self, *, initial, author, library, log_bytes, scratch=None, assembly=None, measurements=None):
        self.measurements = measurement_columns(measurements)
        if assembly is not None:
            require(portfolio_source.installed(assembly["name"]) ==
                    dict(assembly=assembly, initial=initial, author=author, library=library),
                    "Portfolio differs from installed resources")
            self.assembly = assembly
        if scratch is not None:
            self.scratch = scratch
        self.initial, self.author, self.library = initial, author, library
        self.log_bytes = log_bytes

    @staticmethod
    def mounts(address):
        require(isinstance(address,(list,tuple)) and address[0]=="127.0.0.1","Missing solve meter")
        return []

    def run(self,task,log,owner,cid,retire):
        meter, emit = owner.meter, log.event
        def traced(root, *, environment):
            env = portfolio_source.bind(environment,getattr(self,"assembly",None))
            return BridgeSessions(root,environment=dict(env,OBS_VIEW_TRACE=str(log.path/"replay"),
                                                        OBS_INFERENCE_OUTPUT=str(meter.limits.output)))
        with (session(traced,log,meter.address,meter.limits.slots) as channel,
              Branches(cid,task.base,[],emit,deadline=owner.deadline,check=owner.check,
                       account=meter.supply,log_bytes=self.log_bytes,scratch=scratch_for(self)) as work):
            send = owner.channel(channel)
            adapter = None
            def start(solve,role,uid,purpose,board):
                ms = int(1000*(time.time()+owner.deadline-time.monotonic()))
                if purpose=="author":
                    return solve.start_author(role,uid,ms,board=board,goal=task.goal,contract=self.author,
                                              subject="candidate",limit=meter.limits.context)
                board = adapter.context_board(role,board)
                return worker_turn(solve,role,uid,ms,goal=task.goal,board=board,purpose=purpose,
                                   pins=adapter.take_diagnostics(role),
                                   limit=meter.limits.context,logs=work.logs,feedback="observed",
                                   contract=self.author if purpose=="consult" else None)

            def base(role,request):
                snapshot = work.snapshot(HOME)
                return snapshot.head==task.base and not snapshot.patch

            def split(role,request):
                nonlocal adapter
                require(adapter is None and role==HOME,"Unexpected workspace request")
                roles = request["plan"]["roles"]
                require(set(roles).isdisjoint({"architect","inference","order","withdrawn","reviewed",HOME}),
                        "Reserved role")
                work.roles = set(roles)
                peers = request["plan"].get("reviewers")
                solve = SolveSession(send,log.path,emit,["architect",*roles],meter.limits.calls,
                                     self.initial,self.library,counted=True,memory=Memory(log.path),
                                     measurements=self.measurements,
                                     withdraw=meter.withdraw if getattr(meter,"abortable",False) else None,
                                     reviewers=dict(zip(roles,peers,strict=True)) if peers is not None else None)
                adapter = Dialogue(solve,work,meter,emit,base=lambda:base(HOME,None),
                                   clock=lambda roles:log.clock(roles,owner.deadline),
                                   initialize=self.initialize,start=start,check=exportable,
                                   feedback=rejected,authorize=lambda r,c:r in work.roles)
                adapter.full_solve = (getattr(self,"assembly",None) or {}).get("name")=="full_solve"
                operations.update({op:fn for op,fn in adapter.operations.items() if op not in operations})
                return adapter.split(request["plan"],self.initialize)

            operations = dict(base=base,split=split)
            try:
                state = send("seek",runner="portfolio",capacity=meter.limits.slots,reserve=0)
                emit("goal","opening",pending=[(p["role"],p["ticket"]) for p in state["pending"]],
                     timing=state["opening"])
                effects = Effects(send,emit,operations,lambda *a:adapter.receive(*a),owner.deadline,
                                  check=owner.check)
                result = effects.run(state)
                if result["status"]=="failed":
                    raise Unverified("No exportable submission")
                adapter.solve.verify(result)
                require(work.published is not None,"No committed export")
                adapter.drain(owner.deadline)
                return Delivery(work.published.digest,
                    dict(revisions=adapter.solve.revisions,remaining=adapter.solve.remaining,
                         support=result["support"],public_check="patch applies"))
            finally:
                channel("cancel")
                owner.record("session-closed")


def portfolio(*, log_bytes, initial=None, scratch=None, assembly=None, measurements=None):
    """Load the selected Lain package. A raw initial rule uses the old dialogue interface."""
    if assembly is not LEGACY_DIALOGUE and initial is None:
        name = DEFAULT_ASSEMBLY if assembly is None else assembly
        return DDB(log_bytes=log_bytes,scratch=scratch,measurements=measurements,
                   **portfolio_source.installed(name))
    require(assembly is None or assembly is LEGACY_DIALOGUE,
            "A named portfolio supplies its own initial policy")
    contracts = [OBS/"flash/portfolio.lain",OBS/"allowance.lain",OBS/"front.lain"]
    library = "\n".join(path.read_text() for path in contracts)
    if initial is None:
        initial = (HERE/"dialogue_initial.lain").read_text()
    return DDB(initial=initial,library=library,log_bytes=log_bytes,scratch=scratch,measurements=measurements,
               author=(HERE/"allocation_prompt.txt").read_text())
