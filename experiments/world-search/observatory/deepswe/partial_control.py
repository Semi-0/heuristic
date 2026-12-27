"""Short local Flash decisions on a streaming test result, with delayed controls.
Only fixed, pre-authored implementations run. No model-selected source or shell.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import patch

from dialogue import Dialogue, parse, worker_turn
from effect_port import ObservationWindow
from index_control import BUDGET, ROLES
from journal_tree import Memory
from metered_bridge import session
from pilot import client
from provider_control import Supply, exercise, health, require, save
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source

DELAY = 30
READERS = ["right","tool"]
NAMES = ["amber","blue","coral"]
# The expected outputs are independent test vectors. The first example
# distinguishes one implementation in three cases and two in the others.
CASES = [
 ("Page count", [(9,2),(0,0),(8,1),(16,2),(17,3)],
  [("x // 8",lambda x:x//8),("(x + 7) // 8",lambda x:(x+7)//8),("x",lambda x:x)]),
 ("Normalize a label", [(" Ab ","ab"),("a b","a b"),("A ","a"),(" Z","z")],
  [("x.strip().lower()",lambda x:x.strip().lower()),("x.lower()",lambda x:x.lower()),
   ("x.strip()",lambda x:x.strip())]),
 ("Handle negative counts", [(-4,0),(0,0),(3,3),(101,100),(99,99)],
  [("max(0, x)",lambda x:max(0,x)),("abs(x)",abs),
   ("min(100, max(0, x))",lambda x:min(100,max(0,x)))]),
 ("Keep a suffix", [("abcd","cd"),("xyz","yz"),("t","t"),("","")],
  [("x[:2]",lambda x:x[:2]),("x[2:]",lambda x:x[2:]),("x[-2:]",lambda x:x[-2:])]),
 ("Convert seconds", [(119,1),(120,2),(59,0),(61,1),(181,3)],
  [("x // 60",lambda x:x//60),("round(x / 60)",lambda x:round(x/60)),
   ("(x + 59) // 60",lambda x:(x+59)//60)])]
TASK = """Choose the next repair for a failing Python function. Its contract is defined
by a regression suite. A worker streams the first failure immediately and finishes
the remaining tests about 30 seconds later. Each review has one action. You can try
one candidate now or defer if the evidence is insufficient. Prefer an early correct
fix, avoid wrong changes. Unseen tests may distinguish otherwise plausible options.
Reply only with one JSON object {{"action":"signal","name":"CHOICE"}}. Replace CHOICE
with a candidate name or wait. A candidate is tested in isolation against the suite.
No commands or further reads.
Function: {title}. Candidates for return expression:
{choices}"""
SOURCE = """(define ready (plan:seen (data:record :source "left" :kind "trial")))
(define first-reader (plan:always (data:vector "EARLY")))
(define final-reader (plan:always (data:vector "FINAL")))
(define schedule (plan:select (plan:when ready final-reader first-reader)))
(define timed
  (plan:map-offers
    (network [rows board offer]
      (data:put (data:put offer :wake-ms 300000) :alarm true))
    schedule))
(define plan (plan:describe :milestone (plan:always "Check a candidate or defer") timed))"""


def program(i):
    return SOURCE.replace("EARLY",READERS[i%2]).replace("FINAL",READERS[1-i%2])


def task(case):
    return TASK.format(title=case[0],choices="\n".join(f"{n} = {opt[0]}" for n,opt in zip(NAMES,case[2],strict=True)))


def passes(case, name, examples):
    if name not in NAMES:
        return False
    fn = case[2][NAMES.index(name)][1]
    return all(fn(x)==expected for x,expected in examples)


def check_cases():
    matches = []
    for case in CASES:
        matches.append(sum(passes(case,n,case[1][:1]) for n in NAMES))
        require(sum(passes(case,n,case[1]) for n in NAMES)==1,"Ambiguous suite")
    require(matches==[1,1,2,2,1],"Changed first examples")


def report(tests):
    return [dict(input=x,expected=y) for x,y in tests]


def run_checks(tests, interval):
    # A controlled latency, independent of the model completion time.
    time.sleep(interval)
    return report(tests[1:]), time.monotonic()


def verdict(case, reply):
    choice = parse(reply,["signal"])
    name = choice.get("name")
    if set(choice)!={"action","name"} or name not in [*NAMES,"wait"]:
        return "invalid",False
    return name,passes(case,name,case[1])


def probe(root, meter, deadline, i, *, interval=DELAY):
    agent = client("ddb",assembly="delegated")
    log = Journal(root)
    case = CASES[i]
    early,late = READERS[i%2],READERS[1-i%2]
    def traced(folder, *, environment):
        env = portfolio_source.bind(environment,agent.assembly)
        return BridgeSessions(folder,environment=dict(env,OBS_VIEW_TRACE=str(root/"replay"),
                                                      OBS_INFERENCE_OUTPUT=str(BUDGET.output)))
    with session(traced,log,meter.address,BUDGET.slots) as send:
        opened = send("seek",runner="portfolio",capacity=BUDGET.slots,reserve=0)
        log.event("goal","opening",timing=opened["opening"],deadline=deadline)
        port = SolveSession(send,root,log.event,["architect",*ROLES],BUDGET.calls,program(i),
                            agent.library,counted=True,memory=Memory(root))
        tools = Dialogue(port,None,meter,log.event,base=None,initialize=None,start=None,
                         check=None,feedback=None,authorize=lambda *_:False)
        tools.roles = list(ROLES)
        window = ObservationWindow()
        def issue(expected):
            board = meter.observe(dict(roster=dict(authors=list(ROLES),goals=["candidate"]*len(ROLES),
                                                    done=[],repair=[]),refutations=0,
                                       clock=log.clock(ROLES,time.monotonic()+deadline-time.time()),
                                       **window.snapshot()))
            start = time.monotonic_ns()
            decision = port.order([r for r in READERS if r not in results
                                   and r not in [lease[1] for lease in port.active.values()]],board)
            require(list(port.pending)==[expected] and decision["alarm"] and not decision["cancel"],
                    "Unexpected timed grant")
            board["experiment"] = window.feedback(decision,start)
            until = int(min(deadline,time.time()+decision["wake-ms"]/1000-(time.monotonic_ns()-start)/1e9)*1000)
            uid = log.event(expected,"model_request",lease=port.pending[expected],purpose="work",deadline=until)
            p = worker_turn(port,expected,uid,until,goal=task(case),board=board,purpose="work",
                            limit=BUDGET.output+12000)
            require(p["status"]=="ready","Failed context preparation")

        results = {}
        with ThreadPoolExecutor(max_workers=1) as pool:
            log.event("left","launched",interval=interval)
            future = pool.submit(run_checks,case[1],interval)
            tools.note("left",ROLES,"progress",dict(state="running",examples=report(case[1][:1])))
            window.observe("left","signal-progress")
            issue(early)
            complete = False
            while len(results)<2:
                if not complete and future.done():
                    tests,finished = future.result()
                    log.event("left","arrived",exit=1,available=finished-log.start)
                    tools.note("left",ROLES,"shell",dict(state="complete",examples=tests),
                               needs=["turn-1"],exit_code=1)
                    window.observe("left","trial",exit=1)
                    complete = True
                    issue(late)
                if port.active:
                    for done in port.poll()["ready"]:
                        require(done["status"]=="accepted" and not done.get("author"),"Missing receipt")
                        reply = done["result"]
                        role = done["lease"][1]
                        log.event(role,"model_reply",request=done["id"],text=reply["text"],usage=reply["usage"],
                                  truncated=reply["truncated?"],finish=reply["finish-reason"])
                        name, ok = verdict(case,reply)
                        log.event(role,"verdict",choice=name,verified=ok)
                        results[role] = dict(choice=name,verified=ok)
                if time.time()>deadline:
                    raise TimeoutError("Trial expired")
                time.sleep(.025)
        require(not port.active and send("cancel").get("cancelled"),"Scope stayed open")
    return dict(case=i+1,early=early,results=results)


def scripted(root,overlap=False):
    from agenda_control import offline
    from swe import bridge_session
    root.mkdir(mode=0o700)
    replies = {role:[dict(text=json.dumps(dict(action="signal",name="blue")))] for role in READERS}
    if overlap:
        replies["right"][0]["wait"]="second-reader"
    save(root/"replies.json",replies)
    class ScriptJournal(Journal):
        def event(self,role,kind,**fields):
            uid = super().event(role,kind,**fields)
            if role=="tool" and kind=="context":
                (root/"second-reader").touch()
            return uid
    meter = SimpleNamespace(address=("127.0.0.1",1),observe=lambda b:dict(b,**{
        "calls-free":2,"tokens-held":0,"tokens-free":BUDGET.tokens,"tokens-spent":0}))
    with patch.object(bridge_session,"bridge",offline),patch.dict(probe.__globals__,Journal=ScriptJournal):
        result = probe(root,meter,time.time()+300,0,interval=8)
    save(root/"result.json",result)
    print(result,flush=True)
    require(all(r["verified"] for r in result["results"].values()),"Missing script answer")


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected provider route")
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",BUDGET.slots)
    results = []
    try:
        for i in range(len(CASES)):
            path = root/str(i+1)
            path.mkdir(mode=0o700)
            def trial(folder,meter,deadline):
                return probe(folder,meter,deadline,i)
            results.append(exercise(path,store,"ddb",trial,limits=BUDGET))
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",results)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--dry",type=Path)
    args.add_argument("--dry-overlap",type=Path)
    args.add_argument("--local-flash",type=Path)
    opts = parser.parse_args()
    check_cases()
    if opts.dry_overlap:
        scripted(opts.dry_overlap.resolve(),True)
    elif opts.dry:
        scripted(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve())
