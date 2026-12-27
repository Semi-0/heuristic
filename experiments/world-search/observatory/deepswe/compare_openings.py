"""Compare trusted, locally audited Flash opening replays on one Observatory timeline."""
import json
from pathlib import Path
import sys

from supervision_replay import require

MARK = '<script id="ds-offline" type="application/json">'


def extract(path):
    head, sep, body = path.read_text().partition(MARK)
    payload, end, tail = body.partition('</script>')
    require(bool(sep and end))
    arm, = json.loads(payload)["arms"]
    require(arm["mode"]=="journal" and not arm["fixture"] and arm["supervised"])
    return head+sep,arm,end+tail


def label(arm, number):
    events = arm["events"]
    first = next(e for e in events if e["k"]=="context")
    require(first["r"]=="architect")
    budget = first["thinkingLimit"]
    arm.update(pair=number,label=f"Flash · {budget:,} opening reasoning tokens")
    opening = []
    for e in events:
        if e["k"]=="launched":
            break
        if e["k"]=="model_reply" and e["r"]=="architect" and "provider" in e:
            opening.append(e["provider"])
    # These are provider intervals before dispatch. Include the first
    # rejected message, without charging any overlapped interval twice.
    require(all(x["end"]<=y["start"] for x,y in zip(opening,opening[1:])))
    arm["supervised"].update(opening=sum(p["end"]-p["start"] for p in opening),
                             replies=len(opening))
    for ix,e in enumerate(events):
        if "dispatchResult" in e:
            out = events[e["dispatchResult"]]
            parent, = e["supports"]
            require(e["dispatchResult"]<ix and out["k"]=="output"
                    and events[parent]["dispatchRecord"] and e["readers"]==[e["r"]])
        if e["k"]=="context":
            for j in e["evidence"]:
                require(j<ix and e["r"] in events[j]["readers"])
    return arm


def compare(current, previous):
    head, one, tail = extract(current)
    _,two,_ = extract(previous)
    payload = json.dumps(dict(arms=[label(one,1),label(two,2)]),separators=(",",":"))
    for source,replacement in [
        ("'Includes planning'","s.replies+' planner replies · '+time(s.opening)+' in model'"),
        ("   if(e.dispatchRecord)show", """   if(e.dispatchResult!=null)show('Exit returned',t,'reported',
      parents(prior,'sup-'+e.dispatchResult,...e.supports.map(n=>'sup-'+n)))
   if(e.dispatchRecord)show"""),
        ("     const origin=e.evidence.filter", """     const received=e.evidence.filter(i=>seen[i].dispatchResult!=null).map(i=>'sup-'+i)
     const origin=e.evidence.filter"""),
        ("if(from.length||origin.length||tools.length)", "if(from.length||origin.length||tools.length||received.length)"),
        ("tools.length?' · Tool feedback':' · Dispatch recalled'", "received.length?' · Exit received':tools.length?' · Tool feedback':' · Dispatch recalled'"),
        ("parents(prior,...from,...origin,...tools)", "parents(prior,...from,...origin,...tools,...received)"),
        ("e.dispatch?decision:''","e.dispatch?'sup-'+e.intent:''"),
        ("All planner and worker replies came from Flash.",
         "Two live Flash sessions on the same local repair. Select the opening budget to switch. Only the smaller opening uses private exit receipts. Each session is a single sample.")]:
        require(tail.count(source)==1)
        tail=tail.replace(source,replacement)
    return head+payload.replace("<",r"\u003c")+tail


if __name__=="__main__":
    current,previous,destination=map(Path,sys.argv[1:])
    page=compare(current,previous)
    with destination.open("x") as f:
        f.write(page)
