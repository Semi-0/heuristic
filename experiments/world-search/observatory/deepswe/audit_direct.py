"""Verify direct and policy openings from local scripted receipts, without executing tools."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import recording, document
from audit_finished import journal, matches_evidence
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from direct_control import CASES, DIRECT, GOAL, NOTES, REVISED, WORK, script
from pilot import client, settings
from pilot_metrics import read

TEAM = ["left","right","tool","late"]


def selections(events,names,correct=False):
    choices = [r for r in events("effect") if r["instruction"]["op"]=="opening"]
    selected = [r for r in events("receipt") if r["op"]=="opening"]
    expected = [[]]*correct+[names]
    for effect,receipt,value in zip(choices,selected,expected,strict=True):
        instruction = effect["instruction"]
        keys = instruction["codes"]
        require(effect["role"]==receipt["role"]=="architect" and
                instruction==dict(type="selection",op="opening",choices=TEAM+["architect"],codes=keys) and
                isinstance(keys,str) and len(TEAM)<len(keys)==len(set(keys)) and
                receipt["ticket"]==effect["ticket"] and
                receipt["value"]=="".join(keys[instruction["choices"].index(name)] for name in value),
                "Different opening")
    return selected


def opening(events,names,correct):
    selected = selections(events,names,correct)
    tools = [r for r in events("effect") if r["instruction"]["op"]=="shell"]
    launches = events("launched")
    actors = names or ["left"]
    if events("backjump"):
        actors = actors+["right"]
    for role,tool,launch in zip(actors,tools,launches,strict=True):
        require(tool["role"]==launch["role"]==role and tool["id"]==launch["after"] and
                tool["instruction"]==dict(type="exit",op="shell",readers=[role]),
                "Unexpected tool or scope")
    author = [r for r in events("model_reply") if r["role"]=="architect"][-1]
    require(author["seconds"]<selected[-1]["seconds"]<tools[0]["seconds"],"Premature opening")
    require([(r["role"],r["workers"]) for r in events("direct")]==
            ([("architect",names)] if names else []),"Different team")
    if names:
        require(author["seconds"]<events("direct")[0]["seconds"]<launches[0]["seconds"] and
                launches[len(names)-1]["seconds"]<events("arrived")[0]["seconds"] and
                events("arrived")[0]["role"]==names[-1],"Did not launch together")
    losers = names[:-1]
    require([r["role"] for r in events("withdraw")]==losers and
            [r["role"] for r in events("release-requested")]==losers and
            sorted(r["role"] for r in events("released"))==sorted(TEAM) and
            sorted(r["role"] for r in events("arrived"))==sorted(actors),"Lost or added tool")
    for role in losers:
        chain = [next(r for r in events(k) if r["role"]==role)
                 for k in ("withdraw","release-requested","arrived","released")]
        require(chain[1]["busy"] and events("checked")[-1]["seconds"]<chain[0]["seconds"] and
                all(x["seconds"]<y["seconds"] for x,y in zip(chain,chain[1:])), "Bad withdrawal")
    return launches[0]["seconds"]-author["seconds"]


def verify(folder,case,package,*,assignments=False):
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    result = read(folder/"result.json")
    require(read(folder/"replies.json")==script(case,assignments=assignments),"Changed fixture")
    notes = NOTES[case] if assignments else {}
    require(all(row.get("assigned",[])==list(notes) for row in events("direct")),"Changed recipients")
    correct,recover,source = case=="correct",case=="recover",case=="source"
    names = WORK.get(case,[])
    winner = "right" if recover else (names or ["left"])[-1]
    roles = ["architect"]*(1+correct)+["left"]*(2*recover+source)+[winner]*(1+recover)
    calls,orders = events("model_request"),events("order")
    sources = [("goal",package.initial)]+[("architect",DIRECT)]*source+[
        ("architect","")]*correct+[("left",REVISED)]*recover
    require([(e["role"],e["source"]) for e in orders if e["source"] is not None]==sources and
            result["revisions"]==int(source or recover),"Different strategy")
    require([r["role"] for r in calls]==roles and len(calls)==result["calls"] and
            len(orders)==len(calls)+correct and
            [r["request"] for r in events("model_reply") if r["status"]=="accepted"]==
            [r["id"] for r in calls]==[r["request"] for r in events("context")],"Different calls")
    require([r["action"] for r in events("intent")]==
            ["submit","revise"]*recover+["inspect"]*(source+recover)+["submit"],"Different actions")
    gap = opening(events,names,correct)
    public = [dict(id=1,ms=0,source="session",kind="open")]
    current,history,issued,seen = {},{},[],set()
    active = guide = None
    remaining = 24
    for row in rows:
        kind,role = row["kind"],row["role"]
        require(row["after"]==history.get(role) and row["id"] not in seen,"Broken role history")
        history[role] = row["id"]
        seen.add(row["id"])
        if kind=="evidence":
            index = 1+sum(owner is not None for owner,_ in current.values())
            owner = "left" if recover and index==1 else winner
            key = "turn-"+str(index)
            require(role==owner and row["ref"]==key and row["readers"]==[owner] and
                    row["category"]=="shell","Private tool scope changed")
            value = dict(worker=role,command="commit-product",exit=0,stderr="",
                         stdout="committed="+("35" if role!=winner else "42"))
            require(row.get("assignment",False) is (role in notes),"Changed assignment")
            if role in notes:
                value["unverified_assignment"] = notes[role]
            current[key] = (role,value)
        if kind=="backjump":
            failed = events("checked")[0]
            key = failed["digest"]
            require(role==failed["role"]=="left" and row["supports"]==1 and
                    key==row["digest"]!=result["patch"] and failed["seconds"]<row["seconds"],
                    "Changed refutation")
            current[key] = (None,"Public product check failed for patch "+key)
            public.append(dict(id=2,source="left",kind="refutation"))
        if kind=="order":
            d = row["decision"]
            active = row["source"] or active
            require(not issued and not d.get("trials") and
                    row.get("library_sha256")== (sha256(package.library.encode()).hexdigest()
                                                 if row["source"] else None),"Changed program")
            obs = d["observations"]
            if len(public)==2:
                public[1].setdefault("ms",obs["timeline"][1]["ms"])
            require(public==obs["timeline"]==row["observations"]["timeline"] and
                    obs["refutations"]==len(public)-1 and obs["capacity"]==4,"Different board")
            if row["source"]=="":
                require(d["status"]=="invalid" and d["error"]=="Invalid allocation source"
                        and not d.get("issued"),"Truncated program accepted")
            else:
                issued = [g["request"] for g in d["issued"]]
                require(d["status"]=="scheduled" and len(issued)==1 and d["idle"]==3,"Different grant")
            remaining -= len(issued)
            require(remaining==d["remaining"],"Different charge")
        if kind=="model_request":
            require(issued and row["lease"]==issued.pop(0) and role==row["lease"][1],"Invalid lease")
            request = row
            messages = read(folder/(row["id"]+".json"))
            for name,text in notes.items():
                require(sum(m["content"].count(text) for m in messages)==int(name==role),
                        "Unexpected private instruction in context")
            data = json.loads(messages[2]["content"])
            header = data.get("board",data)
            if role=="architect":
                guide = header["guide"]
                require(messages[0]["content"].startswith(package.author+"\n\n") and
                        "Use either response format" in messages[0]["content"] and
                        header["roster"]["authors"]==TEAM and
                        ("completion budget ran out" in data["diagnostic"])==(row!=calls[0]),
                        "Missing options or correction")
            require(messages[1]["content"]==GOAL and header["guide"]==guide and
                    header["experiment"]["events"]==public and data.get("active",data.get("policy"))==active
                    and header["allocation"]["issued"]==[role] and
                    header["allocation"]["idle_after"]==d["idle"],"Wrong plan or grant")
            allowed = {k:v for k,(owner,v) in current.items() if owner in (None,role)}
            require(matches_evidence(messages[3:],allowed),"Wrong private evidence")
        if kind=="context":
            p = row["projection"]
            require(row["request"]==request["id"] and role==request["role"] and
                    row["lease"]==request["lease"] and p["ids"]==list(allowed)
                    and p["limit"]==131072 and p["reserve"]==12288,"Incorrect projected evidence")
    keys = ["turn-1"]+["turn-2"]*recover
    require(not issued and [r["receipt"]["id"] for r in events("archive")]==list(current) and
            [r["ref"] for r in events("output")]==keys and len(current)==len(keys)+recover,
            "Missing or unexpected output")
    for out in events("output"):
        role,value = current[out["ref"]]
        require(out["role"]==role and out["exit"]==0 and
                sha256(value["stdout"].encode()).hexdigest()==out["stdout_hash"],"Different result")
    require([r["passed"] for r in events("checked")]==[False]*recover+[True] and
            len(events("backjump"))==int(recover),"Different recovery")
    proof = verify_product(folder,events,result,winner,remaining,[])
    return dict(calls=len(calls), revisions=result["revisions"], winner=winner, withdrawn=len(names[:-1]),
                leases=len(journal_leases(folder)), orders=len(orders), first=events("launched")[0]["seconds"],
                after_reply=gap, policy=sum(e["elapsed"] for e in orders),
                proof=proof["seconds"], wall=result["wall"])


def verify_product(folder,events,result,winner,remaining,cancelled):
    checked = events("checked")[-1]
    promoted, = events("promoted")
    proof, = events("verified")
    patch = (folder/"model.patch").read_bytes()
    require(checked["role"]==promoted["role"]==winner and
            checked["digest"]==promoted["digest"]==result["patch"]==sha256(patch).hexdigest()
            and result["product"]==42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and result["support"]==3 and proof["remaining"]==remaining and
            proof["proof"]=={"status":"verified","premise-count":3,"cancel":cancelled} and
            checked["seconds"]<promoted["seconds"]<proof["seconds"]<=result["wall"],"Invalid proof")
    return proof


def compare(root, *, assignments=False):
    package = client("ddb")
    require(settings(package)==read(root/"open.json")["settings"],"Different endpoint")
    data,arms,patches = {},[],set()
    samples = [("",case) for case in ("source","single","two","recover","correct","four")]
    if assignments:
        # The viewer opens the final recording by default.
        samples = [("plain","single"),("plain","source"),("plain","two"),("plain","correct"),
                   ("plain","recover"),("assigned","recover"),("plain","four"),("assigned","four")]
    for group,case in samples:
        assigned = group=="assigned"
        folder = root/group
        stats = verify(folder/case,case,package,assignments=assigned)
        patches.add(read(folder/case/"result.json")["patch"])
        label = CASES[case]+(" · Private instructions" if assigned else "")
        arm = recording(folder,case,stats,label=label)
        view = arm["events"]
        i = None
        if case in WORK:
            i, = [j for j,e in enumerate(view) if e["k"]=="direct"]
            starts = [j for j,e in enumerate(view) if e["k"]=="launched" and e.get("intent")==i]
            require(view[i]["workers"]==WORK[case]==[view[j]["r"] for j in starts] and
                    [e["launch"] for e in view if e["k"]=="withdraw"]==starts[:-1] and
                    next(e for e in view if e["k"]=="output")["launch"]==starts[-1],"Broken tool links")
            stats.update(opening=i+1,last_start=starts[-1]+1)
        if assignments:
            notes = NOTES[case] if assigned else {}
            carried = [j for j,e in enumerate(view) if "assignedBy" in e]
            require([view[j]["r"] for j in carried]==(["left" if case=="recover" else "late"]
                                                      if assigned else []),"Wrong result")
            delivered = [e["r"] for e in view if e["k"]=="context" and set(carried)&set(e["evidence"])]
            expected = ["left","left"] if case=="recover" else ["late"]
            require(delivered==(expected if assigned else []),"Wrong instruction delivery")
            require(all(view[j]["assignedBy"]==i and view[j]["readers"]==[view[j]["r"]]
                        for j in carried),"Wrong author or readers")
            stats.update(addressed=list(notes),included=delivered,records=[j+1 for j in carried])
        data[str(Path(group)/case)] = stats
        arms.append(dict(pair=len(arms)+1,**arm))
    require(len(patches)==1,"Changed result")
    html = document(arms)
    if assignments:
        require(all(text not in html for notes in NOTES.values() for text in notes.values()),
                "Private instruction in replay")
        for case in NOTES:
            a,b = (data[key+"/"+case] for key in ("assigned","plain"))
            require(all(a[k]==b[k] for k in ("calls","leases","orders","withdrawn","revisions","winner")),
                    "Changed work")
    return data,html


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--assignments",action="store_true")
    args = parser.parse_args()
    summary,html = compare(args.folder,assignments=args.assignments)
    if args.replay:
        args.replay.write_text(html)
    print(json.dumps(summary,indent=2))
