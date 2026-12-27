"""Private dispatch and receipt links for the existing supervision graph."""
from pathlib import Path
import sys

from audit_dispatch import audit
from dispatch_flash import prepare, PROFILE, LIMIT, require
from supervision_replay import trace, annotate, records, snapshot, render, ms


def replay(prior,target):
    data = audit(prior,target)
    path = target/"live"/PROFILE
    _,agent = prepare(prior)
    view = trace(path,scripts=(agent.initial,),scripted=True)
    journal = list(records(path/"events.jsonl"))
    events = annotate(journal,view["events"])
    for a,b in zip(events,snapshot(path),strict=True):
        require(all(a.get(k)==b.get(k) for k in ("k","r","t","supervision","drops","droppedBy")),
                "Different live projection")
    for t in data["turns"]:
        receipt, = [e for e in events if e["k"]==t["status"] and
                    e["r"]==t["role"] and e["t"]==ms(t["at"])]
        receipt["provider"] = dict(start=ms(t["start"]),end=ms(t["settled"]),
                                   tokens=t["prompt"]+t["completion"])
        ctx, = [e for e in events if e["k"]=="context" and
                e["r"]==t["role"] and e["t"]==ms(t["context"])]
        ctx["liveTurn"] = True
        if "acted" in t:
            action, = [e for e in events if e["k"]=="intent" and
                       e["r"]==t["role"] and e["t"]==ms(t["acted"])]
            action["liveTurn"] = True
            if "unavailable" in t:
                action["workerAction"] = True
    first = data["first"]
    entry, = [e for e in events if e["k"]=="evidence" and e["t"]==ms(first["recorded"])
              and e["r"]=="architect" and e["readers"]==["architect"]]
    require(entry.get("dispatchRecord") is True,"Missing projection for private dispatch")
    arm, = [e for e in events if e["k"]=="order" and
            e.get("supervision",{}).get("sample")==first["sampleMs"]]
    arm["startedWatch"]=True
    cost = data["provider"]
    meta = dict(grants=data["grants"],planner=ms(first["context"]-first["launched"]),
                timer=ms(first["timer"]-first["launched"]))
    card = dict(view,pair=1,label="Flash · Opening review",supervised=meta,fixture=False,
                calls=cost["calls"], used=cost["tokens"],outputLimit=LIMIT.output,
                wall=ms(cost["wall"]),passed=data["verified"],
                proof=ms(data["proof"]) if data["verified"] else None)
    page = render([card])
    for old,new in [
        ("'DDB to planner',time(s.planner),'Worker context '+time(s.worker)",
         "'Review context',time(s.planner),'From command launch'"),
        ("'Standby grant',s.grant==null?'None':time(s.grant),s.trigger",
         "'Review timer',time(s.timer),'From command launch'"),
        ("'Flash · Scripted start'", "'Flash · Saved opening'"),
        ("Local repair with a scripted opening and first rejection. Flash sessions use live model calls for the first consultation and up to two turns per replacement.",
         "Saved opening and a 150 s delay on its first result. Flash handles the first review and up to two turns per candidate. Later reviews yield."),
        ("   if(e.k==='direct')show('Opening assignment',t,'active',prior)",
         """   if(e.dispatchRecord)show('Dispatch recorded',t,'reported',prior)
   if(e.k==='direct'){show('Saved opening',t,'active',prior);decision=key}
   if(e.k==='context'&&e.evidence.some(i=>seen[i].dispatchRecord))
     show(e.liveTurn?'Flash recalls dispatch':'Scripted review context',t,'reported',parents(prior,...e.evidence.filter(i=>seen[i].dispatchRecord).map(i=>'sup-'+i)))
   if(e.k==='context'&&e.r!=='architect'&&e.evidence.some(i=>seen[i].r===e.r))
     show(who+' · Evidence received',t,'reported',prior)
   if(e.k==='model_reply'&&e.provider)show(who+' · Flash reply',t,'reported',prior)"""),
        ("show('Planner · '+description(e),t,'reported',prior)",
         """show(e.workerAction?'Worker action rejected':(e.liveTurn?'Planner · ':'Script · ')+description(e),
          t,e.action==='invalid'?'issue':'reported',prior)"""),
        ("   if(e.k==='launched')show(who+' · Command started',t,'active',prior)",
         """   if(e.k==='launched')show(who+' · Command started',t,'active',parents(prior,decision))
   if(e.k==='output')show(who+' · Result delivered',t,e.exit?'issue':'reported',prior)"""),
        ("\n     const members=e.granted.map((r,n)=>{", """
     if(e.startedWatch){
       show('Review armed',t,'active',parents(decision,last.get('late')))
       decision=key
     }
     const members=e.granted.map((r,n)=>{"""),
        (" if(!b)return", """ if(e.workerAction)
   panel.append(element('p','Flash proposed a worker-only action during review. It ran no command and changed no worker assignment.'))
 if(e.dispatchRecord)
   panel.append(element('p','Only the original planner can read this request. A request does not establish a tool result.'))
 if(e.startedWatch)
   panel.append(element('p','One command is pending. The 60 s review timer starts at the sample. The worker deadline includes elapsed tool time.'))
 if(!b)return""")]:
        require(page.count(old)==1, "Unexpected renderer hook "+old)
        page = page.replace(old,new)
    print(len(journal),"records",len(events),"projected events",meta)
    return page


if __name__=="__main__":
    prior,target=map(Path,sys.argv[1:])
    (target/"replay.html").write_text(replay(prior,target))
