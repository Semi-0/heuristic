"""Verify isolated shell overlap, withdrawal, lease settlement and physical release offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from alongside_replay import recording, document
from audit_direct import selections
from audit_finished import journal, matches_evidence
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from pilot import client, settings
from pilot_metrics import read
from process_control import BASE, FAST, GOAL, HOME, STARTS, TEAM, script


def resources(rows):
    live,known,grants = {},{},{}
    closing = set()
    sizes = [(HOME,8),(HOME,4),("late",4),(HOME,8)]
    for e in rows:
        kind,role = e["kind"],e["role"]
        if kind=="created":
            require(role==HOME and not known,"Unexpected collector")
            known[role] = live[role] = e["container"]
        if kind=="release-requested":
            require(role in TEAM and role not in closing and live[role]==e["container"],
                    "Foreign or repeated retirement")
            closing.add(role)
        if kind=="removed":
            require(live=={HOME:e["container"]} and not closing,"Outstanding branch")
            live.clear()
        if kind not in ("opened","released","resize"):
            continue
        if kind=="opened":
            cid = e["containers"][role]
            require(role in TEAM and role not in known and cid not in known.values(),"Workspace reused")
            known[role] = live[role] = cid
            grants[role] = 1
        elif kind=="resize":
            require(sizes and role==sizes[0][0] and set(live)=={HOME,role},"Premature capacity")
            grants[role] = sizes.pop(0)[1]
        else:
            require(role in closing,"Release without request")
            closing.remove(role)
            del grants[role],live[role]
        require(e["containers"]==live and grants.keys()==live.keys()==e["grants"].keys() and
                sum(grants.values())<=8,"Changed physical allocation")
        for r,n in grants.items():
            g = e["grants"][r]
            require(g["units"]==n and g["cpu"]*4==n*g["period"] and g["period"]>0 and
                    (g["memory"],g["pids"],g["swap"])==(n<<30,n*32,0),"Wrong cgroup limits")
    require(not sizes and not live and len(known)==5 and all(re.fullmatch("[0-9a-f]{64}",c) for c in known.values())
            and [(r["role"],r["container"]) for r in rows if r["kind"]=="absence"]==list(known.items()),
            "Missing resource receipt")
    return set(known.values())


def verify(folder,case):
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    def at(kind):
        row, = events(kind)
        return row
    def roles(kind):
        return [r["role"] for r in events(kind)]
    history,seen = {},set()
    for row in rows:
        require(row["after"]==history.get(row["role"]) and row["id"] not in seen,"Broken event chain")
        history[row["role"]] = row["id"]
        seen.add(row["id"])
    identities = resources(rows)
    result = read(folder/"result.json")
    package = client("ddb")
    require(result["case"]==case and read(folder/"replies.json")==script(case)
            and read(folder/"settings.json")==settings(package) and at("clean")["base"]==BASE and
            result["image"]=="sha256:12b4433edbd403cd190cecb6c2fd19c8615b9a103df5f4efceb0fdbfa50eb489",
            "Wrong control")
    names = list(STARTS[case])
    peers = names[:-1]
    require(roles("opened")==roles("released")==roles("release-requested")==list(TEAM) and
            roles("launched")==at("direct")["workers"]==names and at("direct")["role"]=="architect" and
            roles("arrived")==["late",*peers] and roles("withdraw")==peers and
            roles("intent")==roles("checked")==roles("evidence")==roles("output")==["late"] and
            at("intent")["action"]=="submit" and at("evidence")["readers"]==["late"] and
            at("output")["ref"]==at("evidence")["ref"]=="turn-1","Changed team or delivery")
    selections(events,names)
    require([(r["role"],r["instruction"]["readers"]) for r in events("effect")
                 if r["instruction"]["op"]=="shell"]==[(r,[r]) for r in names],"Wrong tool tickets")
    calls,orders = events("model_request"),events("order")
    require(roles("model_request")==roles("model_reply")==["architect","late"] and
            [r["source"] for r in orders]==[package.initial,None] and
            result["calls"]==2 and len(journal_leases(folder))==8,"Different strategy")
    for n,(call,order,response,context) in enumerate(zip(calls,orders,events("model_reply"),
                                                          events("context"),strict=True)):
        role,d = call["role"],order["decision"]
        require(d["status"]=="scheduled" and d["remaining"]==23-n and d["idle"]==3 and
                d["issued"]==[dict(role=role,request=call["lease"])] and call["lease"][1]==role and
                response["request"]==context["request"]==call["id"] and
                response["lease"]==context["lease"]==call["lease"] and
                context["projection"]["ids"]==["turn-1"]*n,"Changed grant or evidence")
        m = read(folder/(call["id"]+".json"))
        packet = json.loads(m[2]["content"])
        header = packet.get("board",packet)
        require(m[1]["content"]==GOAL and header["allocation"]["issued"]==[role] and
                header["allocation"]["capacity"]==4 and len(m)==3+n and
                packet.get("active",packet.get("policy"))==package.initial,"Changed input")
        if n:
            require(matches_evidence(m[3:],{"turn-1":dict(worker="late",command=FAST,exit=0,
                    stdout="committed=42",stderr="")}),"Missing product feedback")
    sample,checked = at("process-sample"),at("checked")
    readings = sample["samples"]
    require(list(readings)==names and sample["check"]==checked["id"] and checked["passed"] and
            readings["late"][2:]==["42"] and all(readings[r][1:]==["independent","sleep","sleep 120"]
            for r in peers),"Unconfirmed concurrent jobs")
    first = events("launched")[0]["seconds"]
    latest = max(int(v[0]) for v in readings.values())
    done = int(readings["late"][1])
    origin = result["origin"]
    require(all(int(readings[e["role"]][0])/1e9-origin>=e["seconds"] for e in events("launched"))
            and latest<done and done/1e9-origin<=events("arrived")[0]["seconds"]<=at("output")["seconds"]
            <calls[1]["seconds"]<checked["seconds"]<=sample["start"]/1e9-origin
            <sample["end"]/1e9-origin<=sample["seconds"],"Tool overlap or timing not demonstrated")
    requested,released = events("release-requested"),events("released")
    require([e["busy"] for e in requested]==[r in peers for r in TEAM] and
            [e["exit"] for e in events("arrived")]==[0]+[137]*len(peers) and
            sample["seconds"]<requested[0]["seconds"] and
            all(a["seconds"]<b["seconds"] for a,b in zip(requested,released)),"Changed retirement")
    for r in peers:
        times = [next(e["seconds"] for e in events(k) if e["role"]==r)
                 for k in ("withdraw","release-requested","arrived","released")]
        require(sample["seconds"]<times[0] and times==sorted(times),"Early or late receipt")
    promoted,proof = at("promoted"),at("verified")
    patch = (folder/"model.patch").read_bytes()
    require(promoted["role"]=="late" and checked["head"]==promoted["head"] and
            result["patch"]==checked["digest"]==promoted["digest"]==sha256(patch).hexdigest() and
            patch.endswith(b"@@ -0,0 +1 @@\n+42\n") and b"decoy" not in patch and
            proof["proof"]=={"status":"verified","premise-count":3,"cancel":[]} and
            proof["remaining"]==22 and released[-1]["seconds"]<promoted["seconds"]<proof["seconds"]
            <at("removed")["seconds"]<=result["wall"]<=events("absence")[0]["seconds"]
            <=events("absence")[-1]["seconds"]<=result["elapsed"],"Invalid transfer or wall")
    reply = events("model_reply")[0]["seconds"]
    stats = dict(calls=2,commands=len(names),withdrawn=len(peers),author=reply,first=first,
                 after_reply=first-reply,choices=sum(r["elapsed"] for r in events("receipt") if r["op"]=="opening"),
                 overlap=(done-latest)/1e9 if peers else None,
                 output=at("output")["seconds"],feedback=calls[1]["seconds"]-at("output")["seconds"],
                 checked=checked["seconds"],probe=(sample["end"]-sample["start"])/1e9,
                 release=released[-2]["seconds"]-requested[0]["seconds"],
                 policy=sum(r["elapsed"] for r in orders),proof=proof["seconds"],wall=result["wall"],
                 absence=result["elapsed"])
    return stats,identities


def compare(root):
    data,arms,used = {},[],set()
    for case in STARTS:
        stats,ids = verify(root/case,case)
        require(used.isdisjoint(ids),"Reused container")
        used.update(ids)
        title = "One isolated command" if case=="one" else "Four isolated commands"
        arm = recording(root,case,stats,label=title)
        view = arm["events"]
        for i,row in enumerate(view):
            if row["k"]=="released" and "withdrawal" in row:
                chain = [view[row[k]] for k in ("withdrawal","closeStart","discard")]
                require([e["k"] for e in chain]==["withdraw","closing","discard"] and
                        all(e["r"]==row["r"] for e in chain) and chain[-1]["exit"]==137 and
                        chain[-1]["closeStart"]==row["closeStart"] and
                        chain[1]["withdrawal"]==row["withdrawal"],"Broken release links")
        stats["releases"] = [i+1 for i,e in enumerate(view) if e["k"]=="released"]
        require(len(stats["releases"])==4 and sum(e["k"]=="discard" for e in view)==stats["withdrawn"],
                "Missing links")
        data[case] = stats
        arms.append(dict(pair=len(arms)+1,**arm))
    require((root/"one/model.patch").read_bytes()==(root/"four/model.patch").read_bytes(),"Different patches")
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
