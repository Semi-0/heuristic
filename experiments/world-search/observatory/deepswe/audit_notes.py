"""Audit addressed notes using archived requests. No provider, evaluator or tool calls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import recording, document
from audit_finished import journal, matches_evidence
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from note_control import CASES, COMPOSE, DIRECT, GOAL, NOTE, message, observed, responses
from pilot import client, settings
from pilot_metrics import read

TEAM = ["left","right","tool","late"]


def verify(folder, case, package):
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    result = read(folder/"result.json")
    script = responses(case)
    require(script==read(folder/"replies.json"),"Changed fixture")
    peer = {"addressed":"tool","other":"late","revised":"tool"}.get(case)
    repeated = peer!="tool"
    revised = case=="revised"
    sources = [("goal",package.initial), ("architect",DIRECT if revised else COMPOSE)]
    if revised:
        sources.append(("left",COMPOSE))
    orders = events("order")
    require([(r["role"],r["source"]) for r in orders if r["source"] is not None]==sources
            and result["revisions"]==len(sources)-1, "Changed strategy")
    calls = events("model_request")
    roles = ["architect"]+["left"]*revised+["right","right","late"]+["tool"]*(2+repeated)
    require([r["role"] for r in calls]==roles and len(calls)==result["calls"]
            and len(orders)==len(calls)-1, "Unexpected calls")
    intents = events("intent")
    require([r["action"] for r in intents]==["revise"]*revised+["inspect","signal"]+
            ["inspect"]*(1+repeated)+["submit"], "Different actions")
    instructions = [r for r in events("effect") if r["instruction"]["op"]=="intent"]
    split, = [e["instruction"]["plan"] for e in events("effect") if e["instruction"]["op"]=="split"]
    advisors = ["architect"] if split.get("reconsider") is True else []
    for effect, action in zip(instructions,intents,strict=True):
        role = action["role"]
        require(role==effect["role"] and effect["instruction"].get("peers")==[x for x in TEAM if x!=role]+advisors
                and action["action"] in effect["instruction"]["choices"],"Changed audience")
    sent, = events("signal")
    signal, = [e for e in intents if e["action"]=="signal"]
    require(sent["role"]==signal["role"]=="right" and signal["after"]==sent["id"] and
            sent["name"]=="assist" and signal.get("note")==("turn-2" if peer else None),
            "Wrong sender or note")
    records = [("right","shell",["right"],observed("right","probe","value=6\n"))]
    if peer:
        records.append(("right","peer",["right",peer],message()))
    if repeated:
        records.append(("tool","shell",["tool"],observed("tool","probe","value=6\n")))
    records.append(("tool","shell",["tool"],observed("tool","commit-product","committed=42")))
    public = [dict(id=1,ms=0,source="session",kind="open")]
    current, history, seen, issued = {}, {}, set(), []
    active = guide = None
    remaining = 24
    for row in rows:
        kind,role = row["kind"],row["role"]
        require(row["after"]==history.get(role) and row["id"] not in seen, "Broken role history")
        history[role] = row["id"]
        seen.add(row["id"])
        if kind=="evidence":
            i = len(current)
            key = "turn-"+str(i+1)
            require(i<len(records) and (role,row["category"],row["readers"])==records[i][:3]
                    and row["ref"]==key, "Different evidence scope")
            current[key] = records[i]
        if kind=="signal":
            require(len(current)==1+bool(peer) and (not peer or sent["after"]==events("evidence")[1]["id"]),
                    "Signal before archive")
            public.append(dict(id=2,source="right",kind="signal-assist"))
        if kind=="order":
            d = row["decision"]
            active = row["source"] or active
            require(not issued and d["status"]=="scheduled" and not d.get("trials") and
                    row.get("library_sha256")== (sha256(package.library.encode()).hexdigest()
                                                 if row["source"] else None), "Different order")
            timeline = d["observations"]["timeline"]
            if len(public)==2 and len(timeline)==2:
                public[1].setdefault("ms",timeline[1]["ms"])
            require(public==timeline==row["observations"]["timeline"] and
                    d["observations"]["refutations"]==0,"Private note on board or false conflict")
            issued = [g["request"] for g in d["issued"]]
            remaining -= len(issued)
            require(remaining==d["remaining"] and d["observations"]["capacity"]==4,"Different charge")
        if kind=="model_request":
            require(issued and row["lease"]==issued.pop(0), "Request without its grant")
            request = row
            messages = read(folder/(row["id"]+".json"))
            data = json.loads(messages[2]["content"])
            header = data.get("board",data)
            if role=="architect":
                guide = header["guide"]
                require('1024 UTF-8 bytes' in guide and messages[0]["content"].startswith(package.author+"\n\n"),
                        "Missing author guide")
            require(messages[1]["content"]==GOAL and header["guide"]==guide and
                    header["experiment"]["events"]==public and data.get("active",data.get("policy"))==active
                    and header["allocation"]["issued"]==[g["role"] for g in d["issued"]] and
                    header["allocation"]["idle_after"]==d["idle"],"Wrong plan or grant")
            allowed = {k:v[3] for k,v in current.items() if role in v[2]}
            require(all(m["role"]=="user" for m in messages[3:]) and
                    matches_evidence(messages[3:],allowed)
                    and not any(NOTE in m["content"] for m in messages[:3]), "Wrong delivered contents")
        if kind=="context":
            p = row["projection"]
            require(row["request"]==request["id"] and role==request["role"] and
                    row["lease"]==request["lease"] and p["ids"]==list(allowed)
                    and p["limit"]==131072 and p["reserve"]==12288,"Incorrect projected evidence")
    require(not issued and len(current)==len(records) and
            [r["receipt"]["id"] for r in events("archive")]==list(current) and
            [r["request"] for r in events("context")]==[r["id"] for r in calls], "Incomplete context")
    outputs = events("output")
    for out,(sender,_,_,value) in zip(outputs,[r for r in records if r[1]=="shell"],strict=True):
        require(out["role"]==sender and out["exit"]==0 and sha256(value["stdout"].encode()).hexdigest()
                ==out["stdout_hash"] and current[out["ref"]][3]==value, "Different probe or result")
    checked, = events("checked")
    promoted, = events("promoted")
    proof, = events("verified")
    retired, = events("retired")
    late, = [r for r in calls if r["role"]=="late"]
    worker = next(r for r in calls if r["role"]=="tool")
    require(worker["lease"][0]==late["lease"][0] and retired["lease"]==late["lease"]
            and retired["request"]==late["id"] and proof["seconds"]<retired["seconds"]<=result["wall"]
            and proof["proof"]=={"status":"verified","premise-count":3,"cancel":[late["lease"]]},
            "Unmatched cancellation")
    patch = (folder/"model.patch").read_bytes()
    require(checked["passed"] and checked["role"]==promoted["role"]=="tool"
            and checked["digest"]==promoted["digest"]==result["patch"]==sha256(patch).hexdigest()
            and result["product"]==42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and result["support"]==3 and proof["remaining"]==remaining
            and checked["seconds"]<promoted["seconds"]<proof["seconds"],"Invalid proof")
    return dict(calls=len(calls), revisions=result["revisions"], peer=peer, probes=len(outputs)-1,
                leases=len(journal_leases(folder)), orders=len(orders), first=calls[1]["seconds"],
                signal=sent["seconds"], solver=worker["seconds"], policy=sum(e["elapsed"] for e in orders),
                archive=events("archive")[1]["elapsed"] if peer else None,
                proof=proof["seconds"], wall=result["wall"])


def compare(root):
    package = client("ddb")
    require(settings(package)==read(root/"open.json")["settings"],"Different endpoint")
    data,arms,patches = {},[],set()
    for case,label in CASES.items():
        stats = verify(root/case, case, package)
        patches.add((root/case/"model.patch").read_bytes())
        arm = recording(root,case,stats,label=label)
        view = arm["events"]
        i, = [j for j,e in enumerate(view) if e.get("action")=="signal"]
        attached = [j for j,e in enumerate(view) if e.get("peerNote")]
        received = [e for e in view if e.get("signalActions")]
        require(len(received)==1+stats["probes"] and all(e["signalActions"]==[i] for e in received)
                and received[0]["granted"]==["late","tool"],"Signal not on next decision")
        if stats["peer"]:
            j, = attached
            uses = [k for k,e in enumerate(view) if j in e.get("evidence",[])]
            require(view[i].get("noteIndex")==j and
                    [view[k]["r"] for k in uses]==(["late"] if case=="other" else ["tool","tool"]),
                    "Different note delivery")
            stats.update(note=j+1, contexts=[k+1 for k in uses])
        else:
            require(not attached and "noteIndex" not in view[i],"Unexpected note")
        data[case] = dict(stats,action=i+1)
        arms.append(dict(pair=len(arms)+1,**arm))
    require(len(patches)==1,"Changed result")
    return data,document(arms)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    summary,html = compare(args.folder)
    if args.replay:
        args.replay.write_text(html)
    print(json.dumps(summary,indent=2))
