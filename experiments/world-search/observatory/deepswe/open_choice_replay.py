"""Private graph of a live opening, with separate evidence for scripted work."""
from pathlib import Path
import sys

from audit_open_choice import audit
from choose_opening import ARM, LIMIT, client, require
from supervision_replay import trace, annotate, records, snapshot, render, ms


def replay(root):
    data = audit(root)
    path = root / ARM
    view = trace(path,scripts=(client().initial,),scripted=True)
    journal = list(records(path/"events.jsonl"))
    events = annotate(journal, view["events"])
    for a,b in zip(events, snapshot(path), strict=True):
        require(all(a.get(k)==b.get(k) for k in ("k","r","t","supervision","drops","droppedBy")),
                "Different live projection")
    for t in data["turns"]:
        receipt, = [e for e in events if e["k"]==t["terminal"] and e["r"]=="architect"
                    and e["t"]==ms(t["at"])]
        receipt["provider"] = dict(start=ms(t["start"]),end=ms(t["settled"]),
                                   tokens=t["prompt"]+t["completion"])
    for e, item in zip((e for e in events if e["k"]=="launched"),data["commands"],strict=True):
        require(e["r"] == item["role"] and e["t"]==ms(item["launched"]), "Wrong operation")
        e.update(scripted=item["scripted"],repeat=item.get("repeated",False),
                 priorSeen=item.get("priorSeen",False))
    first = data["turns"][0]
    meta = dict(grants=data["grants"],duration=ms(first["at"]-first["request"]),
                operations=len(data["commands"]),repeat=sum(t.get("repeated",False) for t in data["commands"]))
    cost = data["provider"]
    arm = dict(view,pair=1,label="Flash · Opening choice",supervised=meta,fixture=False,
               calls=cost["calls"],used=cost["tokens"],outputLimit=LIMIT.output,
               wall=ms(cost["wall"]),passed=data["verified"],proof=ms(data["proof"]) if data["proof"] else None)
    page = render([arm])
    for old,new in [
        ("'DDB to planner',time(s.planner),'Worker context '+time(s.worker)",
         "'Opening decision',time(s.duration),'Request to receipt'"),
        ("'Standby grant',s.grant==null?'None':time(s.grant),s.trigger",
         "'Operations',s.operations,s.repeat+' repeated by script'"),
        ("a.calls+' Flash calls'", "a.calls+(a.calls===1?' Flash call':' Flash calls')"),
        ("'Flash · Scripted start'", "'Flash · Live planner'"),
        ("Flash sessions use live model calls for the first consultation and up to two turns per replacement.",
         "The planner used Flash for the opening. Worker replies were scripted."),
        ("Local repair with a scripted opening and first rejection.", "Local repair with a live opening."),
        ("   if(e.k==='direct')show('Opening assignment',t,'active',prior)",
         """   if(e.provider&&e.k==='model_reply')show('Flash · Decision returned',t,'reported',prior)
   if(e.k==='direct'){
     show('Selected '+e.workers.map(actor).join(', '),t,'active',prior)
     decision=key
   }"""),
        ("   if(e.k==='launched')show(who+' · Command started',t,'active',prior)",
         """   if(e.k==='launched'){
     const title=e.scripted?(e.repeat?'Scripted repeat':'Scripted command'):'Direct command'
     show(who+' · '+title,t,e.repeat?'issue':'active',parents(prior,decision))
   }
   if(e.k==='output')show(who+' · Command result',t,e.exit?'issue':'reported',prior)
   if(e.k==='context'&&e.r!=='architect'&&e.evidence.some(i=>seen[i].r===e.r))
     show(who+' · Evidence received',t,'reported',prior)"""),
        (" if(!b)return", """ if(e.k==='launched'&&e.repeat&&e.priorSeen)
   panel.append(element('p','The scripted worker received the earlier result and repeated the same command. Both returned identical output.'))
 if(!b)return""")]:
        require(page.count(old)==1, "Unexpected renderer hook "+old)
        page = page.replace(old,new)
    print(len(journal),"records",len(events),"projected events",meta)
    return page


if __name__=="__main__":
    root = Path(sys.argv[1])
    (root/"replay.html").write_text(replay(root/"live"))
