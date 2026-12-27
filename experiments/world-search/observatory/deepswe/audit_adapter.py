"""Reconcile synthetic deliveries, including separately captured clients."""
import argparse
import json
from pathlib import Path
import sqlite3
from contextlib import closing

from audit_dialogue import check_receipts, project_events
from adapter_control import RULE, LIMITS, PROMPT, SHELL, BASE, COLLECT, Task
from audit_meter import rows, require, reconcile_meter, trace_packets
from handoff import reconcile
from submission import Submission


def load(file):
    return json.loads(file.read_bytes())


def inspect(path, replay):
    task = path/"task"
    ddb = path.name=="ddb"
    client = "ddb" if ddb else "autolith"
    opened = load(task/"opened.json")
    receipt = Submission(**load(task/"submission.json"))
    sample = Task(0,"binary-fixture",opened["task"]["image"],BASE,PROMPT,COLLECT,160,30)
    receipt.check(sample)
    require(opened["task"]==receipt.task and opened["client"]==client and opened["limits"]==vars(LIMITS),
            "Wrong fixture or limits")
    log = rows(task,"events.jsonl")
    def get(kind):
        return [r for r in log if r["kind"]==kind]
    delivery = load(task/"delivery.json")
    grade = load(task/"control.json")
    collect = load(task/"collection.json")
    require(get("created")[0]["container"]==get("removed")[0]["container"]==receipt.producer and
            load(task/"retired.json")==dict(producer=receipt.producer,patch=receipt.patch) and
            get("clean")[0]["base"]==BASE and grade["verifier"]!=receipt.producer[:12] and
            grade["score"]==1 and receipt.head!=BASE and
            collect["bytes"]==(task/"model.patch").stat().st_size==215 and
            get("submitted")[0]["seconds"]<=delivery["submit_seconds"]<
            get("removed")[0]["seconds"]<=delivery["wall"] and
            receipt.dirty!=ddb and not get("interrupted"), "Inconsistent delivery")
    reconcile(vars(receipt),task/"model.patch",grade["received"])
    summary,balance,wire = reconcile_meter(path,"ddb" if ddb else "acp",3 if ddb else 2,
                                          delivery["wall"],tokens=LIMITS.tokens,calls=LIMITS.calls)
    require(balance==load(path/"balance.json"),"Provider settlement changed")
    db = (path.parent/"supply/supply.db").resolve().as_uri()+"?mode=ro"
    with closing(sqlite3.connect(db,uri=True)) as store:
        expected = {(r["id"],r["prompt"],12288,40,r["finish"])
                    for r in rows(path,"meter.jsonl") if r["event"]=="settle"}
        account, = {store.execute("select owner from calls where id=?",(uid,)).fetchone()[0] for uid in wire}
        require(set(store.execute("select id,prompt,cap,completion,finish from calls where owner=?",
                                  (account,)))==expected and
                list(store.execute("select detached from owners where id=?",(account,)))==[(1,)] and
                not list(store.execute("select name from tools where owner=? and removed=0",(account,))),
                "Outstanding charges or workspace")
    if ddb:
        steps = check_receipts(log)
        packets,contexts,requests = trace_packets(task,wire,log)
        require([r["role"] for r in requests]==["architect","left","left"]
                and [packets[r["id"]][1] for r in requests]==[RULE,json.dumps(dict(action="inspect",command=SHELL)),
                                                             json.dumps(dict(action="submit"))]
                and get("order")[1]["source"]==RULE and get("checked")[0]["passed"]
                and get("promoted")[0]["digest"]==get("checked")[0]["digest"]==receipt.patch
                and get("promoted")[0]["submitted"]==receipt.head
                and get("verified")[0]["proof"]=={"status":"verified","premise-count":3,"cancel":[]}
                and delivery["remaining"]==1 and delivery["support"]==3 and delivery["revisions"]==1,
                "Invalid submission proof")
        require(all(packets[r["id"]][0][1]["content"]==sample.goal
                    for r in requests) and contexts[requests[-1]["id"]]["ids"]==["turn-1"],
                "Missing assignment or shell result")
        summary.update(receipts=len(steps),opening=get("runtime")[0]["elapsed"],
                       first=get("model_request")[0]["seconds"],proof=get("verified")[0]["seconds"])
        if replay:
            project_events(log,dict(selection="left",pages=0),replay,streams=True,
                           programs={"allocation":RULE})
    else:
        require([e["fields"]["status"] for e in get("acp-tool")]==["in_progress","completed"]
                and get("acp-end")[-1]["fields"]["method"]=="session/close"
                and delivery["stop"]=="end_turn" and load(task/"answer.json")["text"]=="Committed the requested change.",
                "Incomplete native tool exchange")
    return dict(**summary,submitted=delivery["submit_seconds"],collection=collect["seconds"],
                patch=receipt.patch,dirty=receipt.dirty,grade=grade["score"],task=receipt.task)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ddb",type=Path)
    parser.add_argument("native",type=Path)
    parser.add_argument("--replay",type=Path)
    args = parser.parse_args()
    ddb = inspect(args.ddb,args.replay)
    native = inspect(args.native,None)
    require(ddb["task"]==native["task"] and ddb["patch"]==native["patch"] and
            (args.ddb/"task/model.patch").read_bytes()==(args.native/"task/model.patch").read_bytes(),
            "Workload or patch mismatch")
    print(json.dumps(dict(ddb=ddb,autolith=native,same_session=args.ddb.parent==args.native.parent),indent=2))
