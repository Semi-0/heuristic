"""Reconcile both interrupted transports and the replacement, without effects."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from audit_meter import LIMITS, PROFILE, rows, require
from audit_race import budget
from audit_recovery import by_id, grants, interrupted, replacement

NAMES = ["first","acp","next"]
LIMIT = dict(vars(LIMITS),slots=2)


def receipts(root, name, wire, calls):
    records = rows(root/name,"meter.jsonl")
    require(records[0]["event"]=="open" and records[0]["limits"]==LIMIT, "Wrong limits")
    pending, states, held = set(), {}, {}
    used, closed, clock = 0, False, 0
    lost = name!="next"
    for i,e in enumerate(records):
        key, kind = e["id"], e["event"]
        require(i==e["seq"] and clock<=e["seconds"], "Meter chronology")
        clock = e["seconds"]
        if kind=="close":
            require(not closed and len(held)==int(lost), "Unexpected closure")
            closed = True
        elif i:
            w = wire[key]
            require(not closed or kind=="settle", "Dispatch after close")
            states.setdefault(key,[]).append(kind)
            if kind=="request":
                pending.add(key)
            elif kind=="count":
                require(all(w[k]==e[k] for k in ("digest","messages","tools")), "Digest drift")
            elif kind=="reserve":
                pending.remove(key)
                require(e["prompt"]==w["prompt"]==calls[key]["prompt"], "Prompt drift")
                held[key] = w["prompt"]+LIMIT["output"]
            elif kind=="settle":
                require(e["prompt"]==w["prompt"] and e["completion"]==calls[key]["completion"]==40
                        and e["finish"]==calls[key]["finish"]==
                        ("tool_calls" if name=="acp" and not used else "stop")
                        and e["cancelled"]==closed, "Incorrect provider charge")
                held.pop(key)
                used += w["prompt"]+40
        require(e["calls"]==len(states)<=LIMIT["calls"] and e["active"]==len(held)<=2
                and e["preparing"]==len(pending) and not e["unresolved"]
                and e["closed"]==(closed or kind=="cancel")
                and e["held"]==sum(held.values()) and e["used"]==used
                and e["free"]==LIMIT["tokens"]-e["held"]-used>=0, "Invalid meter balance")
    interrupted_id = None
    if lost:
        cancel,close,settle = records[-3:]
        interrupted_id = cancel["id"]
        require([e["event"] for e in records[-3:]]==["cancel","close","settle"]
                and settle["id"]==interrupted_id and settle["cancelled"]
                and close["held"]==wire[interrupted_id]["prompt"]+LIMIT["output"], "Early release")
    for key in wire:
        require(states[key]==["request","count","reserve"]+
                (["cancel"] if key==interrupted_id else [])+["settle"], "Dispatch drift")
    require(states.keys()==wire.keys() and closed and not pending and not held, "Incomplete session")
    return interrupted_id, records[-2] if lost else records[-1], records[-1]


def audit(root, patch):
    life = rows(root,"lifecycle.jsonl")
    require([e["kind"] for e in life]==["starting","exit","reaped","starting","sandbox","committed",
            "tool-feedback","released","exit","reaped","starting","backjump","released","exit",
            "reaped","settled","descendants","descendants","descendants","complete"] and
            all(0<a["seconds"]<b["seconds"] for a,b in zip(life,life[1:])), "Supervisor chronology")
    require(life[4]["limits"]==dict(cpu=200000,period=100000,memory=8<<30,swap=0,pids=256)
            and life[5]["size"]==215 and life[5]["digest"]==patch, "ACP limits or commit drift")
    wire = by_id(rows(root,"wire.jsonl"))
    with closing(sqlite3.connect((root/"store/supply.db").resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.row_factory = sqlite3.Row
        owners = by_id(list(db.execute("SELECT * FROM owners")))
        calls = by_id(list(db.execute("SELECT * FROM calls")))
        tools = list(db.execute("SELECT * FROM tools"))
        require([r[0] for r in db.execute("SELECT slots FROM provider")]==[2]
                and len(owners)==3 and all(r["detached"] for r in owners.values())
                and len(tools)==10 and len({t["cid"] for t in tools}|{life[4]["cid"]})==11
                and all(t["removed"] for t in tools) and len(wire)==9 and wire.keys()==calls.keys()
                and all(w["profile"]==PROFILE and calls[k]["cap"]==LIMIT["output"]
                        for k,w in wire.items()), "Shared store mismatch")
    report = {}
    seen = set()
    for i,(name,start,out,signal,n) in enumerate(zip(NAMES,[0,3,10],[1,8,13],[6,11,None],[3,2,4])):
        lost, acp = name!="next", name=="acp"
        exit_row, cleaned = life[out:out+2]
        require(life[start]["client"]==exit_row["client"]==cleaned["client"]==life[16+i]["client"]==name
                and exit_row["code"]==(73 if lost else 0) and cleaned["sandbox"]==acp and
                cleaned["workspaces"]==(0 if acp else 5), "Owner or cleanup drift")
        ids = [e["id"] for e in rows(root/name,"meter.jsonl") if e["event"]=="request"]
        token, = {calls[k]["owner"] for k in ids}
        local = {k:wire[k] for k in ids}
        require(len(ids)==len(local)==n and token in owners and token not in seen and
                all(w["tools"]==(73 if acp else 0) for w in local.values()), "Cross-owner requests")
        seen.add(token)
        uid, stop, end = receipts(root,name,local,calls)
        attempt = rows(root/name,"attempt.jsonl")
        require([e["action"] for e in attempt]==(["opened","overlap"] if lost else
                ["opened","session-closed","exit"]) and exit_row["balance"]==cleaned["balance"]==
                dict(calls=n,used=stop["used"],held=stop["held"],busy=int(lost))
                and all(attempt[-1]["balance"][k]==stop[k] for k in ("used","held","calls","active")),
                "Incorrect cutoff")
        result = dict(calls=n,used=end["used"],held_at_exit=stop["held"],
                      cleanup=cleaned["seconds"]-exit_row["seconds"])
        if lost:
            progress,released = life[signal:signal+2]
            require(progress["balance"]==exit_row["balance"] and
                    progress["outside"]==dict(limit=2,outside=1,unresolved=1)
                    and released["outside"]==dict(limit=2,outside=0,unresolved=0)
                    and released["balance"]==dict(calls=n,used=end["used"],held=0,busy=0),
                    "Release drift")
            result["drain"] = end["seconds"]-stop["seconds"]
        if acp:
            require([w["messages"] for w in local.values()]==[3,5] and ids[-1]==uid, "Wrong ACP calls")
        else:
            journal = rows(root/name,"events.jsonl")
            handles = set()
            for e in journal:
                if "containers" in e:
                    budget(e)
                    handles.update(e["containers"].values())
            require(len(handles)==5 and handles=={t["cid"] for t in tools if t["owner"]==token},
                    "Workspace identity mismatch")
            grants(root/name,journal,lost)
            if lost:
                interrupted(root/name,journal,local,uid)
            else:
                result.update(replacement(root/name,journal,local,patch))
                require(json.loads((root/name/"result.json").read_text())==dict(digest=patch,size=215,
                        result=dict(selection="tool",refused=[result["refuted"]],calls=4,revisions=1,
                                    remaining=2)) and life[15]["balance"]==exit_row["balance"],
                        "Wrong replacement proof")
        report[name] = result
    return dict(wall=life[-1]["seconds"],calls=len(wire),used=sum(v["used"] for v in report.values()),
                containers=11,cases=report)


def project(root):
    """Emit only supervisor checkpoints. Other journals have independent clocks."""
    owner = previous = None
    events = []
    for row in rows(root,"lifecycle.jsonl"):
        action = row["kind"]
        if action=="descendants":
            continue
        if action=="starting":
            previous,owner = owner,row["client"]
        event = dict(type="provider",seq=len(events),ms=round(row["seconds"]*1000),
                     action=action,client=owner)
        if "balance" in row:
            event["subject"] = previous if action in ("released","tool-feedback","backjump") else owner
            event["balance"] = {k:row["balance"][k] for k in ("calls","used","held","busy")}
        if action=="reaped":
            event["removed"] = row["workspaces"]+int(row["sandbox"])
        if action=="exit":
            event["interrupted"] = row["code"]==73
        if action=="starting":
            event["clientName"] = dict(first="DDB",acp="Autolith",next="Replacement DDB")[owner]
        events.append(event)
    events[0].update(title="Shared inference",mode="supervision",limit=LIMIT["slots"])
    return events


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("combined_audit",type=Path)
    parser.add_argument("--events",action="store_true")
    args = parser.parse_args()
    result = audit(args.root,json.loads(args.combined_audit.read_text())["patch"])
    if args.events:
        for record in project(args.root):
            print(json.dumps(record))
    else:
        print(json.dumps(result,indent=2))
