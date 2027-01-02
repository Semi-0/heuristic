"""One-way E -> F controller using the January Autolith admission and metering code."""
from dataclasses import asdict
from datetime import datetime
import fcntl
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tarfile
import time

import pilot
from invoke import watchdog_unit
from meter import require
from provider_control import health, PORT
from supply import Supply
from supervision import Supervisor
from task_adapter import Journal, Native
from task_input import Task
from task_owner import solver, spawn
from fixtures import ROOT, TASK, SOLVER, digest
from jvm_sandbox import sandbox, checked, invoke
from grade import grade

TARGET = {'E':'clj','F':'lain'}
SECONDS = 7200
LIMITS = pilot.allowance(32768,'objects')

def now():
    return datetime.now().astimezone().isoformat()

def write(path, data):
    tmp=path.with_suffix('.partial')
    with tmp.open('x') as out:
        json.dump(data,out,indent=2)
    os.link(tmp,path)
    tmp.unlink()

def read(path):
    return json.loads(path.read_bytes())

def verify_inputs():
    release=read(ROOT.parent/'D-released.json')
    require(release['D']=='graded' and release['settled'] and
            release['states']==['inactive']*3,'D cleanup unavailable')
    require(not any((ROOT/f).exists() for f in ('CANCELLED','stop-gpu','done.json')), 'Study closed')
    require(shutil.disk_usage(ROOT).free>26*2**30, 'Disk pressure')
    free=int(next(l.split()[1] for l in open('/proc/meminfo') if l.startswith('MemAvailable:')))
    require(free>12*2**20,'RAM pressure')
    frozen=ROOT/'frozen.json'
    require(digest(frozen)==os.environ['JVM_MANIFEST'],'Manifest changed')
    for path,sha in read(frozen)['files'].items():
        require(digest(Path(path))==sha,'Inputs changed')

def settled(store):
    with store.transaction() as db:
        for table, cond in (('calls','completion IS NULL'),('owners','detached=0'),('tools','removed=0')):
            require(db.execute(f'SELECT count(*) FROM {table} WHERE {cond}').fetchone()[0]==0,
                    'Outstanding assignment')

def export(cid, folder):
    head=checked(cid,'git rev-parse --verify HEAD').decode().strip()
    require(re.fullmatch('[a-f0-9]{40}',head),'Invalid commit')
    tree=checked(cid,'git archive --format=tar HEAD:solution',cap=3*1024**2)
    files={}
    folder.mkdir()
    with tarfile.open(fileobj=io.BytesIO(tree),mode='r:') as archive:
        for entry in archive:
            if entry.isdir():
                continue
            path=Path(entry.name)
            require(entry.isfile() and entry.name==str(path) and not path.is_absolute()
                    and '..' not in path.parts and '.git' not in path.parts and
                    len(files)<100 and entry.name not in files and entry.size<=2*1024**2,
                    'Unsupported submission entry')
            output=folder/path
            output.parent.mkdir(exist_ok=True,parents=True)
            data=archive.extractfile(entry).read()
            output.write_bytes(data)
            files[entry.name]=dict(bytes=len(data),lines=len(data.splitlines()),sha256=digest(output))
    require(files and sum(v['bytes'] for v in files.values())<=2*1024**2,'Invalid export size')
    return dict(commit=head,files=files)

def run_solver(arm,folder,store,start,*,upstream=PORT,measure=None):
    attempt=folder/'attempt'
    logdir=attempt/'task'
    logdir.mkdir(parents=True)
    (attempt/'tmp').mkdir()
    deadline=start+SECONDS
    task=Task(1,'scc-report-'+arm,SOLVER,'empty-project',
              (TASK/'CONTRACT.md').read_text()+
              '\nWork in the supplied environment. The full contract remains at /opt/task/CONTRACT.md. '
              'Use absolute paths with the shell if needed. No subagents. '
              'End your final message with TASK_FINISHED after committing solution/.',
              'git archive HEAD:solution',SECONDS,30)
    native=Native()
    write(attempt/'request.json',dict(store=str(store.root),deadline=deadline,
          task=asdict(task),client=native.name,arguments=vars(native)))
    def event(kind,**fields):
        with (attempt/'lifecycle.jsonl').open('a') as out:
            print(json.dumps(dict(kind=kind,seconds=time.monotonic()-start,**fields)),file=out)
    def receipt(kind,cid):
        write(logdir/(kind+'.json'),dict(container=cid,at=now()))
    options={} if measure is None else dict(measure=measure)
    service=Supervisor(store,attempt/'meter.jsonl',LIMITS,'unix',upstream,deadline,
                       drain_seconds=120,**options)
    log=Journal(logdir)
    log.start=start
    with solver(attempt,service,event,spawn) as (meter,execute):
        with sandbox(TARGET[arm],ttl=SECONDS+60,mounts=native.mounts(meter.address),
                     record=receipt) as cid:
            log.event('collector','ready')
            execute(task,log,native,meter,deadline,cid,None)
            event('export')
            submission=export(cid,folder/'candidate')
            write(logdir/'submission.json',submission)
    return submission

def run_arm(arm,store):
    verify_inputs()
    settled(store)
    provider=health()
    os.environ['SCC_ARM']=arm
    folder=ROOT/arm
    folder.mkdir(mode=0o700)
    start=time.monotonic()
    info=dict(arm=arm,at=now(),started=start,unit=watchdog_unit(),provider=provider,
              seconds=SECONDS,limits=asdict(LIMITS),manifest=os.environ['JVM_MANIFEST'])
    write(ROOT/(arm+'-start.json'),info)
    print(arm,'started',now(),flush=True)
    terminal=dict(arm=arm,status='interrupted',phase='solve')
    try:
        try:
            submission=run_solver(arm,folder,store,start)
        except Exception as exc:
            terminal['reason']=type(exc).__name__
            # A timed interruption is preserved. Continue only after a real
            # admitted session with a cleanly closed meter and removed sandbox.
            import traceback
            (folder/'exception.txt').write_text(traceback.format_exc())
            path=folder/'attempt'
            balance=read(path/'balance.json')
            require(balance['calls']>0 and balance['closed'] and
                    not any(balance[k] for k in ('held','preparing','active','unresolved'))
                    and (path/'task/removed.json').exists(),'Unsafe handoff')
            settled(store)
            return
        terminal.update(phase='grading',submitted=time.monotonic()-start,commit=submission['commit'])
        write(folder/'grading-start.json',dict(at=now()))
        settled(store)
        scores=grade(folder/'candidate',TARGET[arm],folder/'grade')
        terminal.update(status='graded',scores=scores)
        if 'model.lain' in submission['files']:
            try:
                with sandbox('lain',files=folder/'candidate',ttl=65) as cid:
                    rc,out,err=invoke(cid,['/opt/task/report'],timeout=35,env={'SCC_TARGET':'model'})
                    (folder/'grade/model.out').write_bytes(out)
                    (folder/'grade/model.err').write_bytes(err)
                    terminal['model']=dict(exit=rc,stdout=len(out),stderr=len(err))
            except Exception as exc:
                terminal['model']=dict(issue=type(exc).__name__)
    finally:
        terminal.update(at=now(),wall=time.monotonic()-start)
        write(folder/'terminal.json',terminal)
        write(ROOT/(arm+'-end.json'),terminal)
        print(arm,terminal['status'],now(),flush=True)

def main():
    os.umask(0o077)
    watchdog_unit()
    with (ROOT/'active.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        for arm in TARGET:
            require(not (ROOT/arm).exists() and not (ROOT/(arm+'-start.json')).exists(),
                    'Timed session already started')
        verify_inputs()
        store=Supply.create(ROOT/'supply', LIMITS.slots)
        for arm in TARGET:
            run_arm(arm,store)
        settled(store)
        write(ROOT/'done.json',dict(at=now(),results={a:read(ROOT/(a+'-end.json')) for a in TARGET}))

if __name__=='__main__':
    main()
