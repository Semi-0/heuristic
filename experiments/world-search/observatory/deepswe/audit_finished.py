"""Reconstruct a supervised grade and its task clock without invoking a client."""
import json
from pathlib import Path
import tempfile

from submission import Submission
from audit_grader import grade
from check_grader import command, digest, payload, reports, require
from task_owner import read, reconcile


def matches_evidence(messages, allowed):
    """Verify legacy and reference-bearing packets in their projected order."""
    if len(messages)!=len(allowed):
        return False
    for msg,(key,expected) in zip(messages,allowed.items(),strict=True):
        if msg["role"]!="user":
            return False
        if isinstance(expected,dict):
            body = json.loads(msg["content"])
            if body!=expected and body!=dict(expected,ref=key):
                return False
        elif msg["content"]!=expected:
            return False
    return True


def journal(path):
    events = [json.loads(r) for r in path.read_bytes().splitlines()]
    times = [r["seconds"] for r in events]
    require(times and times[0]>=0 and times==sorted(times),"Missing or reversed events")
    return events


def verified(work, task, receipt, tests, *, build=command):
    """Derive the grade again from the exact stream received from the verifier."""
    dest = work/"grading"
    verifier = read(dest/"handle.json")["container"]
    wire = (dest/"verify.bin").read_bytes()
    checks = read(dest/"verify.json")
    result = read(dest/"grade.json")
    cmd = build("verify",task.image,task.base,"submission",None)
    patch = (work/"model.patch").read_bytes()
    vid,received,archive = wire.split(b"\n",2)
    require(vid.decode()==verifier[:12]!=receipt.producer[:12] and
            digest(patch)==received.decode()==receipt.patch and
            checks==dict(image=task.image,base=task.base,mode="submission",exit=0,
                         seconds=checks["seconds"],argv_sha256=digest(json.dumps(cmd).encode()),
                         input_sha256=digest(payload(tests,patch)),output_sha256=digest(wire)),
            "Mismatched verifier input, output or identity")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        reports(folder,archive)
        def contents(root):
            return {p.relative_to(root):digest(p.read_bytes()) for p in root.rglob("*") if p.is_file()}
        require(contents(folder)==contents(dest/"verifier"),"Archived verifier files differ")
        score = grade(json.loads(tests["config.json"]),folder)
    require(result==dict(task=task.name,producer=receipt.producer[:12],verifier=vid.decode(),
                         patch=receipt.patch,score=score,seconds=result["seconds"])
            and 0<checks["seconds"]<=result["seconds"],"Verifier result mismatch")
    return result


def finished(path, task, client, limits, tests, *, build=command):
    """Use one origin for supervisor, solver, collector and verifier timestamps."""
    work = path/"task"
    terminal = read(path/"terminal.json")
    opened = read(work/"opened.json")
    spec = read(path/"request.json")
    start = terminal["start"]
    offset = task.seconds-opened["seconds"]
    require(terminal["task"]==opened["task"]==task.identity() and spec["task"]==vars(task)
            and spec["deadline"]==start+task.seconds and spec["arguments"]==vars(client)
            and spec["client"]==opened["client"]==terminal["client"]==client.name
            and opened["limits"]==terminal["limits"]==vars(limits)
            and terminal["status"]=="graded" and not (path/"unverified.json").exists(),
            "Wrong assignment or client")
    events = journal(path/"lifecycle.jsonl")
    require([e["kind"] for e in events]==["opening","connected","admitted","exit",
             "branches-retired","handoff","settled","grading"],"Incomplete lifecycle")
    _,connected,admitted,exited,retired,handoff,settled,grading = events
    balance = read(path/"balance.json")
    reconcile(balance,settled["charges"],path/"meter.jsonl")
    require(exited["code"]==0 and settled["balance"]==balance and retired["charges"]==settled["charges"],
            "Incomplete exit or accounting")
    attempt = journal(work/"attempt.jsonl")
    require(attempt[0]["action"]=="opened" and attempt[-1]["action"]=="exit"
            and attempt[-1]["balance"]==balance and all(e["reason"] is None for e in attempt),
            "Attempt did not finish normally")

    receipt = Submission(**read(work/"submission.json"))
    receipt.check(task)
    transfer = read(path/"handoff.json")
    delivery = read(work/"delivery.json")
    collection = read(work/"collection.json")
    cid = receipt.producer
    require(cid==admitted["container"]==transfer["container"]==read(work/"handle.json")["container"]
            and read(work/"retired.json")==dict(producer=cid,patch=receipt.patch)
            and grading["patch"]==terminal["patch"]==receipt.patch
            and transfer["delivery"]["expected"] in (None,receipt.patch)
            and delivery==dict(transfer["delivery"]["details"],wall=terminal["local_wall"],
                               submit_seconds=delivery["submit_seconds"])
            and (work/"model.patch").stat().st_size==collection["bytes"]
            and 0<collection["seconds"]==terminal["collection"]<task.collect_seconds,
            "Incomplete transfer")
    log = journal(work/"events.jsonl")
    previous, seen = {}, set()
    for e in log:
        require(e["after"]==previous.get(e["role"]) and e["id"] not in seen,
                "Broken journal dependency")
        previous[e["role"]] = e["id"]
        seen.add(e["id"])
    sent,removed = log[-2:]
    require(sent["kind"]=="submitted" and sent["after"]==transfer["last"]
            and removed["kind"]=="removed" and removed["container"]==cid,
            "Missing collector close")
    result = verified(work,task,receipt,tests,build=build)
    require(terminal["reward"]==result["score"]["reward"] and terminal["verifier"]==result["verifier"]
            and transfer["at"]==handoff["submitted"] and transfer["at"]-start==terminal["submitted"]
            and connected["seconds"]<=offset<admitted["seconds"]<terminal["submitted"]<task.seconds
            and terminal["submitted"]<=exited["seconds"]<=handoff["seconds"]<=offset+sent["seconds"]
            and sent["seconds"]<=delivery["submit_seconds"]<=removed["seconds"]-collection["seconds"]
            and removed["seconds"]<=delivery["wall"]<=settled["seconds"]-offset
            and settled["seconds"]<=terminal["through_removal"]<=grading["seconds"]
            and grading["seconds"]+result["seconds"]<=terminal["wall"],
            "Incorrect terminal grade or timeline")
    return dict(start=start,offset=offset,admitted=admitted["seconds"],submitted=terminal["submitted"],
                exit=exited["seconds"],accepted=handoff["seconds"],collection=collection["seconds"],
                through_removal=terminal["through_removal"],grading=result["seconds"],
                wall=terminal["wall"],reward=terminal["reward"],patch=receipt.patch,
                worker_owner=connected["owner"],branches=retired["count"]),log
