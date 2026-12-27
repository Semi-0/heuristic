"""Focused endpoint check for the responsive assembly. No provider or benchmark."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

from audit_worker import History, grants_and_leases, load, require
from direct_control import control, reply, GOAL, script, Probes, create, reject
from meter import Limits
from pilot import client
from journal_replay import document, ms, trace


CASES={"correct":4,"one":1,"revise":4}
NOTE="Input is readable. Please consider another worker."
REPLACEMENT='(define plan (plan:team (data:vector "tool")))'
ORIGINAL = "0bccade6eae5a714e8e172e1bfb997cdcd2fc34e4f513e07284ec71b85fee74b"


def team(mode):
    if mode=="correct":
        return script(mode)
    start=reply("start",workers={"left":"probe"})
    ask=reply("signal",name="review",to=["architect"],message=NOTE)
    finish=reply("inspect+submit",command="commit-product")
    if mode=="one":
        return dict(architect=[start,reply("yield")],left=[ask,finish])
    return dict(architect=[start,reply("revise",source=REPLACEMENT)],
                left=[ask,reply("leave")],tool=[finish])


def audit(path,mode,*,frozen=None):
    history=History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    def messages(req):
        return load(path/(req["id"]+".json"))
    def header(req):
        return json.loads(messages(req)[2]["content"])
    result=load(path/"result.json")
    package=client("ddb",assembly="responsive")
    author,initial=package.author,package.initial
    if frozen is not None:
        # Check the earlier entry against its explicit, pinned snapshot.
        # No frozen declaration is loaded into a solver or exported to HTML.
        initial=frozen["initial"]
        require(frozen["assembly"]==package.assembly
                and (initial==package.initial or sha256(initial.encode()).hexdigest()==ORIGINAL)
                and frozen["library"]==package.library and frozen["grants"]==24,
                "Different control inputs")
        author=frozen["author"]
    require(isinstance(author,str) and author,"Missing planner manual")
    limits=Limits(calls=24,slots=CASES[mode],tokens=24*131072)
    grants_and_leases(path,history,get,dict(result,grants=result["calls"]),limits)
    orders=get("order")
    groups=[[x["role"] for x in e["decision"]["issued"]] for e in orders if e["decision"].get("issued")]
    first,second=get("model_request","architect")
    proof,=get("verified")
    saved,=get("promoted")
    direct,=get("direct")
    require(load(path/"replies.json")==team(mode) and first["purpose"]=="author"
            and orders[0]["source"]==initial==header(first)["active"]
            and messages(first)[0]["content"].startswith(author+"\n\n")
            and all(o["library_sha256"]==sha256(package.library.encode()).hexdigest()
                    for o in orders if o.get("source"))
            and result["support"]==proof["proof"]["premise-count"]==3 and result["product"]==42
            and result["patch"]==sha256((path/"model.patch").read_bytes()).hexdigest()
            and result["revisions"]==int(mode=="revise") and saved["seconds"]<=proof["seconds"]
            and all(e["readers"]==[e["role"]] for e in get("evidence") if e["category"]=="shell"),
            "Unexpected interface, private output or proof")
    if initial==package.initial:
        # Check the materialized provider message rather than the presence
        # of an example in the source the worker can already read.
        expected=["tool" if mode=="correct" else "left"]
        offered=[]
        for req in get("model_request"):
            tip=header(req).get("experiment",{}).get("brief",{}).get("review")
            if tip:
                require('{"action":"signal","name":"review","to":["architect"],"message":"..."}' in tip
                        and "architect" in header(req)["note_recipients"],"Missing review route")
                offered.append(req["role"])
        require(offered==expected,"Review unavailable or advertised after use")
    h=header(second)
    if mode=="correct":
        require(second["purpose"]=="author" and h["board"]["experiment"]["brief"]["correction"]
                and orders[1]["source"]=="" and orders[1]["decision"]["status"]=="invalid"
                and groups==[["architect"],["architect"],["tool"]] and direct["workers"]==["tool"]
                and len(get("launched"))==1 and get("launched")[0]["seconds"]>=direct["seconds"]
                and saved["role"]=="tool","Truncated reply started work or lost the correction")
    else:
        peer,=[e for e in get("evidence") if e["category"]=="peer"]
        note=history.memory.recall("architect",peer["ref"])
        require(second["purpose"]=="consult" and direct["workers"]==["left"]
                and peer["readers"]==["left","architect"] and peer["seconds"]<=second["seconds"]
                and messages(second)[3:]==[dict(role="user",content=note)]
                and json.loads(note)==dict(worker="left",label="review",unverified_message=NOTE,ref=peer["ref"])
                and h["policy"]==initial and h["experiment"]["events"][-1]["kind"]=="signal-review"
                and h["allocation"]["capacity"]==limits.slots
                and all("architect" in header(req)["note_recipients"]
                        for req in get("model_request","left")[:1]),"Missing or excess reviewer evidence")
        answer,=get("intent","architect")
        if mode=="one":
            require(groups==[["architect"],["left"],["architect"],["left"]]
                    and answer["action"]=="yield" and saved["role"]=="left","Slot was not returned")
        else:
            change,=get("order","architect")
            require(groups[:3]==[["architect"],["left"],["left","architect"]]
                    and groups[3:]==[["tool"]] and answer["action"]=="revise"
                    and answer["seconds"]<=change["seconds"] and change["source"]==REPLACEMENT
                    and change["decision"]["status"]=="scheduled" and saved["role"]=="tool",
                    "Missing overlap or revision")
    return dict(case=mode,groups=groups,proof=proof["seconds"],wall=result["wall"],patch=result["patch"])


def render(root,*,frozen=None):
    labels={"correct":"Correction after cutoff","one":"One slot · Review and yield",
            "revise":"Concurrent review · New worker"}
    arms=[]
    for mode in CASES:
        path=root/mode
        summary=audit(path,mode,frozen=frozen)
        view=trace(path,scripts=(client("ddb",assembly="responsive").initial,REPLACEMENT),scripted=True)
        arms.append(dict(view,pair=len(arms)+1,label=labels[mode],fixture=True,passed=True,
                         calls=sum(map(len,summary["groups"])),wall=ms(summary["wall"]),
                         proof=ms(summary["proof"])))
    return document(arms)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--replay",type=Path,help="Export a private replay of the audited sessions")
    source=parser.add_mutually_exclusive_group()
    source.add_argument("--exercise",action="store_true",help="Create new offline fixtures before auditing")
    source.add_argument("--frozen",type=Path,help="Verify an archived policy and planner manual against this snapshot")
    args=parser.parse_args()
    root=args.root.resolve()
    frozen=load(args.frozen) if args.frozen else None
    if args.exercise:
        root.mkdir(mode=0o700)
        with patch.object(control,"GOAL",GOAL), patch.object(control.task_adapter,"rejected",reject):
            for mode,slots in CASES.items():
                control.exercise(root/mode,assembly="responsive",responses=lambda:team(mode),
                                 workspaces=Probes,create=create,revisions=int(mode=="revise"),
                                 slots=slots,seconds=110)
    if args.replay:
        args.replay.write_text(render(root,frozen=frozen))
    print(json.dumps([audit(root/mode,mode,frozen=frozen) for mode in CASES],indent=2))
