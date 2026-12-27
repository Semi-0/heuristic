"""The solver exports one committed diff. Only a separate owner can grade it."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys
import time

from audit_grader import grade
from check_grader import (INPUTS, TEST_FILES, container, digest, payload, pinned,
                          reports, require, write)
from handoff import reconcile
from task_input import Task, materialize

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from workspaces import docker, inspect, limits
from registered import remaining


@dataclass(frozen=True)
class Submission:
    task: dict
    producer: str
    head: str
    patch: str
    dirty: bool

    def check(self, task):
        require(task.identity()==self.task and re.fullmatch("[0-9a-f]{64}",self.producer)
                and re.fullmatch("[0-9a-f]{40}",self.head)
                and re.fullmatch("[0-9a-f]{64}",self.patch) and type(self.dirty) is bool,
                "Invalid submission or task mismatch")


def collect(task: Task, cid, path, *, expected=None, layer=None):
    """Call the pinned hook once. Detect a changing HEAD or a stale promotion."""
    start = time.monotonic()
    cutoff = start+task.collect_seconds
    image = task.image
    if layer is not None:
        from volume_image import solver_image
        image = solver_image(task,layer)
    require(inspect(cid,timeout=min(30,remaining(cutoff)))["Image"]==image,"Wrong collector image")
    limits(cid,8)
    command = f'''set -euo pipefail
cd /app
git merge-base --is-ancestor {task.base} HEAD
head=$(git rev-parse HEAD)
printf '%s\\n' "$head"
git status --porcelain -z | wc -c
git diff --binary {task.base} HEAD | sha256sum | cut -d' ' -f1
{task.collect}
test -f /logs/artifacts/model.patch
test ! -L /logs/artifacts/model.patch
test "$(git rev-parse HEAD)" = "$head"
cat /logs/artifacts/model.patch
'''
    raw = docker("exec","-w","/app",cid,"/usr/bin/timeout","-k","5s",str(task.collect_seconds),
                 "/bin/bash","-c",command,timeout=remaining(cutoff))
    remaining(cutoff)
    head, dirty, fingerprint, patch = raw.split(b"\n",3)
    require(dirty.isdigit() and digest(patch)==fingerprint.decode() and
            (expected is None or expected==fingerprint.decode()),"Unstable committed diff")
    receipt = Submission(task.identity(),cid,head.decode(),fingerprint.decode(),bool(int(dirty)))
    receipt.check(task)
    with (path/"model.patch").open("xb") as out:
        out.write(patch)
    remaining(cutoff)
    write(path/"submission.json",asdict(receipt))
    write(path/"collection.json",dict(seconds=time.monotonic()-start,bytes=len(patch)))
    return receipt


def verifier_inputs(cache, task):
    """Read only the pinned checks for this task. There is no solution input."""
    hashes = json.loads(pinned(cache/"inputs.json",INPUTS))
    def read(name):
        key = f"tasks/{task.name}/tests/{name}"
        return pinned(cache/key,hashes[key])
    tests = {name:read(name) for name in TEST_FILES}
    require(json.loads(tests["config.json"])["base_commit"]==task.base, "Wrong verifier base")
    return tests


def receive(task, producer, patch_digest, path, dest, tests, raw):
    """Reconcile delivered bytes and derive the grade from the native test reports."""
    verifier, received, archive = raw.split(b"\n",2)
    require(re.fullmatch(rb"[0-9a-f]{12}",verifier) and re.fullmatch("[0-9a-f]{12}",producer)
            and verifier.decode()!=producer,"Verifier not separate")
    reconcile(dict(patch=patch_digest),path/"model.patch",received.decode())
    folder = dest/"verifier"
    folder.mkdir(mode=0o700)
    reports(folder,archive)
    score = grade(json.loads(tests["config.json"]),folder)
    return dict(task=task.name,producer=producer,verifier=verifier.decode(),
                patch=patch_digest,score=score)


def verify(root, prompts, number, path, *, run=None, tools=None, layer=None):
    """Rebind trusted inputs after retirement. No callback to a solver or model."""
    task = materialize(root,prompts,number,tools=tools,layer=layer)
    return verify_committed(task,path,lambda:verifier_inputs(root/"grading",task),run=run)


def verify_committed(task, path, inputs, *, run=None):
    receipt = Submission(**json.loads((path/"submission.json").read_bytes()))
    receipt.check(task)
    closed = json.loads((path/"retired.json").read_bytes())
    require(closed==dict(producer=receipt.producer,patch=receipt.patch), "Missing retirement")
    reconcile(asdict(receipt),path/"model.patch",receipt.patch)
    patch = pinned(path/"model.patch",receipt.patch)
    tests = inputs()
    dest = path/"grading"
    dest.mkdir(mode=0o700)
    start = time.monotonic()
    raw = (run or container)(dest,"verify",task.image,task.base,"submission",None,payload(tests,patch))
    with (dest/"verify.bin").open("xb") as out:
        out.write(raw)
    result = receive(task,receipt.producer[:12],receipt.patch,path,dest,tests,raw)
    result["seconds"] = time.monotonic()-start
    write(dest/"grade.json",result)
    return result
