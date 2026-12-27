"""Verify worker signals and actual recipient contexts from local scripted receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import recording, document
from audit_direct import TEAM, verify_product
from audit_finished import journal, matches_evidence
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from pilot import client, settings
from pilot_metrics import read
from signal_control import CASES, GOAL, HANDOFF, HOLD, NOTE, observed, script


def evidence(case):
    def shell(role,probe=False):
        output = "value=6\n" if probe else "committed="+("35" if case=="recover" and role=="tool" else "42")
        return role,"shell",[role],observed(role,"probe" if probe else "commit-product",output)
    yield shell("left",True)
    if case=="after":
        yield shell("left")
    yield ("left","peer",["left","right" if case=="other" else "tool"],
           dict(worker="left",label="violet",unverified_message=NOTE))
    if case=="other":
        yield shell("tool",True)
    if case!="ignore":
        yield shell("tool")
    if case in ("ignore","recover"):
        yield shell("left")


def delivery(folder,rows,package,case):
    history,seen,issued = {},set(),[]
    records,archive = list(evidence(case)),{}
    timeline = [dict(id=1,ms=0,source="session",kind="open")]
    active = guide = None
    remaining,index = 24,0
    for row in rows:
        kind,role = row["kind"],row["role"]
        require(row["after"]==history.get(role) and row["id"] not in seen,"Broken role history")
        seen.add(row["id"])
        history[role] = row["id"]
        if kind=="evidence":
            index += 1
            key = "turn-"+str(index)
            sender,category,readers,value = records[index-1]
            require((role,row["category"],row["readers"],row["ref"])==(sender,category,readers,key),
                    "Unexpected evidence or reader")
            archive[key] = (readers,value)
        if kind=="output":
            readers,value = archive[row["ref"]]
            require([role]==readers and row["exit"]==0 and
                    sha256(value["stdout"].encode()).hexdigest()==row["stdout_hash"],"Different output")
        if kind=="signal":
            timeline.append(dict(id=2,source="left",kind="signal-violet"))
        if kind=="backjump":
            digest = row["digest"]
            archive[digest] = (TEAM,"Public product check failed for patch "+digest)
            timeline.append(dict(id=3,source="tool",kind="refutation"))
        if kind=="order":
            d = row["decision"]
            active = row["source"] or active
            obs = d["observations"]
            require(not issued and d["status"]=="scheduled" and not d.get("trials") and
                    row.get("library_sha256")== (sha256(package.library.encode()).hexdigest()
                                                 if row["source"] else None),"Changed program")
            for actual,entry in zip(obs["timeline"],timeline,strict=True):
                entry.setdefault("ms",actual["ms"])
            require(obs["timeline"]==row["observations"]["timeline"]==timeline and
                    obs["capacity"]==4 and obs["refutations"]==int(len(timeline)==3),
                    "Different public observations")
            issued = [g["request"] for g in d["issued"]]
            remaining -= len(issued)
            require(d["remaining"]==remaining and d["idle"]==4-len(issued),"Wrong charge")
        if kind=="model_request":
            require(issued and row["lease"]==issued.pop(0) and role==row["lease"][1],"No matching lease")
            request = row
            messages = read(folder/(row["id"]+".json"))
            data = json.loads(messages[2]["content"])
            header = data.get("board",data)
            if role=="architect":
                guide = header["guide"]
                require('signal' in guide and messages[0]["content"].startswith(package.author+"\n\n"),
                        "Missing author interface")
            require(messages[1]["content"]==GOAL and header["guide"]==guide and
                    header["experiment"]["events"]==timeline and data.get("active",data.get("policy"))==active
                    and header["allocation"]["issued"]==[role] and header["allocation"]["idle_after"]==3
                    and not any(NOTE in m["content"] for m in messages[:3]),"Changed worker context")
            allowed = {k:v for k,(readers,v) in archive.items() if role in readers}
            require(matches_evidence(messages[3:],allowed),"Missing or leaked evidence")
        if kind=="context":
            p = row["projection"]
            require(row["request"]==request["id"] and role==request["role"] and
                    row["lease"]==request["lease"] and p["ids"]==list(allowed)
                    and p["limit"]==131072 and p["reserve"]==12288,"Incorrect projected evidence")
    require(not issued and index==len(records) and
            [r["receipt"]["id"] for r in rows if r["kind"]=="archive"]==list(archive),
            "Incomplete delivery")
    return remaining


def verify(folder,case,package):
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    result = read(folder/"result.json")
    replies = script(case)
    require(read(folder/"replies.json")==replies,"Changed fixture")
    after,ignore,other = case=="after",case=="ignore",case=="other"
    revise,recover = case=="revise",case=="recover"
    winner = "left" if ignore or recover else "tool"
    cancelled = not after and winner=="tool"
    orders,calls,actions = events("order"),events("model_request"),events("intent")
    sources = [("goal",package.initial),("architect",replies["architect"][0]["text"])]+[("left",HANDOFF)]*revise
    require([(r["role"],r["source"]) for r in orders if r["source"] is not None]==sources
            and result["revisions"]==1+revise,"Unexpected revision")
    roles = ["architect","left","left"]+["left"]*after+["tool"]*((2+other)*(not ignore))+["left"]*(ignore or recover)
    require([r["role"] for r in calls]==roles and len(calls)==result["calls"] and
            [r["request"] for r in events("model_reply") if r["status"]=="accepted"]==
            [r["id"] for r in calls]==[r["request"] for r in events("context")],"Different assignments")
    expected = ["inspect","inspect+revise" if revise else "inspect"]+["signal"]*after
    expected += ["inspect"]*((1+other)*(not ignore))+["submit"]*(1+recover)
    require([r["action"] for r in actions]==expected,"Different actions")
    sent, = events("signal")
    signal, = [e for e in actions if e["action"]=="signal" or "attached" in e]
    note, = [r for r in events("evidence") if r["category"]=="peer"]
    require(sent["role"]==signal["role"]==note["role"]=="left" and signal["after"]==sent["id"] and
            sent["after"]==note["id"] and sent["name"]=="violet" and signal["note"]==note["ref"]
            and signal.get("attached",False) is not after,"Signal or note mismatch")
    instructions = [r for r in events("effect") if r["instruction"]["op"]=="intent"]
    receipts = [r for r in events("receipt") if r["op"]=="intent"]
    for effect,action,receipt in zip(instructions,actions,receipts,strict=True):
        role,task = action["role"],effect["instruction"]
        code = task["reports"][action["action"]] if action.get("attached") else action["action"]
        require(role==effect["role"]==receipt["role"] and task["peers"]==[x for x in TEAM if x!=role]
                and code in task["choices"] and receipt["value"]==code and receipt["ticket"]==effect["ticket"],
                "Unexpected action routing")
    remaining = delivery(folder,rows,package,case)
    launches = events("launched")
    require([r["role"] for r in launches]==["left","left"]+["tool"]*((1+other)*(not ignore))
            and sorted(r["role"] for r in launches)==sorted(r["role"] for r in events("arrived"))
            and sorted(r["role"] for r in events("released"))==sorted(TEAM)
            and [r["role"] for r in events("withdraw")]==["left"]*cancelled
            and [r["role"] for r in events("release-requested")]==["left"]*cancelled,"Wrong tool counts")
    for effect,launch in zip([r for r in events("effect") if r["instruction"]["op"]=="shell"],launches,strict=True):
        require(effect["id"]==launch["after"] and
                effect["instruction"]==dict(op="shell",type="exit",readers=[launch["role"]]),"Tool scope")
    checked = events("checked")
    require([r["passed"] for r in checked]==[False]*recover+[True] and
            len(events("backjump"))==int(recover) and not events("pruned"),"Changed recovery")
    proof = verify_product(folder,events,result,winner,remaining,[])
    start = launches[1]["seconds"]
    settled = [e for e in events("arrived") if e["role"]=="left"][1]["seconds"]
    request = next((r["seconds"] for r in calls if r["role"]=="tool"),None)
    if after:
        require(start+HOLD<=settled<sent["seconds"]<request,"Missing wait")
    else:
        reaction = orders[3]
        require(sent["seconds"]<start<reaction["seconds"]<settled and
                reaction["ready"]==TEAM[1:] and
                [g["role"] for g in reaction["decision"]["issued"]]==["tool"]*(not ignore),
                "Incorrect reaction to pending work")
    if cancelled:
        require(start<request<checked[0]["seconds"]<events("withdraw")[0]["seconds"]<
                events("release-requested")[0]["seconds"]<settled<start+HOLD and
                events("release-requested")[0]["busy"],"Left was not drained after verification")
    if recover:
        jump, = events("backjump")
        require(jump["role"]==checked[0]["role"]=="tool" and jump["supports"]==1 and
                jump["digest"]==checked[0]["digest"]!=result["patch"] and
                start<request<checked[0]["seconds"]<jump["seconds"]<settled<calls[-1]["seconds"]
                <checked[1]["seconds"],"Recovery did not preserve the independent command")
    return dict(calls=len(calls),revisions=result["revisions"],winner=winner,probes=1+int(other),
                leases=len(journal_leases(folder)),orders=len(orders),withdrawn=int(cancelled),
                start=start,signal=sent["seconds"],peer=request,settled=settled,
                backjump=events("backjump")[0]["seconds"] if recover else None,
                policy=sum(e["elapsed"] for e in orders),proof=proof["seconds"],wall=result["wall"])


def compare(root):
    package = client("ddb")
    require(settings(package)==read(root/"open.json")["settings"],"Different endpoint")
    data,arms,patches = {},[],set()
    for case,label in CASES.items():
        stats = verify(root/case,case,package)
        data[case] = stats
        patches.add(read(root/case/"result.json")["patch"])
        arm = recording(root,case,stats,label=label)
        view = arm["events"]
        i, = [j for j,e in enumerate(view) if "noteIndex" in e]
        j = view[i]["noteIndex"]
        require(view[j]["peerNote"] and view[i].get("attached",False) is (case!="after") and
                [e["k"] for e in view if e.get("intent")==i]==
                ["launched"]*(case!="after")+["order"]*(case=="revise") and
                all(e.get("signalActions")==[i] for e in view[i+1:] if e["k"]=="order"),
                "Broken report link")
        readers = [e["r"] for e in view if e["k"]=="context" and j in e["evidence"]]
        expected = {"other":[], "recover":["tool","tool","left"], "ignore":["left"]}
        require(readers==expected.get(case,["tool","tool"]),"Incorrect recipients")
        arms.append(dict(pair=len(arms)+1,**arm))
    html = document(arms)
    require(len(patches)==1 and "commit-product" not in html and NOTE not in html and
            json.dumps(NOTE)[1:-1] not in html,"Patch mismatch or leaked private evidence")
    return data,html


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--replay",type=Path)
    args = parser.parse_args()
    summary,html = compare(args.folder)
    if args.replay:
        args.replay.write_text(html)
    print(json.dumps(summary,indent=2))
