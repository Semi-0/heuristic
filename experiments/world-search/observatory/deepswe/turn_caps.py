"""Two concurrent Lain policy authors under distinct, grant-local output limits.

Each proposal is observed only in an isolated policy world. The fixture has
no workspace, shell, external task, automatic repair, or retry path.
"""
import argparse
import json
import os
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import patch

from effect_port import ObservationWindow
from meter import TurnLimits
from metered_bridge import session
from pilot import client
from provider_control import Supply, exercise, health, require, save
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source

BUDGET = TurnLimits(calls=2,slots=4,tokens=262144,output=1536,minimum_output=512)
AUTHORS = ["left","right"]
CASES = [(64,256),(96,384),(128,320),(48,192),(160,512)]
PROTOCOL = """Write only Lain source. No prose or fences. Define choose as
(define choose (network [rows b] ...)). The vector rows can be ignored.
Use (data:get b :key) for a board value. Available forms include
(if condition then-expression else-expression), (< x y), (= x y), (+ x y),
(* x y), (and x y). You may also define helper networks. No effects."""
TASK = """Write a reusable rule for allocating a spare review while a worker runs.
A review needs :setup milliseconds plus :per-token milliseconds for every
token granted. The integer field :left is the remaining time in milliseconds.
Return the largest of {low} or {high} tokens that fits including setup.
Exact fits count. Return 0 if neither fits or if :free is 0 (no spare slot).
The rule will be checked against changing clocks and worker availability.
Be concise. Your output allowance includes reasoning and final source."""
SCHEDULE = """(define both (plan:team (data:vector "left" "right")))
(define short (network [rows b] (data:get b :output-min)))
(define long (network [rows b] (data:get b :output-max)))
(define limited (plan:map-offers (generation:for "SHORT" short) both))
(define plan (plan:map-offers (generation:for "LONG" long) limited))"""


def program(i):
    return SCHEDULE.replace("SHORT",AUTHORS[i%2]).replace("LONG",AUTHORS[1-i%2])


def boards(i):
    small,large = CASES[i]
    setup,cost = 101+31*i,17+i
    return [(setup,cost,setup+allowance*cost+delta,free)
            for allowance,delta,free in ((small,-1,1),(small,0,1),(large,-1,2),
                                         (large,0,1),(large,1,1),(large,100,0))]+[
        (0,1,small,2),(setup*2,cost+1,setup,1),(1,5,large*5+2,1)]


def expected(i):
    return [max([0]+[v for v in CASES[i] if free and setup+cost*v<=left])
            for setup,cost,left,free in boards(i)]


def experiment(i,source):
    samples = " ".join(
        f"(choose (data:vector) (data:record :setup {s} :per-token {c} :left {ms} :free {n}))"
        for s,c,ms,n in boards(i))
    return source+"\n(define accepted (data:record :limits (data:vector "+samples+")))"


def verdict(i,answer):
    vector = answer.get("limits") if isinstance(answer,dict) else None
    if not (isinstance(vector,list) and len(vector)==len(boards(i)) and
            all(type(n) is int for n in vector)):
        return "invalid",0
    score = sum(a==b for a,b in zip(vector,expected(i),strict=True))
    return ("verified" if score==len(vector) else "wrong"),score


def check(port,i,result):
    if result["truncated?"] or result["finish-reason"]=="length":
        return "truncated",0
    if result["finish-reason"]!="stop" or not result["text"].strip():
        return "invalid",0
    source = experiment(i,result["text"])
    if len(source.encode("utf-16-le"))>65534:
        return "invalid",0
    # Validation is an ordinary isolated proposal, with no grants. Only
    # its observed value is eligible to satisfy the independent checks.
    try:
        answer = port.policy(source).sample({})
    except ValueError as exc:
        if str(exc)!="Unresolved effect policy":
            raise
        return "invalid",0
    return verdict(i,answer)


def probe(root,meter,deadline,i):
    agent = client("ddb",assembly="delegated")
    log = Journal(root)
    def traced(folder,*,environment):
        env = portfolio_source.bind(environment,agent.assembly)
        return BridgeSessions(folder,environment=dict(env,OBS_VIEW_TRACE=str(root/"replay"),
                                                      OBS_INFERENCE_OUTPUT=str(BUDGET.output)))
    with session(traced,log,meter.address,BUDGET.slots) as send:
        opened = send("seek",runner="portfolio",capacity=BUDGET.slots,reserve=0)
        log.event("goal","opening",timing=opened["opening"],deadline=deadline)
        port = SolveSession(send,root,log.event,AUTHORS,BUDGET.calls,program(i),
                            agent.library,counted=True)
        board = meter.observe(dict(roster=dict(authors=AUTHORS,goals=["strategy"]*2,done=[],repair=[]),
                                   refutations=0,**ObservationWindow().snapshot()))
        decision = port.order(AUTHORS,board)
        limits = {r["role"]:r["tokens"] for r in decision["outputs"]}
        require(list(port.pending)==AUTHORS and limits=={AUTHORS[i%2]:BUDGET.minimum_output,
                AUTHORS[1-i%2]:BUDGET.output},"Missing distinct Lain budgets")
        goal = TASK.format(low=CASES[i][0],high=CASES[i][1])
        for role in AUTHORS:
            uid = log.event(role,"model_request",lease=port.pending[role],purpose="policy")
            header = dict(worker=role,output_tokens=limits[role],includes_reasoning=True)
            ctx = port.start_turn(role,uid,int(deadline*1000),subject="strategy",limit=BUDGET.context,
                protocol=PROTOCOL,before=[dict(role="user",content=goal)],
                updates=[dict(role="user",content=json.dumps(header))])
            require(ctx["status"]=="ready" and ctx["reserve"]==limits[role],"Context reserve mismatch")
        results = {}
        while port.active:
            require(time.time()<deadline,"No terminal reply")
            ready = port.poll()["ready"]
            for item in ready:
                require(item["status"]=="accepted" and not item.get("author"),"Missing receipt")
                role,result = item["lease"][1],item["result"]
                log.event(role,"model_reply",request=item["id"],text=result["text"],usage=result["usage"],
                          truncated=result["truncated?"],finish=result["finish-reason"])
                status,passed = check(port,i,result)
                results[role] = dict(status=status,passed=passed,limit=limits[role])
                log.event(role,"verdict",**results[role])
            if not ready:
                time.sleep(.025)
        require(not port.pending and send("cancel").get("cancelled"),"Unclosed session")
    return dict(case=i+1,results=results)


def scripted(root):
    from agenda_control import offline
    from swe import bridge_session
    root.mkdir(mode=0o700)
    code = """(define choose (network [rows b]
      (define cost (data:get b :per-token))
      (define base (data:get b :setup))
      (define time (data:get b :left))
      (if (= (data:get b :free) 0) 0
        (if (< time (+ base (* 64 cost))) 0
          (if (< time (+ base (* 256 cost))) 64 256)))))"""
    save(root/"replies.json",dict(left=[dict(text=code)],right=[dict(text=code,truncated=True)]))
    meter = SimpleNamespace(address=("127.0.0.1",1),observe=lambda b:dict(b,**{
        "calls-free":2,"tokens-held":0,"tokens-free":BUDGET.tokens,"tokens-spent":0,
        "output-min":BUDGET.minimum_output,"output-max":BUDGET.output}))
    with patch.object(bridge_session,"bridge",offline):
        result = probe(root,meter,time.time()+180,0)
    save(root/"result.json",result)
    print(result,flush=True)
    require(result["results"]["left"]["status"]=="verified" and
            result["results"]["right"]["status"]=="truncated","Unexpected scripted classification")


def live(root):
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected route")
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
    args.add_argument("--local-flash",type=Path)
    opts = parser.parse_args()
    if opts.dry:
        scripted(opts.dry.resolve())
    else:
        live(opts.local_flash.resolve())
