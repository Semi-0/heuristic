"""Private recovery graph. Keep arbitrary proposal text out of the replay."""
from hashlib import sha256
import re

from audit_concurrent_feedback import clients
from audit_dispatch import audit
from refutation_review import control
from supervision_replay import trace, annotate, records, snapshot, render, ms, require


# This small declaration form contains only constructor names, worker
# identifiers and a width. Opaque plans still get a proposal and outcome.
ATTEMPT = re.compile(r'\(define plan \(plan:attempt [1-4] \(data:vector(?: "(?:left|right|tool|late)"){1,4}\)\)\)')


def replay(prior,target):
    c=control()
    data=audit(prior,target,c)
    path=target/"live"/c.PROFILE
    initial=c.prepare(prior)[1].initial
    view=trace(path,scripts=(initial,),scripted=True)
    journal=list(records(path/"events.jsonl"))
    events=annotate(journal,view["events"],sent=clients(path,"request"))
    for entry,public in zip(events,snapshot(path),strict=True):
        require(all(entry.get(k)==public.get(k) for k in ("k","r","t","supervision","assignmentChanges")))
    # Match the order through its proposal and the audited model response.
    proposals={}
    for t in data["turns"]:
        receipt, = [e for e in events if e["k"]==t["status"] and
                    e["r"]==t["role"] and e["t"]==ms(t["at"])]
        receipt["provider"]=dict(start=ms(t["start"]),end=ms(t["settled"]),
                                 tokens=t["prompt"]+t["completion"])
        if t.get("digest"):
            index, = [i for i,e in enumerate(events) if e["k"]=="intent" and
                      e["r"]==t["role"] and e["t"]==ms(t["acted"])]
            proposals[index]=t
    for raw,order in zip((e for e in journal if e["kind"]=="order"),
                         (e for e in events if e["k"]=="order"),strict=True):
        turn=proposals.pop(order.get("intent"),None)
        if turn:
            source=raw["source"]
            require(sha256(source.encode()).hexdigest()==turn["digest"] and
                    order["status"]==turn["revision"])
            order["proposed"]=True
            if ATTEMPT.fullmatch(source):
                order["source"]=source
    require(not proposals)
    first=data["first"]
    cost=data["provider"]
    meta=dict(grants=data["grants"],planner=ms(first["context"]-first["jump"]),
              worker=ms(first["check"]),grant=ms(first["jump"]),trigger="First rejection")
    arm=dict(view,pair=1,label="Flash · Recovery after a failed check",supervised=meta,
             fixture=False,calls=cost["calls"],used=cost["tokens"],outputLimit=c.LIMIT.output,
             wall=ms(cost["wall"]),passed=data["verified"],
             proof=ms(data["proof"]) if data["verified"] else None)
    page=render([arm])
    for old,new in [
        ("'Worker context '+time(s.worker)","'From first backjump'"),
        ("'Standby grant',s.grant","'Backjump',s.grant"),
        ("Flash sessions use live model calls for the first consultation and up to two turns per replacement. No official grade. Only fixed Lain scripts are shown.",
         "All subsequent grants use Flash. The private replay shows the installed opening and validated plan:attempt declarations. No official grade."),
        ("   if(e.k==='order'&&e.status==='scheduled'){","""   if(e.proposed&&e.status!=='scheduled'){
     show('Plan rejected',t,'issue',prior)
     decision=key
   }
   if(e.k==='order'&&e.status==='scheduled'){"""),
        ("""     if(e.source){
       show(policy?'Supervision plan':'Opening policy','View Lain source','active',policy)""",
         """     if(e.source||e.proposed){
       show(e.proposed?'Flash plan accepted':'Opening policy',e.source?'View Lain source':t,'active',parents(prior,policy))"""),
        ("   if(e.k==='direct')show('Opening assignment',t,'active',prior)",
         """   if(e.dispatchRecord)show('Dispatch recorded',t,'reported',prior)
   if(e.k==='direct'){show('Opening assignment',t,'active',prior);decision=key}
   if(e.k==='model_reply'&&e.provider)show(who+' · Flash reply',t,'reported',prior)
   if(e.k==='output')show(who+' · Tool result',t,'reported',prior)"""),
        ("     if(from.length)show(who+' · Rejection received',t,'reported',parents(prior,...from))",
         """     const origin=e.evidence.filter(i=>seen[i].dispatchRecord).map(i=>'sup-'+i)
     if(from.length||origin.length)
       show(who+(from.length?' · Rejection received':' · Dispatch recalled'),t,'reported',parents(prior,...from,...origin))"""),
        ("   if(e.k==='launched')show(who+' · Command started',t,'active',prior)",
         "   if(e.k==='launched')show(who+' · Command started',t,'active',parents(prior,decision))"),
        (" if(!b)return",""" if(e.thinkingLimit)
   panel.append(element('p','Thinking budget '+num(e.thinkingLimit)+' within '+num(e.outputLimit)+' tokens.'))
 if(e.proposed)
   panel.append(element('p','Flash proposed this policy. Its controlled child evaluation returned '+e.status+'.'))
 if(!b)return""")]:
        if page.count(old)!=1:
            raise ValueError("Check replay hook "+old)
        page=page.replace(old,new)
    return page
