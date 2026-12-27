"""Short planner decisions with real DDB verification and recorded feedback.

One optional real Flash consultation per independent owner. The other roles
are fixtures. Only fixed commands, expressions and temporary repositories.
"""
import argparse
from dataclasses import replace
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

import agenda_control as control
from alongside_control import Deferred
from note_control import action
from partial_control import CASES, NAMES, check_cases, report
from provider_control import LIMITS, Supply, exercise, health, require, save
from swe import bridge_session
import task_adapter

# Calls include fixture grants. review_transport enforces a single
# actual request, only on the second turn of the original planner.
LIMIT = replace(LIMITS,calls=14,tokens=14*LIMITS.context,output=2048)
DELAY = 30
CANDIDATES = ("right","tool","late")
QUESTION = "Which candidate should run first? Send the name amber, blue or coral after considering the test evidence. Yield to abstain."
SOURCE = """(define trigger (plan:seen (data:record :source "left" :kind "signal-TRIGGER")))
(define answer (network [kind] (plan:seen (data:record :source "architect" :kind kind))))
(define first-choice
  (plan:when (answer "signal-amber") (plan:always (data:vector "right"))
    (plan:when (answer "signal-blue") (plan:always (data:vector "tool"))
      (plan:when (answer "signal-coral") (plan:always (data:vector "late"))
        (plan:always (data:vector "left"))))))
(define rank
  (network [rows board]
    (let-cell [failed others]
      (define failed (data:column (data:supersets rows (data:record :kind "refutation")) :source))
      (define others (data:exclude (data:vector "right" "tool" "late") failed))
      (data:get (data:record true (first-choice rows board) false others) (data:empty? failed)))))
(define plan (plan:ask-once trigger 90000 (plan:always "QUESTION") (plan:select rank)))"""


def program(arm):
    require(arm in ("early","full"),"Unknown arm")
    return SOURCE.replace("TRIGGER",arm).replace("QUESTION",QUESTION)


def task(i):
    title,_,expressions = CASES[i]
    options = "\n".join(f"{n} = {opt[0]}" for n,opt in zip(NAMES,expressions,strict=True))
    return (f"Repair the Python function {title}. Choose a candidate return expression using "
            "the examples from left. Prefer a correct first attempt. The public verifier "
            "checks every test. On failure the plan can test other candidates.\n"+options)


def note(samples):
    return "Regression examples "+json.dumps(report(samples),separators=(",",":"))


def script(i,arm,answer=None):
    tests = CASES[i][1]
    def send(name,samples):
        return dict(name=name,to=["architect"],message=note(samples))
    left = [action("inspect",command="first"),
            action("inspect",command="rest",signal=send("early",tests[:1])),
            action("signal",**send("full",tests)),action("leave")]
    architect = [dict(text=program(arm))]
    if answer:
        architect.append(action("yield") if answer=="yield" else action("signal",name=answer))
    return dict(architect=architect,left=left,
                **{r:[action("inspect",command="apply"),action("submit")] for r in CANDIDATES})


def body(expr):
    return f"def solve(x):\n    return {expr}\n".encode()


def create(path):
    control.repository(path)
    (path/"answer.py").write_bytes(body("None"))
    control.git(path,"add","answer.py")
    control.git(path,"commit","-qm","fixture")
    return control.git(path,"rev-parse","HEAD").decode().strip()


def valid(i,data,cases=CASES):
    # No generated code is executed. The bytes must match a known
    # expression exactly, and its independent implementation must pass.
    _,tests,choices = cases[i]
    return any(body(expr)==data and all(fn(x)==want for x,want in tests) for expr,fn in choices)


def assigned(i,role,command):
    require(role in CANDIDATES and command=="apply","Unexpected worker operation")
    return CANDIDATES.index(role)


def solve(path,meter,deadline,i,arm,*,answer=None,delay=DELAY,participants=script,goal=task,
          record=control.Record,transport="review_transport.clj",choice=assigned,cases=CASES,agent=None,
          reporter="left"):
    log = record(path)
    owner = SimpleNamespace(meter=meter,channel=lambda channel:channel,record=lambda item:None,
                            deadline=time.monotonic()+deadline-time.time(),check=lambda:None)
    save(path/"replies.json",participants(i,arm,answer))
    if agent is None:
        agent = control.client("ddb",assembly="delegated")
    bridge = partial(control.fixture_bridge,transport=transport)
    class Copies(Deferred):
        visible_at = 0

        def launch(self,role,command,*,retain=0):
            folder = self.ids[role]
            require(role not in self.jobs,"Busy copy")
            log.event(role,"launched",operation=command)
            if role==reporter:
                require(command in ("first","rest"),"Unknown test")
                tests = cases[i][1]
                data = note(tests[:1] if command=="first" else tests[1:]).encode()
                self.visible_at = time.monotonic()+(delay if command=="rest" else 0)
            else:
                index = choice(i,role,command)
                if index is None:
                    self.jobs[role] = (1,b"",b"Unknown operation. Use an offered command.")
                    return
                data = body(cases[i][2][index][0])
                (folder/"answer.py").write_bytes(data)
                control.git(folder,"add","answer.py")
                if control.git(folder,"diff","--cached","--name-only"):
                    control.git(folder,"commit","-qm","candidate")
            self.jobs[role] = (0,data,b"")
    def verify(work,role,candidate):
        return control.applies(work,role,candidate) and valid(i,control.git(
            work.ids[role],"show",candidate.head+":answer.py"),cases)
    def reject(solve,role,candidate,readers):
        solve.refute(candidate.digest,"candidate",role,"Regression failed.",readers)
    case = dict(case=i+1,arm=arm,delay=delay)
    with tempfile.TemporaryDirectory() as work:
        repo = Path(work)/control.HOME
        base = create(repo)
        job = SimpleNamespace(base=base,goal=goal(i))
        with patch.object(bridge_session,"bridge",bridge),patch.object(task_adapter,"Branches",Copies), \
             patch.object(task_adapter,"exportable",verify),patch.object(task_adapter,"rejected",reject):
            try:
                result = agent.run(job,log,owner,repo,None)
            except task_adapter.Unverified:
                return dict(case,verified=False,grants=len(log.requests),wall=time.monotonic()-log.start)
        submitted = control.git(repo,"diff","--binary",base,"HEAD")
        require(result.expected==sha256(submitted).hexdigest(),"Promotion mismatch")
        (path/"model.patch").write_bytes(submitted)
        clean = Path(work)/"verifier"
        create(clean)
        control.git(clean,"apply","--index","-",data=submitted)
        require(valid(i,(clean/"answer.py").read_bytes(),cases) and
                control.git(clean,"diff","--cached","--name-only")==b"answer.py\n" and
                result.details["support"]==3,"Incorrect patch or missing support")
    return dict(case,verified=True,wall=time.monotonic()-log.start,grants=len(log.requests),
                revisions=result.details["revisions"],patch=result.expected)


def dry_meter(limits=LIMIT):
    def observe(board):
        return dict(board,**{"calls-free":limits.calls,"tokens-held":0,
                            "tokens-spent":0,"tokens-free":limits.tokens})
    return SimpleNamespace(limits=limits,supply=None,address=("127.0.0.1",1),observe=observe,
                           status=lambda:dict(active=0,held=0))


def dry(path,arm,answer):
    path.mkdir(mode=0o700)
    result = solve(path,dry_meter(),time.time()+300,0,arm,answer=answer,delay=2 if arm=="full" else 25)
    save(path/"result.json",result)
    print(result,flush=True)
    require(result["verified"]==(answer!="yield"),"Unexpected scripted result")


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected route")
    check_cases()
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",LIMIT.slots)
    results = []
    try:
        for i in range(len(CASES)):
            folder = root/str(i+1)
            folder.mkdir(mode=0o700)
            pair = {}
            for arm in (("early","full") if i%2==0 else ("full","early")):
                pair[arm] = exercise(folder,store,arm,partial(solve,i=i,arm=arm),limits=LIMIT)
            results.append(pair)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",results)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--local-flash",type=Path)
    parser.add_argument("--arm",choices=["early","full"],default="early")
    parser.add_argument("--answer",choices=[*NAMES,"yield"],default="blue")
    opts = parser.parse_args()
    if opts.dry:
        dry(opts.dry.resolve(),opts.arm,opts.answer)
    else:
        live(opts.local_flash.resolve())
