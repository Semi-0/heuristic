"""Scripted policy failures through OpenSession. No inference or external tasks."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import time

from audit_worker import History, ledger, load, patch_bytes, regression_notice
from generation_control import VARIABLE, Meter, goal, q, require, save, worker

BAD_WAKE = """(define primary
  (plan:run (plan:dispatch (data:vector "tool"))
    (network [rows board]
      (allocation:resample
        (allocation:offer (data:vector "missing") (data:vector "missing") 500)))))"""
LATE = """(define base (plan:team (data:vector "tool")))
(define ordinary (plan:map-offers (generation:for "tool" (plan:always 2048)) base))
(define choose (network [row b]
  (if (= (data:get row :reasoning) (data:get row :cap)) (data:get b :output-max) 768)))
(define primary (generation:after-cut "tool" choose ordinary))"""
ARMS = ("prune", "peer", "late")


def program(arm):
    primary = LATE if arm=="late" else BAD_WAKE
    if arm=="peer":
        primary = primary.replace('(data:vector "tool")', '(data:vector "tool" "right")')
    recipient = "late" if arm=="peer" else "tool"
    return primary+f"""
(define alternate
  (plan:brief (plan:always (data:record :recovered true)) (plan:team (data:vector "{recipient}"))))
(define plan (plan:rescue 0 primary alternate))"""


def script(i,arm,answer,*,gated=True):
    good = q.action("inspect+submit",command="blue")
    bad = q.action("inspect+submit",command="amber")
    # The transport matches only the delivered messages after the header.
    # No access to files, decisions or the answer key from the scripted worker.
    rejected = sha256(patch_bytes(q.CASES[i][2][0][0])).hexdigest()
    def after(value,action):
        return dict(cases=[dict(action,observed=value)]) if gated else action
    notice = regression_notice(rejected,"tool")
    result = dict(architect=[dict(text=program(arm))])
    if arm=="peer":
        result.update(tool=[bad],right=[dict(q.action("leave"),wait="late-started")],
                      late=[after(notice,good)])
    elif arm=="prune":
        warning = dict(worker="tool",error="Already rejected",digest=rejected,ref="turn-2")
        result.update(tool=[bad,after(notice,q.action("submit")),after(warning,good)])
    else:
        cut = dict(text="",truncated=True,completion=2048,reasoning=2048)
        result.update(tool=[cut,cut,good])
    return result


def dry(path,arm):
    path.mkdir(mode=0o700)
    m=q.dry_meter(VARIABLE)
    m.status=lambda:dict(active=0,held=0,closed=False,free=VARIABLE.tokens,used=0,calls=0)
    m.observe=lambda board:Meter.observe(m,board)
    result=q.solve(path,m,time.time()+180,0,arm,delay=0,participants=script,goal=goal,
                   choice=worker.choice,transport="agenda_transport.clj")
    save(path/"result.json",result)
    print(result,flush=True)
    require(result["verified"] and result["grants"]==4,"No evidence of successful recovery")


def audit(path,arm):
    history=History(path)
    events=list(history.events.values())
    def get(kind):
        return [r for r in events if r["kind"]==kind]
    result=load(path/"result.json")
    scoped = any("refutation" in r for r in get("archive"))
    require(load(path/"replies.json")==script(0,arm,None,gated=scoped) and result["verified"]
            and result["arm"]==arm and result["grants"]==4 and result["revisions"]==1,
            "Changed scripts or unexpected work")
    team=["tool","right"] if arm=="peer" else ["tool"]
    ledger(path,history,get,result,VARIABLE,program(arm),team)
    orders=get("order")
    idx,=[i for i,o in enumerate(orders) if o["decision"]["status"]=="invalid"]
    before,fault,alternate=[o["decision"] for o in orders[idx-1:idx+2]]
    require(before["rescue"]==fault["recoverable"]==alternate["reentry"]==0 and
            not fault.get("issued") and not fault.get("cancel") and not alternate["cancel"]
            and fault["remaining"]==before["remaining"]==alternate["remaining"]+1
            and alternate["observations"]["resume-at"]==0 and "rescue" not in alternate
            and all(o["source"] is None for o in orders[2:]), "Unexpected recovery boundary")
    lease,=alternate["issued"]
    recipient="late" if arm=="peer" else "tool"
    require(lease["role"]==recipient and alternate["brief"]=={"recovered":True},
            "Wrong alternate plan")
    for r in get("model_request"):
        header=json.loads(load(path/(r["id"]+".json"))[2]["content"])
        exp=header.get("experiment",{})
        if r["lease"]==lease["request"]:
            require(exp["reentry"]==0 and exp["brief"]==alternate["brief"]
                    and header["policy"]==program(arm), "Worker missing the decision")
        else:
            require("reentry" not in exp, "Recovery marker escaped its grant")
    checks=get("checked")
    proof,=get("verified")
    require(proof["proof"]["premise-count"]==3 and proof["proof"]["status"]=="verified"
            and checks[-1]["passed"] and checks[-1]["digest"]==result["patch"]
            and (path/"model.patch").read_bytes()==patch_bytes(q.CASES[0][2][1][0]),
            "Changed patch or unsupported proof")
    if arm=="late":
        require("Wake 2 is pending" in fault["error"] and len(checks)==1
                and len([e for e in get("evidence") if e.get("fault")=="cut-action"])==2
                and not get("backjump"),"Expected an evaluation failure after two cuts")
    else:
        jump,=get("backjump")
        require(len(checks)==2 and not checks[0]["passed"] and jump["supports"]==1 and
                jump["digest"]==checks[0]["digest"]!=result["patch"] and
                jump["seconds"]<orders[idx]["seconds"],"Refutation changed")
        key = jump["digest"]
        expected = regression_notice(key,jump["role"])
        recipients = []
        for ctx in get("context"):
            refs = ctx["projection"]["ids"]
            if key not in refs:
                continue
            recipients.append(ctx["role"])
            messages = load(path/(ctx["request"]+".json"))[3:]
            for ref,message in zip(refs,messages,strict=True):
                raw = history.memory.recall(ctx["role"],ref)
                require(message["content"]==raw,"Prompt differs from journal")
                if ref==key:
                    require((json.loads(raw)==expected if scoped else raw=="Regression failed for "+key)
                            and jump["seconds"]<=ctx["seconds"],"Unexpected refutation")
        require(recipients==(["tool","tool"] if arm=="prune" else ["late"]),"Wrong recipients")
        if arm=="prune":
            duplicate,=get("pruned")
            require(duplicate["digest"]==jump["digest"] and
                    orders[idx+1]["seconds"]<duplicate["seconds"]<checks[-1]["seconds"],
                    "Lost prior DDB evidence")
            if scoped:
                warning, = [r for r in get("evidence") if r.get("duplicate_of")==key]
                require(history.memory.entries[warning["ref"]]["needs"]==[key] and
                        get("context")[-1]["projection"]["ids"][-2:]==[key,warning["ref"]],
                        "Missing support for duplicate warning")
        else:
            peer,=[e for e in get("model_reply") if e["role"]=="right"]
            require(all(d["observations"]["roster"]["running"]==["right"] for d in (fault,alternate))
                    and peer["status"]=="accepted" and peer["seconds"]>orders[idx+1]["seconds"]
                    and (path/"late-started").is_file(), "Independent worker lost")
    return dict(wall=result["wall"],proof=proof["seconds"],rejected=orders[idx]["elapsed"],
                alternate=orders[idx+1]["elapsed"],backjumps=len(get("backjump")),pruned=len(get("pruned")))


def replay(root):
    from journal_replay import trace, document, ms
    arms=[]
    labels={"late":"Delayed decision", "prune":"Remembered refutation", "peer":"Independent work"}
    for n,name in enumerate(ARMS,1):
        path=root/name
        stats=audit(path,name)
        arm=trace(path,scripts=(program(name),),scripted=True)
        arms.append(dict(arm,pair=n,label=labels[name],fixture=True,passed=True,rescue=True,
                         calls=4,wall=ms(stats["wall"]),proof=ms(stats["proof"])))
        print(name,stats)
    return document(arms)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--replay",type=Path,help="Only audit the three existing controls and export HTML")
    opts=parser.parse_args()
    root=opts.folder.resolve()
    if opts.replay:
        opts.replay.write_text(replay(root))
    else:
        root.mkdir(mode=0o700)
        for arm in ARMS:
            dry(root/arm,arm)
            print(audit(root/arm,arm),flush=True)
