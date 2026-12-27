"""Render the verified offline first-command watch through the private Observatory."""
from pathlib import Path
import sys

from audit_direct_watch import audit
from check_direct import pilot, PROFILE, LIMIT, require
from supervision_replay import trace, annotate, records, snapshot, render, ms


def replay(prior, target):
    data = audit(prior, target)
    path = target/"session"
    agent = pilot.client("ddb", assembly=PROFILE)
    view = trace(path, scripts=(agent.initial,), scripted=True)
    journal = list(records(path/"events.jsonl"))
    events = annotate(journal, view["events"])
    for a,b in zip(events, snapshot(path), strict=True):
        require(all(a.get(k)==b.get(k) for k in ("k","r","t","supervision","drops","droppedBy")),
                "Different live projection")
    armed, applied = [e for e in events if e["k"]=="order" and not e["granted"]]
    require(armed["supervision"]["sample"]==data["sample"] and
            ms(data["hint"]) <= applied["t"] <= ms(data["arrived"]), "Changed order")
    armed["watch"] = "Review armed"
    applied["watch"] = "Hint recorded"
    meta = dict(grants=data["grants"], planner=ms(data["review"]-data["launched"]),
                timer=ms(data["timer"]-data["launched"]))
    arm = dict(view, pair=1, label="Replay · Silent command", supervised=meta, fixture=True,
               calls=0, used=0, outputLimit=LIMIT.output, wall=ms(data["wall"]),
               passed=True, proof=ms(data["proof"]))
    page = render([arm])
    for old,new in [
        ("'DDB to planner',time(s.planner),'Worker context '+time(s.worker)",
         "'Planner context',time(s.planner),'From command launch'"),
        ("'Standby grant',s.grant==null?'None':time(s.grant),s.trigger",
         "'Review timer',time(s.timer),'From command launch'"),
        ("Local repair with a scripted opening and first rejection. Flash sessions use live model calls for the first consultation and up to two turns per replacement.",
         "Saved Flash opening, scripted hint and worker. The fixture held the first command result until the hint."),
        ("   if(e.k==='direct')show('Opening assignment',t,'active',prior)",
         "   if(e.k==='direct'){show('Saved opening',t,'active',prior);decision=key}"),
        ("   if(e.k==='launched')show(who+' · Command started',t,'active',prior)",
         """   if(e.k==='launched'){
     show(who+' · Command started',t,'active',parents(prior,decision))
     decision=key
   }
   if(e.k==='output')show('Result delivered',t,'reported',parents(prior,decision))
   if(e.k==='context'&&e.r==='late')show('Result and hint received',t,'reported',prior)
   if(e.k==='context'&&e.r==='architect'&&e.t===REVIEW){
     show('Planner sees pending tool',t,'reported',prior)
   }""".replace("REVIEW",str(ms(data["review"])))),
        ("\n     const members=e.granted.map((r,n)=>{", """
     if(e.watch){
       show(e.watch,t,'active',decision)
       decision=key
     }
     const members=e.granted.map((r,n)=>{"""),
        ("show('Planner · '+description(e),t,'reported',prior)",
         "show('Planner · Hint sent',t,'reported',prior)"),
        (" if(!b)return", """ if(e.watch==='Review armed')
   panel.append(element('p','The first command is pending. The 60 s timer runs from the sample. The five-minute session limits the task deadline.'))
 if(e.k==='context'&&e.r==='late')
   panel.append(element('p','The worker received its command result and the planner’s hint to share partial evidence and the next check.'))
 if(!b)return""")]:
        require(page.count(old)==1, "Unexpected renderer hook "+old)
        page = page.replace(old,new)
    print(len(journal), "records",len(events),"projected events", meta)
    return page


if __name__ == "__main__":
    prior, target = map(Path,sys.argv[1:])
    (target/"replay.html").write_text(replay(prior,target))
