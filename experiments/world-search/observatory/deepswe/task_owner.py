"""One timed, single-use task. The supervisor owns containers, costs and grading.

The solver runs in a separate process group with its own lifetime lock.
Only the control socket can deliver the collector ID. The worker has no
grader input or retirement authority for other assignments.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import asdict
from functools import partial
import json
import os
from pathlib import Path
import re
import select
import signal
import socket
import subprocess
import sys
import time

from task_adapter import DDB, Native, Delivery, Journal, run_client, scratch_for, submit
from attempt import Unverified
from check_grader import command, digest, require, write
from registered import registered, remaining
from submission import verify
from task_input import Task, materialize
from inference import encode
from supervision import ClientMeter, Supervisor, channel, receive
from supply import Supply
from workspaces import HOME, docker, retire_container, retire_owned

CLIENTS = {"ddb": DDB, "autolith": Native}
ROUTES = {"ddb":"http", "autolith":"unix"}


def read(path):
    return json.loads(path.read_bytes())


def child(path, fd, control, *, clients=CLIENTS):
    """Trusted client process. No mounts or image names come from the agent."""
    os.umask(0o077)
    os.set_inheritable(control,False)
    spec = read(path/"request.json")
    task = Task(**spec["task"])
    deadline = spec["deadline"]
    client = clients[spec["client"]](**spec["arguments"])
    with (socket.socket(fileno=control) as conn, Supply(spec["store"]).owner() as account,
          ClientMeter.connect(fd,account) as meter):
        conn.settimeout(remaining(deadline))
        conn.sendall(b"ready")
        lease = json.loads(receive(conn))
        cid = lease["cid"]
        require(re.fullmatch("[a-f0-9]{64}",cid),"Invalid collector")
        log = Journal(path/"task")
        log.start, log.last = lease["start"], lease["last"]
        def cancel(owned):
            require(owned==cid,"Foreign task container")
            retire_container(cid)
        try:
            delivery = run_client(task,log,client,meter,deadline,cid,cancel)
        except Unverified:
            write(path/"unverified.json",dict(container=cid,at=time.monotonic()))
            return
        remaining(deadline)
        write(path/"handoff.json",dict(container=cid,delivery=asdict(delivery),
                                      last=log.last.get(HOME),at=time.monotonic()))


def spawn(path, remote, control, stderr, *, program=__file__):
    return subprocess.Popen([sys.executable,"-B",program,str(path),str(remote),str(control)],
                            pass_fds=(remote,control),start_new_session=True,
                            stdin=subprocess.DEVNULL,stdout=stderr,stderr=stderr,
                            env=dict(os.environ,TMPDIR=str(path/"tmp")))


def reap(process):
    # The uncollected process leader pins this private group ID. Never signal
    # a cached PID after wait() or a group inherited from the launcher.
    if process.returncode is None:
        with suppress(ProcessLookupError):
            os.killpg(process.pid,signal.SIGKILL)
        process.wait(timeout=10)
    return process.returncode


def wait_exit(process, deadline):
    fd = os.pidfd_open(process.pid)
    try:
        if not select.select([fd],[],[],remaining(deadline))[0]:
            raise TimeoutError("Solver deadline reached")
        require(reap(process)==0,"Solver exited abnormally")
    finally:
        os.close(fd)


def reconcile(balance, charges, path):
    # Rejected requests consume a turn but never reach the provider.
    with path.open() as stream:
        rows = [json.loads(row) for row in stream]
    reserved = [(r["id"],r["prompt"]) for r in rows if r["event"]=="reserve"]
    settled = [(r["id"],r["prompt"]) for r in rows if r["event"]=="settle"]
    require(balance["closed"] and not any(balance[k] for k in ("active","held","unresolved","preparing"))
            and not charges["busy"] and not charges["held"] and charges["used"]==balance["used"]
            and charges["calls"]==len(settled)==len(set(reserved))<=balance["calls"]
            and sorted(reserved)==sorted(settled),"Unsettled inference account")


def follow_child(log, start, role):
    """Reconnect trace links after process loss. Never infer a submission from a log."""
    cursor = log.last.get(role)
    with (log.path/"events.jsonl").open("rb") as stream:
        stream.seek(start)
        seen = {cursor}
        while raw := stream.readline(8*1024*1024+1):
            require(len(raw)<=8*1024*1024 and stream.tell()-start<=64*1024*1024,
                    "Interrupted journal too large")
            require(raw.endswith(b"\n"),"Incomplete event")
            event = json.loads(raw)
            require(isinstance(event,dict) and isinstance(event.get("role"),str),"Invalid event")
            if event["role"]!=role:
                continue
            uid = event.get("id")
            require(isinstance(uid,str) and re.fullmatch("[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}",uid)
                    and uid not in seen and event.get("after")==cursor,"Broken child trace")
            seen.add(uid)
            cursor = uid
            log.last[role] = cursor


@contextmanager
def solver(path, service, emit, launch, *, volumes=()):
    """Fence the solver and all of its branches before permitting collection."""
    store, deadline = service.store, service.deadline
    listener, remote = channel()
    parent, control = channel()
    with (listener, remote, parent, control, (path/"worker.log").open("xb") as err,
          ThreadPoolExecutor(max_workers=1) as pool):
        process = launch(path,remote.fileno(),control.fileno(),err)
        remote.close()
        control.close()
        job = pool.submit(service.serve,listener)
        recovered = False

        def retire():
            nonlocal recovered
            if recovered:
                return
            recovered = True
            code = reap(process)
            emit("exit",code=code)
            require(service.stopped.wait(10),"Supervisor missed solver exit")
            if service.token:
                count = store.recover(service.token,partial(retire_owned,volumes=volumes))
                emit("branches-retired",count=count,charges=store.charges(service.token))

        def deliver(log,deadline,cid):
            try:
                parent.settimeout(remaining(deadline))
                parent.sendall(encode(dict(cid=cid,start=log.start,last=log.last)))
                emit("admitted",container=cid)
                wait_exit(process,deadline)
            finally:
                retire()
            balance = job.result(timeout=remaining(deadline))
            reconcile(balance,store.charges(service.token),path/"meter.jsonl")
            if (path/"unverified.json").exists():
                outcome = read(path/"unverified.json")
                require(outcome["container"]==cid and log.start<=outcome["at"]<deadline
                        and not (path/"handoff.json").exists(),"Contradictory solve outcome")
                raise Unverified("Client ended without a submission")
            record = read(path/"handoff.json")
            require(record["container"]==cid and log.start<=record["at"]<=time.monotonic()
                    and record["at"]<deadline,"Wrong or late handoff")
            log.last[HOME] = record["last"]
            emit("handoff",submitted=record["at"])
            return Delivery(**record["delivery"])

        def execute(task, log, client, meter, deadline, cid, _retire):
            journal = log.path/"events.jsonl"
            offset = journal.stat().st_size
            try:
                return deliver(log,deadline,cid)
            except BaseException:
                # Only the parent writes after the process group is reaped.
                # The normal handoff already carries the latest collector id.
                if process.returncode is not None:
                    try:
                        follow_child(log,offset,HOME)
                    except (OSError,ValueError,RecursionError) as error:
                        # Preserve the damaged bytes and separate subsequent events.
                        with suppress(OSError):
                            with journal.open("a+b") as out:
                                if out.tell():
                                    out.seek(-1,os.SEEK_END)
                                    if out.read(1)!=b"\n":
                                        out.write(b"\n")
                            emit("journal-gap",reason=type(error).__name__)
                raise

        try:
            parent.settimeout(remaining(deadline))
            require(receive(parent)==b"ready" and service.meter is not None,"Solver did not connect")
            emit("connected",owner=service.token)
            yield service.meter, execute
        finally:
            try:
                retire()
            finally:
                # A detached request may still be draining in the gateway.
                # Preserve the final balance even for a rejected handoff.
                if service.token:
                    balance = job.result()
                    write(path/"balance.json",balance)
                    emit("settled" if not balance["held"] else "outstanding",
                         balance=balance,charges=store.charges(service.token))


# SCC emits over 13 MiB of reports even on a clean checkout. Only this
# pinned verifier stream needs a larger exact-output budget.
VERIFIER_BYTES = 32 * 1024 * 1024


def verifier(store, dest, stage, iid, base, mode, hook, data, *, build=command):
    """Run the pinned command with a host deadline and a tracked verifier ID."""
    require(stage=="verify" and hook is None and mode=="submission","Invalid grading request")
    start = time.monotonic()
    cmd = build(stage,iid,base,mode,hook)
    deadline = start+1800
    with registered(store,dest,"verifier",iid,cmd,deadline) as cid:
        raw = docker("start","-ai",cid,data=data,timeout=remaining(deadline),limit=VERIFIER_BYTES)
        status = json.loads(docker("inspect","--type=container",cid,timeout=min(30,remaining(deadline))))[0]
        require(status["Id"]==cid and status["State"]["Status"]=="exited"
                and status["State"]["ExitCode"]==0 and not status["State"]["OOMKilled"]
                and raw.split(b"\n",1)[0]==cid[:12].encode(),"Invalid verifier exit")
        remaining(deadline)
        write(dest/"verify.json",dict(seconds=time.monotonic()-start,image=iid,base=base,mode=mode,
                                      argv_sha256=digest(json.dumps(cmd).encode()),
                                      input_sha256=digest(data),output_sha256=digest(raw),exit=0))
    return raw


def once(path, task, client, store, limits, upstream, grade, *, launch=spawn, layer=None, started=None,
         abortable=False):
    """Own exactly one attempt. A failed stage never triggers another solve."""
    path = Path(path).resolve()
    path.mkdir(mode=0o700)
    (path/"tmp").mkdir(mode=0o700)
    now = time.monotonic()
    start = now if started is None else started
    require(0 <= start <= now, "Invalid assignment start")
    deadline = start+task.seconds

    def emit(kind,**fields):
        nonlocal phase
        with (path/"lifecycle.jsonl").open("ab") as out:
            out.write(encode(dict(kind=kind,seconds=time.monotonic()-start,**fields))+b"\n")
        if kind=="handoff":
            terminal["submitted"] = fields["submitted"]-start
            phase = "collection"

    phase = "opening"
    terminal = dict(task=task.identity(),client=client.name,start=start,limits=asdict(limits))
    if abortable:
        terminal["abortable"]=True
    try:
        remaining(deadline)
        require(limits.slots==store.slots and 0<limits.output<limits.context,"Wrong inference budget")
        write(path/"request.json",dict(store=str(store.root),deadline=deadline,task=asdict(task),
                                       client=client.name,arguments=vars(client)))
        emit(phase)
        service = Supervisor(store,path/"meter.jsonl",limits,ROUTES[client.name],upstream,deadline,
                             abortable=abortable)
        phase = "solve"
        layout = scratch_for(client)
        sources = tuple(v.source for r,v in layout.volumes.items() if r!=HOME) if layout and layout.volumes else ()
        with solver(path,service,emit,launch,volumes=sources) as (meter,execute):
            receipt = submit(task,path/"task",client,meter,deadline,execute=execute,store=store,layer=layer)
        delivery = read(path/"task/delivery.json")
        terminal.update(patch=receipt.patch,
                        collection=read(path/"task/collection.json")["seconds"],
                        through_removal=time.monotonic()-start,
                        local_wall=delivery["wall"])
        phase = "grading"
        emit(phase,patch=receipt.patch)
        result = grade(path/"task",run=partial(verifier,store))
        require(result["patch"]==receipt.patch and result["task"]==task.name
                and result["producer"]==receipt.producer[:12]
                and result["verifier"]!=result["producer"]
                and type(result["score"]["reward"]) is int and result["score"]["reward"] in (0,1),
                "Unbound grade")
        terminal.update(status="graded",reward=result["score"]["reward"],verifier=result["verifier"])
    except BaseException as exc:
        status = ("unverified" if isinstance(exc,Unverified) else
                  "timeout" if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired)) else "interrupted")
        terminal.update(status=status,phase=phase,reason=type(exc).__name__)
        raise
    finally:
        terminal["wall"] = time.monotonic()-start
        write(path/"terminal.json",terminal)
    return terminal


def assignment(path, root, prompts, number, client, store, limits, upstream, *,
               layer=None, tools=None, started=None, abortable=False):
    """Bind the same frozen inputs on either side of the process boundary."""
    require(type(client) is CLIENTS.get(client.name),"Unknown client")
    task = materialize(root,prompts,number,tools=tools,layer=layer)
    return once(path,task,client,store,limits,upstream,
                partial(verify,root,prompts,number,tools=tools,layer=layer),layer=layer,started=started,
                abortable=abortable)


if __name__=="__main__":
    child(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]))
