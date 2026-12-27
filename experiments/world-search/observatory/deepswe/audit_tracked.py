"""Reconstruct reports and grants independently from the recorded control events."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import document
from audit_finished import journal
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from observe_pilot import project
from pilot import client
from pilot_metrics import read
from tracked_control import PROGRAM, replies

LABELS = {"direct":"First candidate passes", "repair":"Withdraw one premise",
          "evict":"Withdraw after eight unrelated signals"}
TASKS = [
    dict(id="value", needs=[],worker="left",brief="Read the input"),
    dict(id="unit", needs=[],worker="right",brief="Read the multiplier"),
    dict(id="derived", needs=["value"],worker="late",brief="Confirm the input"),
    dict(id="product", needs=["derived","unit"],worker="tool",brief="Commit and submit"),
]


def verify(path, case, *, source=PROGRAM, scripted=replies, after=TASKS):
    """Reconcile the initial graph and the caller's expected graph after rejection."""
    rows = journal(path/"events.jsonl")
    continuations(rows)
    ledger = journal_leases(path)
    result = read(path/"result.json")
    script = scripted(case)
    require(script == read(path/"replies.json"),"Changed fixture")
    repair = case != "direct"
    expected = Counter({r:len(calls) for r,calls in script.items()})
    calls = expected.total()

    def events(kind):
        return [r for r in rows if r["kind"]==kind]

    orders = events("order")
    grants = [e for e in ledger if e["action"]=="scheduled"]
    require(len(grants)==len(orders) and len(orders)>2 and
            [e["source"] for e in orders]==[client("ddb",assembly="open").initial,source]+[None]*(len(orders)-2)
            and result["calls"]==calls and result["revisions"]==1, "Changed policy or count")
    ids = ("architect","left","right","tool","late")
    aliases = dict(zip(ids,ledger[0]["roles"]))
    issued, packets, pending, counts = [], {}, {}, Counter()
    facts, observed = set(), [("session","open")]
    index = through = distractions = 0
    removed = []
    for r in rows:
        role,kind = r["role"],r["kind"]
        if kind=="output" and role in ("left","right"):
            require(r["exit"]==0,"Reading failed")
            observed.append((role,"trial"))
        if kind=="signal":
            observed.append((role,"signal-"+r["name"]))
            if r["name"]=="ready":
                key = {"left":"value","right":"unit","late":"derived"}[role]
                require(key not in facts and (key!="derived" or "value" in facts),"Redundant or blocked report")
                facts.add(key)
            else:
                require(case=="evict" and role=="tool" and r["name"]=="refutation", "Unexpected label")
                distractions += 1
        if kind=="backjump":
            require(facts=={"value","unit","derived"} and role=="tool","Missing input before rejection")
            observed.append((role,"refutation"))
            facts = {"unit"}
            removed.append(index)
        if kind=="pruned":
            observed.append((role,"pruned"))
        if kind=="order":
            d, grant = r["decision"],grants[index]
            b = d["observations"]
            turn, timeline = b["turn"], b["timeline"]
            require(d["status"]=="scheduled" and b["timeline"]==r["observations"]["timeline"]
                    and [(e["id"],e["source"],e["kind"]) for e in timeline]==
                        [(j,a,k) for j,(a,k) in list(enumerate(observed,1))[-8:]],"Wrong observation window")
            view = d.get("agenda")
            if index:
                tasks = after if removed else TASKS
                met = [t["id"] for t in tasks if t["id"] in facts]
                opened = [t for t in tasks if t["id"] not in facts and set(t["needs"])<=facts]
                require(view==dict(tasks=tasks,reported=met,open=[t["id"] for t in opened]),
                        "Stale or unsupported agenda")
                fresh = [x["id"] for x in timeline if x["kind"] in ("signal-ready","refutation")
                         and x["id"]>through]
                if index>1:
                    require(bool(d.get("resample"))==bool(not fresh),"Incorrect cursor advance")
                if fresh:
                    through = fresh[-1]
                workers = [t["worker"] for t in opened if t["worker"] in b["roster"]["ready"]]
            else:
                require(view is None, "Premature report")
                workers = ["architect"]
            require(grant["version"]==turn and grant["issued"]==[[turn,aliases[w]] for w in workers]
                    and [item["request"] for item in d["issued"]]==[[turn,w] for w in workers]
                    and [item["role"] for item in d["issued"]]==workers and d["offer"]["credits"]==workers
                    and d["idle"]==grant["idle"]==4-len(grant["busy"]) and not d["cancel"],
                    "Changed grant or charge")
            issued.extend([turn,w] for w in workers)
            require(d["remaining"]==grant["remaining"]==24-len(issued),"Credit mismatch")
            packets[turn] = (view, timeline, workers)
            index += 1
        if kind=="model_request":
            counts[role] += 1
            pending[r["id"]] = r["lease"]
            view,timeline,workers = packets[r["lease"][0]]
            packet = json.loads(read(path/(r["id"]+".json"))[2]["content"])
            header = packet.get("board",packet)
            require(header["experiment"].get("agenda")==view and header["experiment"]["events"]==timeline
                    and header["allocation"]["issued"]==workers and "plan:track-goals" in header["guide"]
                    and (role=="architect" or header["policy"]==source),"Missing worker feedback")
        if kind=="model_reply":
            require(pending.pop(r["request"])==r["lease"],"Wrong settlement")
    requests = events("model_request")
    require(counts==expected and not pending and [r["lease"] for r in requests]==issued
            and issued[1:3]==[[5,"left"],[5,"right"]]
            and ledger[-1]["sealed"] and ledger[-1]["remaining"]==24-calls
            and len(removed)==int(repair) and distractions==8*int(case=="evict"),"Unexpected work")
    if case=="evict":
        window = orders[removed[0]-1]["decision"]["observations"]["timeline"]
        require([e["kind"] for e in window]==["signal-refutation"]*8, "Missing eviction")
    checked = events("checked")
    require([e["passed"] for e in checked]==([False,True] if repair else [True])
            and len(events("pruned"))==int(repair),"Repeated check")
    if repair:
        retry, = events("pruned")
        jump, = events("backjump")
        require(jump["supports"]==1 and jump["digest"]==retry["digest"]==checked[0]["digest"]
                and retry["digest"]!=checked[1]["digest"]
                and checked[0]["seconds"]<jump["seconds"]<retry["seconds"]<checked[1]["seconds"],
                "Incorrect backjump or prune")
    patch = (path/"model.patch").read_bytes()
    proof, = events("verified")
    promoted, = events("promoted")
    require(result["product"]==42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and result["patch"]==promoted["digest"]==checked[-1]["digest"]==sha256(patch).hexdigest()
            and result["support"]==3 and proof["proof"]==dict(status="verified",cancel=[],**{"premise-count":3})
            and checked[-1]["seconds"]<promoted["seconds"]<proof["seconds"]<result["wall"],"Proof mismatch")
    return rows,dict(calls=calls,orders=index,leases=len(ledger),proof=proof["seconds"],wall=result["wall"],
                     policy=sum(r["elapsed"] for r in orders),withdrawn=removed,
                     cold=[(i,r["elapsed"]) for i,r in enumerate(orders) if r["decision"].get("reused") is False])


def compare(root):
    arms, results, patches = [], {}, set()
    for case,label in LABELS.items():
        rows,m = verify(root/case, case)
        patches.add((root/case/"model.patch").read_bytes())
        view = project([{k:v for k,v in r.items() if k!="usage"} for r in rows],0)
        orders = [(i,e) for i,e in enumerate(view) if e["k"]=="order"]
        for (i,e),r in zip(orders,(r for r in rows if r["kind"]=="order"),strict=True):
            if r["source"]:
                e["source"] = r["source"]
            for task,name in zip(e.get("goals",[]),("Input","Unit","Confirmation","Product")):
                task["name"] = name
        require([j for j,(_,e) in enumerate(orders) if "withdrawnReports" in e]==m["withdrawn"],
                "Missing withdrawal in replay")
        for j in m["withdrawn"]:
            i,e = orders[j]
            require(e["withdrawnReports"]==[0,2] and e["priorAgenda"]==orders[j-1][0]
                    and view[e["recentJump"]]["k"]=="backjump", "Wrong graph links")
            m["event"] = i+1
        results[case] = m
        arms.append(dict(pair=len(arms)+1, label=label, client="ddb", events=view, calls=m["calls"],
                         proof=round(1000*m["proof"]), wall=round(1000*m["wall"]),
                         cost=round(1000*m["policy"])))
    require(len(patches)==1,"Changed patch")
    return results, document(arms)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    summary, page = compare(args.folder)
    if args.replay:
        args.replay.write_text(page)
    print(json.dumps(summary,indent=2))
