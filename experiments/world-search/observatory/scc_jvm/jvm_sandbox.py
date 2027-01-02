"""One disposable, offline, memory-limited workspace per session or grading case."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import tempfile
from fixtures import KIT, SOLVER, TASK, container, docker

def ro(path, target):
    return ['--mount', f'type=bind,src={path.resolve(strict=True)},dst={target},readonly']

def invoke(cid, args, *, timeout=40, env=None, data=None, cap=2**20):
    options = ['docker','exec','-i','-w','/app']
    for k,v in (env or {}).items():
        options += ['-e',k+'='+v]
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen([*options,cid,*args], stdin=subprocess.PIPE, stdout=out, stderr=err)
        try:
            proc.communicate(input=data,timeout=timeout)
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        def read(f):
            f.seek(0)
            b=f.read(cap+1)
            if len(b)>cap:
                raise ValueError('Output budget exceeded')
            return b
        return proc.returncode,read(out),read(err)

def checked(cid, command, **opts):
    code,stdout,stderr=invoke(cid,['/bin/bash','-euo','pipefail','-c',command],**opts)
    if code:
        raise RuntimeError(f'Sandbox setup failed {code}: {stderr[:400]!r}')
    return stdout

@contextmanager
def sandbox(target, *, ttl=300, mounts=(), files=None, record=None):
    if target not in ('clj','lain'):
        raise ValueError('Invalid entry point')
    opts = ['--read-only','--cap-add=DAC_OVERRIDE','--env','HOME=/home/agent',
            '--env','SCC_TARGET='+target,'--env','LANG=C.UTF-8',
            *ro(KIT,'/opt/lain'),*ro(TASK,'/opt/task')]
    for tmp,mb in [('/tmp',256),('/workspace',192),('/home/agent',256),('/root',32),('/opt/lain-source',1)]:
        opts += ['--tmpfs',f'{tmp}:rw,exec,nosuid,nodev,size={mb}m']
    for m in mounts:
        if not (m['read_only'] and m['type']=='bind'):
            raise ValueError('Unexpected write access')
        opts += ro(Path(m['source']),m['target'])
    if files:
        opts += ro(files,'/submitted')
    cid=None
    try:
        with container(SOLVER,opts,ttl) as cid:
            if record:record('container',cid)
            docker('exec',cid,'/bin/bash','-ec',
                   'mkdir -p /workspace/space/project/solution /home/agent/.config; '
                   'test -d /app && test "$(ls /sys/class/net)" = lo && test ! -e /tests')
            if files:
                checked(cid,'cp -r /submitted/. solution/')
            else:
                checked(cid,'''git init -q
git config user.name Worker
git config user.email worker@example.invalid
git config core.hooksPath /dev/null
cp /opt/task/CONTRACT.md .
git add CONTRACT.md
git commit -qm "Frozen reporting contract"
test -z "$(git remote)"''')
            yield cid
    finally:
        if cid and record:
            remaining=docker('ps','-aq','--no-trunc','--filter','id='+cid).strip()
            if remaining:raise RuntimeError('Sandbox still running')
            record('removed',cid)
