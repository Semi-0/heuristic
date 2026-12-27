"""Private goal graph for the controlled interruption and private handoff."""
from pathlib import Path
import sys

from audit_interrupt import audit
from supervision_replay import ms, render, require


def replay(path,prior):
    view, result = audit(path,prior)
    arm = dict(view,pair=1,label="Controlled replay · Selective interruption",
               supervised=dict(first=ms(result["signal"]),review=ms(result["delivery"]),
                               grants=result["grants"]),
               fixture=True,calls=0,used=0,outputLimit=32768,wall=ms(result["wall"]),
               passed=result["verified"],proof=ms(result["proof"]))
    page = render([arm])
    for old,new in [
        ("Local repair with a scripted opening and first rejection. Flash sessions use live model calls for the first consultation and up to two turns per replacement. No official grade. Only fixed Lain scripts are shown.",
         "Recorded opening with an added sibling and a scripted planner instruction. The correction requires the actual note in the new request. Local timings only."),
        ("['DDB to planner',time(s.planner),'Worker context '+time(s.worker)]",
         "['Planner signal',time(s.first),'One worker selected']"),
        ("['Standby grant',s.grant==null?'None':time(s.grant),s.trigger]",
         "['Worker context',time(s.review),time(s.review-s.first)+' from signal']"),
        ("   if(e.k==='direct')show('Opening assignment',t,'active',prior)",
         """   if(e.reviewNote!=null)show('Private note',t,'reported',prior)
   if(e.dispatchRecord)show('Dispatch recorded',t,'reported',prior)
   if(e.k==='direct'){show('Opening assignment',t,'active',prior);decision=key}
   if(e.k==='output')show(who+(e.exit===0?' · Tool passed':' · Tool failed'),t,e.exit===0?'reported':'issue',prior)
   if(e.dispatchResult!=null)show('Exit returned',t,'reported',
      parents(prior,'sup-'+e.dispatchResult,...e.supports.map(n=>'sup-'+n)))
   if(e.k==='intent'&&e.r!=='architect')show(who+' · '+description(e),t,'reported',prior)"""),
        ("     if(from.length)show(who+' · Rejection received',t,'reported',parents(prior,...from))",
         """     const sent=e.evidence.filter(i=>seen[i].dispatchResult!=null).map(i=>'sup-'+i)
     const tools=seen.flatMap((v,n)=>v.k==='output'&&e.evidence.includes(v.link)?['sup-'+n]:[])
     const notes=e.evidence.filter(i=>seen[i].reviewNote!=null).map(i=>'sup-'+i)
     if(notes.length)show(who+' · Note received',t,'reported',parents(prior,...notes,...tools))
     else if(sent.length||tools.length)
       show(who+(sent.length?' · Exit received':' · Tool feedback'),t,'reported',parents(prior,...sent,...tools))"""),
        ("   if(e.k==='launched')show(who+' · Command started',t,'active',prior)",
         "   if(e.k==='launched')show(who+' · Command started',t,'active',parents(prior,e.dispatch!=null?'sup-'+e.intent:''))")]:
        require(page.count(old)==1)
        page = page.replace(old,new)
    return page


if __name__=="__main__":
    page=replay(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x") as out:
        out.write(page)
