"""Read the two concurrent owners' private traces without launching either process."""
import argparse
import json
from pathlib import Path
from audit_meter import LIMITS, PROFILE, read, require, rows, trace_packets


def audit(root):
    owners,contexts,scopes,ids,intervals = {},set(),set(),set(),[[],[]]
    totals = 0
    for side in ("east","west"):
        for i in range(2):
            name = f"{side}-{i}"
            path = root/name
            events = rows(path,"events.jsonl")
            def select(kind):
                return [e for e in events if e["kind"]==kind]
            ready, = select("runtime")
            lease, = select("lease")
            waiting, = select("waiting")
            joined, = select("joined")
            released, = select("released")
            require(ready["fresh"] is (i==0) and len(select("stale-rejected"))==i and
                    waiting["seconds"]<=joined["seconds"]<released["seconds"],"Lease lifetime")
            trace = path/"model-traces"
            require(trace.resolve()==root.resolve()/(side+"-owner")/"model-traces"/lease["scope"],
                    "Foreign owner")
            scopes.add(lease["scope"])
            context, = trace.glob("context-*")
            contexts.add(context.name)
            wire, = rows(path,"wire.jsonl")
            ids.add(wire["id"])
            packets,views,requests = trace_packets(path,{wire["id"]:wire},events)
            request, = requests
            key = request["id"]
            require(packets[key]==([dict(role="user",content="Read the observation."),
                                    dict(role="user",content=name)],name)
                    and views[key]["ids"]==["only"] and wire["profile"]==PROFILE,"Wrong scope or token input")
            sent, = trace.glob("*/*.request.json.gz")
            got, = trace.glob("*/*.response.json.gz")
            require(owners.setdefault(side,sent.parent.name)==sent.parent.name==got.parent.name,
                    "Unexpected interpreter change")
            intervals[i].append((read(sent)["atMs"],read(got)["atMs"]))
            logs = rows(path,"meter.jsonl")
            require([e["event"] for e in logs]==["open","request","count","reserve","settle","close"]
                    and logs[0]["limits"]==dict(vars(LIMITS),slots=2)
                    and all(e["id"]==wire["id"] for e in logs[1:-1])
                    and logs[2]["digest"]==wire["digest"] and logs[3]["held"]==wire["prompt"]+LIMITS.output
                    and logs[4]["completion"]==40 and logs[4]["finish"]=="stop"
                    and logs[-1]["used"]==wire["prompt"]+40 and logs[-1]["closed"]
                    and all(logs[-1][k]==v for k,v in released["balance"].items())
                    and not any(logs[-1][k] for k in ("active","held","unresolved","preparing")),
                    "Meter mismatch")
            totals += logs[-1]["used"]
    overlap = [min(end for _,end in pair)-max(start for start,_ in pair) for pair in intervals]
    require(min(overlap)>0 and len(set(owners.values()))==2 and len(ids)==len(contexts)==len(scopes)==4,
            "No overlap or repeated identity")
    return dict(calls=len(ids),contexts=len(contexts),stale_rejections=2,used=totals,overlap_ms=overlap)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    print(json.dumps(audit(parser.parse_args().root),indent=2))
