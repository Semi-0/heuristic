"""Reconcile local first-command, proposal and retirement receipts. Never call a provider."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import recording, document
from audit_direct import TEAM, selections, verify_product
from audit_finished import journal, matches_evidence
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from mixed_control import BAD, BOTH, CASES, GOAL, HOLD, NOTE, REVISED, SELF, replies
from pilot import client, settings
from pilot_metrics import read


def check_messages(folder,rows,package,case):
    """Only accepted programs become active. Only the owner sees the private receipt."""
    active,guide = package.initial,None
    private,history,issued = {},{},[]
    remaining = 24
    seen,pending = set(),set()
    for r in rows:
        k,role = r["kind"],r["role"]
        require(r["after"]==history.get(role) and r["id"] not in seen,"Broken role history")
        history[role] = r["id"]
        seen.add(r["id"])
        if k=="order":
            d = r["decision"]
            obs = d["observations"]
            require(not issued and not d.get("trials") and obs["capacity"]==4 and
                    obs["roster"]["ready"]==[name for name in r["ready"] if name not in pending] and
                    obs["refutations"]==0 and
                    r.get("library_sha256")== (sha256(package.library.encode()).hexdigest()
                                                 if r["source"] else None),"Changed program or board")
            if d["status"]=="invalid":
                require(not d.get("issued") and
                        ((r["source"]==BAD and d["error"]=="Invalid allocation offer") or
                         (r["source"]=="" and d["error"]=="Invalid allocation source")),
                        "Unexpected rejection")
            else:
                require(d["status"]=="scheduled" and r["source"] not in ("",BAD),"Bad decision")
                active = r["source"] or active
                issued = [g["request"] for g in d["issued"]]
                remaining -= len(issued)
            require(d["remaining"]==remaining,"Changed charge")
        elif k=="evidence":
            probe = role=="left" and case=="later"
            private_note = role=="left" and not probe
            require(r["category"]=="shell" and r["readers"]==[role] and role not in private and
                    r.get("assignment",False) is private_note,"Wrong tool scope")
            value = dict(worker=role,command="probe" if probe else "commit-product",exit=0,
                         stdout="value=6\n" if probe else "committed=42",stderr="")
            if private_note:
                value["unverified_assignment"] = NOTE
            if case=="invalid":
                value["opening_plan_rejected"] = True
            private[role] = {r["ref"]:value}
        elif k=="output":
            value = private[role][r["ref"]]
            require(r["stdout_hash"]==sha256(value["stdout"].encode()).hexdigest() and
                    r["exit"]==0,"Different private output")
        elif k=="model_request":
            require(issued and r["lease"]==issued.pop(0) and r["lease"][1]==role,"No matching lease")
            messages = read(folder/(r["id"]+".json"))
            data = json.loads(messages[2]["content"])
            header = data.get("board",data)
            if role=="architect":
                guide = header["guide"]
                require(messages[0]["content"].startswith(package.author+"\n\n") and
                        header["roster"]["authors"]==TEAM and
                        ("completion budget ran out" in data["diagnostic"])==(remaining<23),
                        "Different opening")
            allowed = private.get(role,{})
            require(messages[1]["content"]==GOAL and header["guide"]==guide and
                    header["allocation"]["issued"]==[role] and header["allocation"]["idle_after"]==d["idle"]
                    and data.get("active",data.get("policy"))==active and
                    all(NOTE not in m["content"] for m in messages[:3]) and
                    matches_evidence(messages[3:],allowed),
                    "Incorrect plan, resources or delivery")
            request = r
            pending.add(role)
        elif k in ("model_reply","retired"):
            pending.remove(role)
        elif k=="context":
            p = r["projection"]
            require(r["request"]==request["id"] and role==request["role"] and r["lease"]==request["lease"]
                    and p["ids"]==list(allowed) and p["limit"]==131072 and p["reserve"]==12288,
                    "Incorrect evidence projection")
    require(not issued and not pending,"Unused or unsettled grant")
    return remaining


def verify(folder,case,package):
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    result = read(folder/"result.json")
    require(read(folder/"replies.json")==replies(case),"Changed script")
    later,together,busy = case=="later",case=="together",case=="busy"
    cut,invalid = case=="cut",case=="invalid"
    probe = together or later
    winner = "right" if probe else "left"
    direct, = events("direct")
    require(direct["workers"]==["left"] and direct.get("assigned",[])==([] if probe else ["left"]) and
            direct.get("proposal",False) is not later,"Wrong opening")
    selected = selections(events,["left"]+["architect"]*(not later),cut)
    require([list(dict(r["pending"])) for r in selected]==
            [["order"]]*cut+[["left"]+["order"]*(not later)],"Different destinations")
    orders,calls = events("order"),events("model_request")
    plan = REVISED if probe else BAD if invalid else BOTH if busy else SELF
    sources = [("goal",package.initial)]+[("architect","")]*cut+[("left" if later else "architect",plan)]
    require([(r["role"],r["source"]) for r in orders if r["source"] is not None]==sources
            and result["revisions"]==int(not invalid),"Unrequested strategy change")
    grants = [["architect"]]+[[],["architect"]]*cut+[["left"]]*later
    grants += [["right"] if probe or busy else [],[winner]]
    require([[g["role"] for g in r["decision"].get("issued",[])] for r in orders]==grants and
            [r["role"] for r in calls]==[role for group in grants for role in group] and
            result["calls"]==len(calls) and [r["request"] for r in events("context")]==[r["id"] for r in calls]
            and [(r["request"],r["status"]) for r in events("model_reply")]==
            [(r["id"],"accepted") for r in calls if not (busy and r["role"]=="right")],"Wrong grant")
    remaining = check_messages(folder,rows,package,case)
    launches,arrivals = events("launched"),events("arrived")
    expected = ["left"]+["right"]*probe
    require([r["role"] for r in launches]==expected and
            [r["role"] for r in arrivals]==(expected[::-1] if together else expected)
            and sorted(r["role"] for r in events("released"))==sorted(TEAM),"Missing work or cleanup")
    for effect,launch in zip([r for r in events("effect") if r["instruction"]["op"]=="shell"],launches,strict=True):
        require(effect["id"]==launch["after"] and
                effect["instruction"]==dict(op="shell",type="exit",readers=[launch["role"]]),"Tool scope")
    refs = ["turn-"+str(i+1) for i in range(1+later)]
    require([r["ref"] for r in events("evidence")]==[r["ref"] for r in events("output")]==refs and
            [r["receipt"]["id"] for r in events("archive")]==refs and
            [r["role"] for r in events("output")]==["left"]*later+[winner] and
            [r["action"] for r in events("intent")]==["revise"]*later+["inspect"]*probe+["submit"]
            and not events("backjump"),"Different path")
    checked, = events("checked")
    require(checked["passed"] is True,"Check failed")
    proof = verify_product(folder,events,result,winner,remaining,[calls[1]["lease"]]*busy)
    author = events("model_reply")[int(cut)]
    launch = launches[0]["seconds"]
    arrived = arrivals[-1 if together else 0]["seconds"]
    require(author["seconds"]<direct["seconds"]<selected[-1]["seconds"]<launch and
            [r["role"] for r in events("withdraw")]==["left"]*together+["inference"]*busy and
            [r["role"] for r in events("release-requested")]==["left"]*together and
            [(r["request"],r["lease"]) for r in events("retired")]==[(calls[1]["id"],calls[1]["lease"])]*busy,
            "Unexpected withdrawal")
    if later:
        require(launch+HOLD<=arrived<calls[1]["seconds"]<orders[-2]["seconds"]<calls[2]["seconds"],
                "Missing deferred delivery")
    else:
        require(launch<orders[-2]["seconds"]<arrived and orders[-2]["ready"]==TEAM[1:],
                "Busy opener offered again")
        if together or busy:
            require(orders[-2]["seconds"]<calls[1]["seconds"]<arrived and
                    checked["seconds"]<events("withdraw")[0]["seconds"]<proof["seconds"],"No overlap")
        if together:
            require(events("withdraw")[0]["seconds"]<events("release-requested")[0]["seconds"]<
                    arrived<launch+HOLD and events("release-requested")[0]["busy"],"Tool not drained")
        elif busy:
            require(arrived<calls[-1]["seconds"]<proof["seconds"]<events("retired")[0]["seconds"]
                    <=result["wall"],"Outstanding inference not retired")
        else:
            require(arrived<calls[-1]["seconds"],"Premature worker")
    return dict(calls=len(calls),orders=len(orders),leases=len(journal_leases(folder)),
                revisions=result["revisions"],winner=winner,withdrawn=len(events("withdraw")),
                first=launch,after_reply=launch-author["seconds"],arrived=arrived,
                right=next((r["seconds"] for r in calls if r["role"]=="right"),None),
                checked=checked["seconds"],policy=sum(r["elapsed"] for r in orders),
                proof=proof["seconds"],wall=result["wall"])


def compare(root):
    package = client("ddb")
    require(settings(package)==read(root/"open.json")["settings"],"Different endpoint")
    data,arms,patches = {},[],set()
    for case in ("later","together","invalid","same","cut","busy"):
        stats = verify(root/case,case,package)
        data[case] = stats
        patches.add(read(root/case/"result.json")["patch"])
        arm = recording(root,case,stats,label=CASES[case])
        view = arm["events"]
        direct, = [i for i,r in enumerate(view) if r["k"]=="direct"]
        launch = next(i for i,r in enumerate(view) if r["k"]=="launched")
        request = next(i for i,r in enumerate(view) if r["k"]=="request" and i>launch)
        require([r["k"] for r in view if r.get("intent")==direct]==
                ["launched"]+["order"]*(case!="later") and
                [r["pendingTools"] for r in view if "pendingTools" in r]==
                [[launch]]*(2*(case=="together")+(case=="busy")) and
                [r["pendingModels"] for r in view if "pendingModels" in r]==[[request]]*(case=="busy"),
                "Broken overlap link")
        arms.append(dict(pair=len(arms)+1,**arm))
    html = document(arms)
    require(len(patches)==1 and NOTE not in html and "commit-product" not in html and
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
