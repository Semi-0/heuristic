"""One local Lain author grant from an allowlisted historical scheduling prefix.

There is no worker, shell, workspace, task runner, evaluator or retry in this
driver. Proposed source must pass the usual isolated policy port separately.
"""
import argparse
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import time

from dialogue import action_body, first_commands
from meter import Limits
from pilot import client
from provider_control import Supply, exercise, health, require, save
from task_adapter import BridgeSessions, Journal, SolveSession, portfolio_source, session

ARM = "window"
# Match the observed per-call cap. Only a single metered author turn is possible.
LIMIT = Limits(tokens=131072, calls=1, output=32768)
ROLES = ["left","right","tool","late"]
ROLE = "architect"
TASK = """Write a reusable Lain allocation plan for a team working on a repository repair.
We will evaluate your plan on scheduling observations only. Return Lain source
defining plan. No commands are available here. Minimize delay to useful work
and a verified patch. You choose the team, strategy and when to reconsider.
A public invalid-action means that action did not run. It does not refute
the worker's hypothesis. Independent tools can still be running.
The following snapshot is the first evaluation board. The outer one-call
budget covers only writing your plan. Use current board values at each
decision. The next observations are unknown. All times are milliseconds.
"""


def prefix(journal):
    # Stop reading at the first public invalid action. Project numeric
    # timing and membership only, never raw history, notes or task text.
    with journal.open() as stream:
        for line in stream:
            event = json.loads(line)
            if event["kind"] != "order":
                continue
            b = event["decision"].get("observations")
            if not b or b["timeline"][-1]["kind"] != "invalid-action":
                continue
            require(event["decision"]["status"]=="scheduled" and
                    [r["kind"] for r in b["timeline"]]==["open","invalid-action"],
                    "Unexpected prefix")
            roster = {k:b["roster"][k] for k in ("authors","ready","running","consultants")}
            require(roster["authors"] == ROLES and roster["consultants"]==[ROLE] and
                    all(isinstance(v,list) and all(n in ROLES+[ROLE] for n in v)
                        for v in roster.values()), "Unexpected names")
            def number(n):
                require(type(n) is int and 0 <= n < 2**53,"Expected clock or count")
                return n
            rows = []
            for r in b["timeline"]:
                require(r["source"] in ROLES+["session"],"Unexpected source")
                rows.append(dict(kind=r["kind"],source=r["source"],id=number(r["id"]),ms=number(r["ms"])))
            c = b["clock"]
            clocks = {r:{k:number(t[k]) for k in ("last-tool-ms","last-model-ms","tool-ms","model-ms") if k in t}
                      for r,t in c["workers"].items() if r in ROLES+[ROLE]}
            fields = {k:number(b[k]) for k in ("capacity","busy","remaining","calls-free","turn","output-fixed")}
            require(fields["output-fixed"] == LIMIT.output, "Different historical generation limit")
            return dict(fields,roster=roster,timeline=rows,clock={"workers":clocks,
                        "elapsed-ms":number(c["elapsed-ms"]),"remaining-ms":number(c["remaining-ms"])})
    raise ValueError("No matching prefix")


def prompt(snapshot):
    return TASK+json.dumps(snapshot,sort_keys=True,separators=(",",":"))


def declaration(reply):
    body,_ = action_body(reply,True)
    if body["truncated?"]:
        return "truncated",None
    direct = first_commands(body,ROLES,assignments=True,proposal=True)
    if direct:
        return "start",direct[2]
    return "source",body["text"] or None


def author(path,meter,deadline,*,snapshot):
    ddb = client("ddb",assembly=ARM)
    log = Journal(path)
    def traced(root,*,environment):
        env = portfolio_source.bind(environment,ddb.assembly)
        return BridgeSessions(root,environment=dict(env,OBS_VIEW_TRACE=str(path/"replay"),
                              OBS_INFERENCE_OUTPUT=str(LIMIT.output)))
    with session(traced,log,meter.address,LIMIT.slots) as send:
        # Only the trusted portfolio's normal opening and counted author
        # are needed. No continuation of the task program is executed.
        opening=send("seek",runner="portfolio",capacity=LIMIT.slots,reserve=0)
        log.event("goal","opening",timing=opening["opening"])
        port=SolveSession(send,path,log.event,[ROLE,*ROLES],LIMIT.calls,
                          ddb.initial,ddb.library,counted=True)
        board=meter.observe(dict(roster=dict(authors=ROLES,goals=["candidate"]*len(ROLES),
                                  done=[],repair=[]),refutations=0,
                                  timeline=[dict(id=1,source="session",kind="open",ms=0)],
                                  **{"previous-ms":0}))
        decision=port.order([ROLE],board)
        require(list(port.pending)==[ROLE] and decision["status"]=="scheduled","No author grant")
        uid=log.event(ROLE,"model_request",lease=port.pending[ROLE],purpose="author")
        context=port.start_author(ROLE,uid,int(deadline*1000),board=board,contract=ddb.author,
                                  goal=prompt(snapshot),subject="candidate",limit=LIMIT.context)
        require(context["status"]=="ready" and not context["ids"],"Author context mismatch")
        while time.time()<deadline:
            ready=port.poll()["ready"]
            if ready:
                item,=ready
                require(item["id"]==uid and item["status"]=="accepted" and not port.active
                        and not port.pending,"Unmatched author response")
                reply=item["result"]
                kind,source=declaration(reply)
                digest=sha256(source.encode()).hexdigest() if source else None
                log.event(ROLE,"model_reply",lease=item["lease"],request=uid,
                          usage=reply["usage"],response=kind,digest=digest)
                send("cancel")
                return dict(response=kind,digest=digest,elapsed=time.monotonic()-log.start)
            time.sleep(.1)
    raise TimeoutError("Missing author response")


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal",type=Path)
    parser.add_argument("--local-flash",type=Path,required=True)
    args=parser.parse_args()
    require(not any(os.environ.get(k) for k in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Unexpected route")
    public=prefix(args.journal)
    root=args.local_flash.resolve()
    root.mkdir(mode=0o700)
    save(root/"prefix.json",public)
    save(root/"before.json",health())
    store=Supply.create(root/"supply",LIMIT.slots)
    try:
        result=exercise(root,store,ARM,partial(author,snapshot=public),limits=LIMIT)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",result)
