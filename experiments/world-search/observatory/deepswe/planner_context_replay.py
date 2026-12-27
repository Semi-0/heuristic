"""Join the one reviewed call to its private goal graph, without model text."""
from pathlib import Path
import sys

from audit_planner_context import audit
from consult_planner import client, PROFILE, OPEN, LIMIT, require
from supervision_replay import trace, annotate, records, snapshot, render, ms


def delayed(prior, path):
    from audit_overlap import audit as inspect
    from check_overlap import source
    data = inspect(prior, path)
    # Private local replay includes only the audited fixed programs. Render
    # a model-authored revision through its observed grants and task board.
    view = trace(path, scripts=(client().initial, source()), scripted=True)
    journal = list(records(path/"events.jsonl"))
    events = annotate(journal, view["events"])
    for a,b in zip(events, snapshot(path), strict=True):
        require(all(a.get(k)==b.get(k) for k in ("k","r","t","supervision","drops","droppedBy")),
                "Delay replay differs from the private projection")
    for e in events:
        if e["k"]=="order" and e["t"]==ms(data["revision"]):
            e["replaced"] = True
        if e["k"]=="model_reply" and e["r"]=="architect" and e["t"]==ms(data["reply"]):
            e["savedReview"] = True
    require(sum(bool(e.get("replaced")) for e in events)==1
            and sum(bool(e.get("savedReview")) for e in events)==1,
            "Missing saved review or revision")
    jump = data["jumps"][0][1]
    info = dict(trigger="Backup during review", grants=data["grants"],
                planner=ms(data["planner"]-jump), worker=ms(data["worker"]-jump),
                grant=ms(data["standby"]))
    print(len(journal),"records",len(events),"projected events",info)
    return dict(view, pair=2, label="Replay · Overlapping review", supervised=info, fixture=True,
                calls=0, used=0, outputLimit=LIMIT.output, wall=ms(data["wall"]),
                passed=data["verified"], proof=ms(data["proof"]))


def replay(root, alternative=None):
    data = audit(root)
    path = root / PROFILE
    view = trace(path, scripts=(client().initial, OPEN), scripted=True)
    journal = list(records(path/"events.jsonl"))
    events = annotate(journal, view["events"])
    for a,b in zip(events, snapshot(path), strict=True):
        require(all(a.get(k)==b.get(k) for k in ("k","r","t","supervision","drops","droppedBy")),
                "Archived supervisor differs from journal projection")
    order = iter(e for e in journal if e["kind"] == "order")
    for e in events:
        if e["k"]=="order":
            row = next(order)
            if row["source"] and "source" not in e:
                e["replaced"] = True
    invitation, = [e for e in events if e["k"]=="order"
                   and e["t"]==ms(next(o["seconds"] for o in journal if o["kind"]=="order"
                   and o["decision"].get("brief",{}).get("question")))]
    invitation["liveReview"] = True
    call, = [e for e in events if e["r"]=="architect" and e["k"]==data["terminal"]
             and e["t"]==ms(data["end"])]
    timing = data["timing"]
    provider = data["provider"]
    call["provider"] = dict(start=ms(timing["start"]),end=ms(timing["settled"]),tokens=provider["tokens"])
    first = next(iter(data["workers"]),None)
    label = ("Revision accepted" if data["revised"] else
             "Review withdrawn" if data["withdrawn"] else "No accepted revision")
    info = dict(trigger=label, grants=data["grants"], planner=ms(data["plannerDelay"]),
                worker=ms(first["context"]-data["backjump"]) if first else None,
                grant=ms(first["grant"]) if first else None)
    arm = dict(view, pair=1, label="Flash · Planner review", supervised=info, fixture=False,
               calls=provider["calls"], used=provider["tokens"], outputLimit=LIMIT.output,
               wall=ms(provider["wall"]), passed=data["verified"],
               proof=ms(data["proof"]) if data["proof"] else None)
    page = render([arm] if alternative is None else [arm,delayed(root.parent, alternative)])
    for old,new in [
        ("(b?'Review':'Opening')","(b?(e.liveReview?'Flash review':'Scripted review'):'Opening')"),
        ("'Standby grant',s.grant","'Next worker grant',s.grant"),
        ("'Worker context '+time(s.worker)", "s.worker==null?'No next worker':'Worker context '+time(s.worker)"),
        ("a.calls+' Flash calls'", "a.calls+(a.calls===1?' Flash call':' Flash calls')"),
        ("Flash sessions use live model calls for the first consultation and up to two turns per replacement.",
         "Only the first live consultation used Flash. Worker actions were fixed. A replay uses the recorded answer."),
        ("'active',policy)\n       policy=decision=key",
         "'active',parents(policy,decision))\n       policy=decision=key"),
        ("     const b=e.supervision", """     if(e.replaced){
       show('Revised plan',t,'active',parents(policy,decision))
       policy=decision=key
     }
     const b=e.supervision"""),
        ("   if(e.k==='direct')show", """   if(e.k==='order'&&e.replaced&&e.status!=='scheduled')
     show('Revision · '+e.status,t,'issue',parents(policy,decision))
   if(e.savedReview)show('Recorded review returned',t,'reported',prior)
   if(e.provider&&e.k==='model_reply')show('Flash · Review returned',t,'reported',prior)
   if(e.k==='direct')show""")]:
        require(page.count(old)==1, "Unexpected renderer hook "+old)
        page = page.replace(old,new)
    print(len(journal),"records",len(events),"projected events",info)
    return page


if __name__=="__main__":
    root = Path(sys.argv[1])
    if len(sys.argv)==2:
        (root/"replay.html").write_text(replay(root/"live"))
    else:
        folder = Path(sys.argv[2])
        (folder/"replay.html").write_text(replay(root/"live", folder/"handoff"))
