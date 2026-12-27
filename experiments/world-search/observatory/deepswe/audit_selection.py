"""Read the counterbalanced live-cursor controls. Exclude both warm-ups."""
import json
from pathlib import Path
from statistics import median
import argparse

from alongside_replay import recording, document
from audit_finished import journal
from audit_process import compare
from check_grader import require
from pilot_metrics import read


def summary(path):
    raw = path.read_text().splitlines()
    assert "65 ordered selections, 11 invalid receipts and 7 invalid instructions checked" in raw
    rows = [json.loads(v) for v in raw if v.startswith("{")]
    order = ["serial","single"]
    arms = [[],["late"],["tool","left"],["late","right","left","tool"]]
    schedule = [(-1,arms[-1],0,k) for k in order]
    schedule.extend((i,group,j,k) for i in range(4) for group in arms[i:]+arms[:i]
                    for j,k in enumerate(order[::-1] if i%2 else order))
    timings = {}
    for (i,names,ordinal,k),row in zip(schedule,rows,strict=True):
        assert (i,names,ordinal,k)==tuple(row[v] for v in ["round","names","ordinal","variant"])
        assert row["pending"]==(names or ["order"])
        assert row["receipts"]==(1+len(names) if k=="serial" else 1)
        assert 0<row["selection-ns"]<row["dispatch-ns"]
        if i>=0:
            timings[len(names),i,k] = row
    out = {}
    for team in arms:
        n = len(team)
        d = out[n] = {}
        for field in ("selection-ns","dispatch-ns"):
            a,b = [[timings[n,i,k][field]/1e6 for i in range(4)] for k in order]
            deltas = [v-w for v,w in zip(a,b)]
            d[field[:-3]] = dict(serial=median(a),single=median(b),saved=median(deltas),
                                 paired=deltas,earlier=sum(x>0 for x in deltas))
    return out


def matched(before,after):
    """Use only previously audited private fixture folders for the comparison."""
    current,_ = compare(after)
    previous = read(before/"results.json")
    config,prior = (read(root/"open.json") for root in (after,before))
    fresh,old = (item.pop("settings") for item in (config,prior))
    require(config==prior and fresh.keys()==old.keys() and
            {k for k in fresh if fresh[k]!=old[k]}=={"runner"},"Unmatched settings")
    results,arms = {},[]
    for name in ("one","four"):
        count = current[name]["commands"]
        for file in ("model.patch","replies.json"):
            require((before/name/file).read_bytes()==(after/name/file).read_bytes(),"Changed work or answer")
        def tasks(root):
            return [(r["role"],r["instruction"]) for r in journal(root/name/"events.jsonl")
                    if r["kind"]=="effect" and r["instruction"]["op"]!="opening"]
        require(tasks(before)==tasks(after),"Different downstream requests")
        cases = {}
        for variant,root,stats,n in [("serial",before,previous[name],count+1),("single",after,current[name],1)]:
            label = str(count)+(" command" if count==1 else " commands")+" · "+str(n)+(" receipt" if n==1 else " receipts")
            arm = recording(root,name,stats,label=label)
            view = arm["events"]
            start, = [e for e in view if "dispatch" in e]
            timing = start["dispatch"]
            require(start["k"]=="launched" and view[timing["author"]]["k"]=="model_reply" and
                    view[timing["author"]]["r"]=="architect" and timing["receipts"]==n and
                    abs(timing["delay"]-1000*stats["after_reply"])<=1 and
                    timing["processing"]==round(1000*stats["choices"]) and
                    stats["calls"]==2 and stats["withdrawn"]==count-1 and
                    [v["r"] for v in view if v["k"]=="launched"]==view[start["intent"]]["workers"],
                    "Changed launch, timing or delivery")
            cases[variant] = {k:stats[k] for k in ("author","after_reply","choices","first","feedback",
                                                   "checked","policy","proof","wall")}
            arms.append(dict(pair=len(arms)+1,**arm))
        results[name] = cases
    return dict(paired_ms=summary(after/"paired.log"),containers_seconds=results),document(arms)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path)
    parser.add_argument("after",type=Path)
    parser.add_argument("--replay",type=Path)
    args = parser.parse_args()
    overview,page = matched(args.before,args.after)
    if args.replay:
        args.replay.write_text(page)
    print(json.dumps(overview,indent=2))
