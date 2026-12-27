"""Read the cut-feedback fixtures, provider bills and branch journals without inference."""
import argparse
import json
from pathlib import Path
from statistics import mean, median

from audit_worker import History, check_supply, load, require, trial
from cut_feedback import ANSWERS, ARMS, CASES, VARIABLE, goal, program, responses


def grants(path,arm,get,turns):
    caps=[]
    eligible=[]
    diagnostics=[e for e in get("evidence","tool") if e.get("fault")=="cut-action"]
    require(len(diagnostics)==sum(t["finish"]=="length" for t in turns),"Missed cut")
    grants=[e["decision"] for e in get("order") if e["decision"].get("issued")]
    require(len(grants)==len(turns)+1,"Extra assignment")
    pending=None
    for n,(request,context,order,turn) in enumerate(zip(
            get("model_request","tool"),get("context","tool"),grants[1:],turns,strict=True)):
        messages=load(path/(request["id"]+".json"))
        header=json.loads(messages[2]["content"])
        allowance=header["generation_budget"]
        facts=order["observations"]
        can_raise=pending is not None and pending["generation"]["reasoning"]==pending["generation"]["cap"]
        if can_raise:
            eligible.append(n+1)
        cap=4096 if arm=="responsive" and can_raise else 2048
        caps.append(cap)
        require(header["policy"]==program(arm) and header["worker"]=="tool" and
                header["experiment"]["events"]==facts["timeline"] and
                (allowance["min"],allowance["max"],allowance["this_turn"])==(256,4096,cap)
                and order["outputs"]==[dict(role="tool",tokens=cap)]
                and header["allocation"]["output_limits"]=={"tool":cap}
                and context["projection"]["reserve"]==cap and header["remaining"]==2-n,
                "Credit, header or counted reserve differs")
        if pending:
            event,=[e for e in facts["timeline"] if e["id"]==pending["observation"]]
            require(event["source"]=="tool" and event["kind"]=="cut-action" and
                    all(event[k]==v for k,v in pending["generation"].items()),"Policy missing the cost")
            ids=context["projection"]["ids"]
            require(pending["ref"] in ids and
                    json.loads(messages[3+ids.index(pending["ref"])]["content"])["generation"]
                    ==pending["generation"],"Worker missing diagnostic")
        pending=None
        if turn["finish"]=="length":
            pending=diagnostics.pop(0)
            require(turn["action"]=="invalid" and pending["readers"]==["tool"]
                    and pending["generation"]==dict(cap=cap,completion=turn["completion"],
                                                    reasoning=turn["reasoning"]),
                    "Bad cutoff evidence")
    return dict(caps=caps,opportunities=eligible,raised=caps.count(4096),
                cut=sum(t["finish"]=="length" for t in turns),
                combined=sum(t["action"] in ("share+submit","inspect+submit") for t in turns))


def control(path):
    history=History(path)
    def get(kind,role=None):
        return [r for r in history.events.values() if r["kind"]==kind and (role is None or r["role"]==role)]
    readings=grants(path,path.name,get,[dict(finish="length",action="invalid",completion=2048,reasoning=2048),
                                      dict(finish="stop",action="inspect"),dict(finish="stop",action="submit")])
    result=load(path/"result.json")
    require(result["verified"] and result["grants"]==4 and
            [e["operation"] for e in get("launched")]==[ANSWERS[0]] and
            [e["action"] for e in get("intent")]==["invalid","inspect","submit"] and
            get("verified")[0]["proof"]["premise-count"]==3,"Missing proof")
    return dict(readings,arm=path.name,wall=result["wall"])


def audit(root):
    terminal=load(root/"terminal.json")
    require(len(terminal)==len(CASES)==5,"Missing trials")
    charges,pairs={},[]
    for i,rec in enumerate(terminal):
        require(tuple(rec)==(ARMS if i%2==0 else ARMS[::-1]),"Incorrect trial order")
        pair={}
        for arm,result in rec.items():
            path=root/str(i+1)/arm
            stats,get=trial(path,i,arm,result,charges,limits=VARIABLE,plan=program(arm),
                            team=["tool"],goal=goal,replies=responses,cases=CASES,answers=ANSWERS)
            require(not list(path.glob("*.gate.json")) and len(get("model_request","architect"))==1
                    and stats["grants"]==stats["calls"]+1, "Unexpected peer, gate or grant")
            stats.update(grants(path,arm,get,stats["turns"]))
            stats["overhead"]=stats["wall"]-stats["model"]
            pair[arm]=stats
        pairs.append(pair)
    check_supply(root,charges,owners=10,limits=VARIABLE)
    matched=[p for p in pairs if all(s["verified"] for s in p.values())]
    totals={}
    for k in ARMS:
        totals[k]={key:sum(p[k][key] for p in pairs) for key in
                   ("verified","grants","calls","tokens","reasoning","cut","raised","feedback",
                    "combined","backjumps","wall","model","overhead","allocation","projection")}
        totals[k]["eligible"]=sum(len(p[k]["opportunities"]) for p in pairs)
    comparison={}
    if matched:
        for key in ("proof","wall","model","overhead","calls"):
            delta=[p["steady"][key]-p["responsive"][key] for p in matched]
            comparison[key]=dict(steady=mean(p["steady"][key] for p in matched),
                                 responsive=mean(p["responsive"][key] for p in matched),
                                 meanSaved=mean(delta),medianSaved=median(delta),rangeSaved=[min(delta),max(delta)],
                                 wins=sum(d>0 for d in delta))
    return dict(pairs=pairs,totals=totals,matched=len(matched),success=comparison)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder.resolve()),indent=2))
