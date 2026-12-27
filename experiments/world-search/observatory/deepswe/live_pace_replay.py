"""Private graph of the ordinary Flash path, with no supplied replies."""
from pathlib import Path
import sys

from audit_concurrent_feedback import clients
from audit_live_pace import audit
from live_pace import PROFILE, prepare
from supervision_replay import trace, annotate, records, snapshot, render, ms, require


def replay(target):
    result = audit(target)
    path = target/"live"/PROFILE
    view = trace(path, scripts=(prepare()[0].initial,), scripted=False)
    raw = list(records(path/"events.jsonl"))
    events = annotate(raw, view["events"], sent=clients(path, "request"))
    for entry, public in zip(events, snapshot(path), strict=True):
        require(all(entry.get(k)==public.get(k) for k in ("k","r","t","supervision","assignmentChanges")))
    for call in result["turns"]:
        receipt, = [e for e in events if e["k"]==call["status"] and
                    e["r"]==call["role"] and e["t"]==ms(call["end"])]
        receipt["provider"] = dict(start=ms(call["start"]),end=ms(call["settled"]),
                                   tokens=call["prompt"]+call["completion"])
    first = next((e["t"] for e in events if e["k"]=="launched"), None)
    worker = next((e["t"] for e in events if e["k"]=="context" and e["r"]!="architect"), None)
    proof = result["proof"]
    account = result["account"]
    arm = dict(view, pair=1, label="Flash · Live planning and execution",
               supervised=dict(first=first,worker=worker,grants=len(result["turns"])),
               fixture=False,calls=account["calls"],used=account["tokens"],outputLimit=32768,
               wall=ms(account["wall"]),passed=result["verified"],proof=ms(proof) if proof else None)
    page = render([arm])
    for old,new in [
        ("Flash · Scripted start","Flash · All turns live"),
        ("Local repair with a scripted opening and first rejection. Flash sessions use live model calls for the first consultation and up to two turns per replacement. No official grade. Only fixed Lain scripts are shown.",
         "All planner and worker replies came from Flash. Fixed candidate operations in isolated checkouts. No benchmark grade. Only installed Lain code is shown."),
        ("['DDB to planner',time(s.planner),'Worker context '+time(s.worker)]",
         "['First command',s.first==null?'None':time(s.first),'Includes planning']"),
        ("['Standby grant',s.grant==null?'None':time(s.grant),s.trigger]",
         "['Worker context',s.worker==null?'None':time(s.worker),'First worker turn']"),
        ("   if(e.k==='order'&&e.status==='scheduled'){","""   if(e.k==='order'&&e.status==='invalid'){
     show('Plan rejected',t,'issue',prior)
     decision=key
   }
   if(e.k==='order'&&e.status==='scheduled'){"""),
        ("   if(e.k==='direct')show('Opening assignment',t,'active',prior)",
         """   if(e.dispatchRecord)show('Dispatch recorded',t,'reported',prior)
   if(e.k==='direct'){show('Opening assignment',t,'active',prior);decision=key}
   if(e.k==='model_reply'&&e.provider)show(who+' · Flash reply',t,'reported',prior)
   if(e.k==='output')show(who+(e.exit===0?' · Tool passed':' · Tool failed'),t,e.exit===0?'reported':'issue',prior)
   if(e.k==='intent'&&e.r!=='architect')show(who+' · '+description(e),t,'reported',prior)"""),
        ("     if(from.length)show(who+' · Rejection received',t,'reported',parents(prior,...from))",
         """     const origin=e.evidence.filter(i=>seen[i].dispatchRecord).map(i=>'sup-'+i)
     const tools=seen.flatMap((v,n)=>v.k==='output'&&e.evidence.includes(v.link)?['sup-'+n]:[])
     if(from.length||origin.length||tools.length)
       show(who+(from.length?' · Rejection received':tools.length?' · Tool feedback':' · Dispatch recalled'),
            t,'reported',parents(prior,...from,...origin,...tools))"""),
        ("   if(e.k==='launched')show(who+' · Command started',t,'active',prior)",
         "   if(e.k==='launched')show(who+' · Command started',t,'active',parents(prior,e.dispatch?decision:''))"),
        (" if(!b)return",""" if(e.thinkingLimit)
   panel.append(element('p','Thinking budget '+num(e.thinkingLimit)+' within '+num(e.outputLimit)+' tokens.'))
 if(!b)return""")]:
        require(page.count(old)==1)
        page = page.replace(old,new)
    return page


if __name__=="__main__":
    with Path(sys.argv[2]).open("x") as out:
        out.write(replay(Path(sys.argv[1])))
