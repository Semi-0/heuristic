"""Audit only stored scripted solves and build a private goal graph."""
import argparse
import json
from pathlib import Path

from audit_worker import History, ledger, load, patch_bytes, regression_notice
from journal_replay import document, ms, trace
from reconsider_control import ARMS, program, q, require, script, worker


def audit(path,arm,*,sampled=True):
    history = History(path)
    events = list(history.events.values())
    def get(kind):
        return [r for r in events if r["kind"]==kind]
    result = load(path/"result.json")
    event = arm=="event"
    require(load(path/"replies.json")==script(0,arm,None) and result["verified"]
            and result["arm"]==arm and result["grants"]==(4 if event else 5)
            and result["revisions"]==1, "Changed script, result or work")
    ledger(path,history,get,result,worker.LIMIT,program(arm),["right","tool"])
    orders = get("order")
    scheduled = orders[1:]
    require(len(scheduled)==(2 if event else 4) and all(
            e["decision"]["status"]=="scheduled" and not e["decision"]["cancel"]
            for e in orders), "Unexpected decision, withdrawal or rejection")
    initial = scheduled[0]["decision"]
    start = initial["observations"]["clock"]["elapsed-ms"]
    deadline = start+20000
    by_lease = {}
    for i,order in enumerate(scheduled):
        d = order["decision"]
        b = d["observations"]
        now = b["clock"]["elapsed-ms"]
        brief = d["brief"]
        final = i==len(scheduled)-1
        require(d["alarm"] and d.get("from-sample",False) is sampled
                and brief["jobs"]==(["independent","repair"] if final else ["test","independent"])
                and brief["owners"]==(["tool","late"] if final else ["right","tool"])
                and brief["due-ms"]==([start+120000,now+60000] if final else [deadline,start+120000])
                and d["wake-ms"]==min(brief["due-ms"])-now,
                "Changed assignment, due time or clock basis")
        if i:
            require(b["roster"]["running"]==["tool"] and b["refutations"]==1 and
                    any(e["source"]=="right" and e["kind"]=="refutation" for e in b["timeline"]),
                    "Missing failed check or lost independent worker")
        for issue in d["issued"]:
            by_lease[tuple(issue["request"])] = brief
    failed,passed = get("checked")
    jump, = get("backjump")
    proof, = get("verified")
    require(failed["role"]==jump["role"]=="right" and not failed["passed"]
            and failed["digest"]==jump["digest"]!=result["patch"] and jump["supports"]==1
            and passed["role"]=="late" and passed["passed"] and passed["digest"]==result["patch"]
            and proof["proof"]["premise-count"]==3 and proof["proof"]["status"]=="verified"
            and (path/"model.patch").read_bytes()==patch_bytes(q.CASES[0][2][1][0]),
            "Unexpected DDB support or patch")
    requests = get("model_request")
    require([e["role"] for e in requests]==["architect","right","tool"]+
            ([] if event else ["right"])+["late"],"Unexpected calls")
    for req in requests[1:]:
        messages = load(path/(req["id"]+".json"))
        header = json.loads(messages[2]["content"])
        require(header["worker"]==req["role"] and
                header["experiment"]["brief"]==by_lease[tuple(req["lease"])],"Wrong assignment")
    key = jump["digest"]
    context, = [e for e in get("context") if e["request"]==requests[-1]["id"]]
    require(context["projection"]["ids"]==[key] and len(messages)==4 and
            messages[3]["content"]==history.memory.recall("late",key) and
            json.loads(messages[3]["content"])==regression_notice(key,"right"),"Wrong feedback")
    issued = requests[-1]["seconds"]
    require(failed["seconds"]<jump["seconds"]<issued<context["seconds"]<passed["seconds"]<proof["seconds"]
            and (path/"late-started").is_file(), "Unexpected recovery order")
    settle, = [e for e in events if e["kind"] in ("ignored","model_reply")
               and e["request"]==requests[2]["id"]]
    require(settle["seconds"]>issued and len(get("released"))==4,"Independent lease or release")
    delay = None
    if event:
        require(not get("timer") and ms(issued)<deadline,"No early reassignment")
    else:
        timer, = get("timer")
        armed = scheduled[-2]["decision"]
        require(timer["delay"]==armed["wake-ms"] and timer["turn"]==armed["observations"]["turn"]
                and deadline<=ms(timer["seconds"])<=ms(issued),"Timer did not govern replacement")
        delay = ms(timer["seconds"])-deadline
    return dict(wall=result["wall"],proof=proof["seconds"],grants=result["grants"],
                firstDueMs=deadline,timerLagMs=delay,replacement=issued,
                afterJump=issued-jump["seconds"],orderSeconds=sum(e["elapsed"] for e in orders),
                independent=settle["kind"],patch=result["patch"])


def compare(root,*,before=False,replay=None):
    rows,arms = {},[]
    for pair,name in enumerate(ARMS,1):
        path = root/(("scoped-" if before else "")+name)
        row = rows[name] = audit(path,name,sampled=not before)
        if replay:
            arm = trace(path,scripts=(program(name),),scripted=True)
            label = "Review on rejection" if name=="event" else "Review at deadline"
            arms.append(dict(arm,pair=pair,label=label,reconsider=name,fixture=True,passed=True,
                             firstDue=row["firstDueMs"],timerLag=row["timerLagMs"],
                             calls=row["grants"],wall=ms(row["wall"]),proof=ms(row["proof"])))
    require(rows["event"]["patch"]==rows["deadline"]["patch"],"Unmatched repairs")
    if replay:
        replay.write_text(document(arms))
    return rows


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--before",action="store_true",help="Earlier control with post-decision alarms")
    parser.add_argument("--replay",type=Path)
    opts = parser.parse_args()
    print(json.dumps(compare(opts.folder.resolve(),before=opts.before,replay=opts.replay),indent=2))
