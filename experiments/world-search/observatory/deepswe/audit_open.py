"""Cross-check the open policy controls without invoking their programs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from audit_finished import journal
from audit_incremental import continuations
from check_grader import require
from open_control import CASES, COMPOSE, GOAL, REVISED, responses
from pilot import client
from pilot_metrics import read


def verify(folder, case):
    script = responses(case)
    require(read(folder/"replies.json")==script, "Script changed")
    result = read(folder/"result.json")
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]

    agent = client("ddb", assembly="open")
    proposals = [("goal",agent.initial), ("architect",script["architect"][0]["text"])]
    if case in ("revise","compose"):
        proposals.append(("left",COMPOSE if case=="compose" else REVISED))
    orders = events("order")
    require([(r["role"],r["source"]) for r in orders if r["source"] is not None]==proposals
            and result["revisions"]==len(proposals)-1, "Unrequested program replacement")
    winner = {"signal":"tool","compose":"tool","recover":"tool","revise":"right"}.get(case,"left")
    calls = events("model_request")
    expected = ["architect","left"]
    if case=="compose":
        expected.extend(["right","late"])
    if case!="direct":
        expected.append(winner)
    expected.append(winner)
    if case=="recover":
        expected = ["architect","left","left","right","right","tool","tool"]
    if case=="roster":
        expected = ["architect","left","right","tool","late","left"]
    require([c["role"] for c in calls]==expected and len(calls)==result["calls"], "Wrong allocation")
    public = [dict(id=1,ms=0,source="session",kind="open")]
    labels = {"signal":[("left","violet")],"compose":[("right","assist")],
              "other":[("left","refutation")]}
    require([(e["role"],e["name"]) for e in events("signal")]==labels.get(case,[]), "Wrong label")
    denied = case=="recover"
    require(len(events("backjump"))==len(events("pruned"))==int(denied),
            "Missing conflict or unverified label treated as proof")
    if denied:
        jump, = events("backjump")
        skip, = events("pruned")
        failed = events("checked")[0]
        require(not failed["passed"] and failed["role"]==jump["role"]=="left"
                and jump["supports"]==1 and skip["role"]=="right"
                and failed["digest"]==jump["digest"]==skip["digest"]!=result["patch"]
                and failed["seconds"]<jump["seconds"]<skip["seconds"], "Wrong duplicate or explanation")
    require([r["role"] for r in events("intent") if r["action"]=="yield"]==
            (["left"] if case=="yield" else []), "Unexpected yield")
    active = None
    guide = None
    pending = []
    remaining = 24
    previous = {}
    seen = set()
    for row in rows:
        kind,role = row["kind"],row["role"]
        require(row["after"]==previous.get(role) and row["id"] not in seen, "Broken role history")
        previous[role] = row["id"]
        seen.add(row["id"])
        if kind=="signal":
            public.append(dict(id=len(public)+1,source=role,kind="signal-"+row["name"]))
        if kind in ("backjump","pruned"):
            public.append(dict(id=len(public)+1,source=role,kind="refutation" if kind=="backjump" else kind))
        if kind=="order":
            d = row["decision"]
            require(not pending and d["status"]=="scheduled" and not d.get("trials"),
                    "Unexpected order or forced comparison")
            active = row["source"] or active
            timeline = d["observations"]["timeline"]
            require(len(timeline)==len(public) and timeline==row["observations"]["timeline"],
                    "Observation count changed")
            for x,y in zip(public,timeline,strict=True):
                x.setdefault("ms",y["ms"])
                require(x==y,"Worker label lost or promoted to evidence")
            pending = [g["request"] for g in d["issued"]]
            remaining -= len(pending)
            require(d["remaining"]==remaining and d["observations"]["refutations"]==
                    sum(e["kind"]=="refutation" for e in public),
                    "Unexpected charge or conflict")
        if kind=="model_request":
            require(pending and pending.pop(0)==row["lease"], "Unleased request")
            messages = read(folder/(row["id"]+".json"))
            packet = json.loads(messages[2]["content"])
            header = packet.get("board",packet)
            if role=="architect":
                guide = header["guide"]
                require(messages[0]["content"].startswith(agent.author+"\n\n")
                        and '"action":"signal"' in guide and "plan:route" in guide,
                        "Missing author interface")
            require(messages[1]["content"]==GOAL and header["guide"]==guide
                    and header["experiment"]["events"]==public
                    and packet.get("active",packet.get("policy"))==active
                    and header["allocation"]["issued"]==[g["role"] for g in d["issued"]]
                    and header["allocation"]["idle_after"]==d["idle"], "Stale grant or policy")
    require(not pending, "Missing worker request")
    proof, = events("verified")
    require(len(events("checked"))==1+int(denied),"Wrong number of checks")
    checked = events("checked")[-1]
    promoted, = events("promoted")
    patch = (folder/"model.patch").read_bytes()
    require(checked["passed"] and checked["role"]==promoted["role"]==winner
            and checked["digest"]==promoted["digest"]==result["patch"]==sha256(patch).hexdigest()
            and result["product"]==42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and result["support"]==3 and proof["remaining"]==remaining
            and checked["seconds"]<promoted["seconds"]<proof["seconds"]<=result["wall"],
            "Missing proof, answer or verified delivery")
    losers = {"compose":calls[3:4], "roster":calls[2:5]}.get(case, [])
    if case=="roster":
        first = orders[1]["decision"]
        reply = next(r for r in events("model_reply") if r["role"] != "architect")
        require(first["idle"] == 0 and [g["request"] for g in first["issued"]] ==
                [c["lease"] for c in calls[1:5]] and calls[4]["seconds"] < reply["seconds"] and
                first["observations"]["capacity"] == 4, "Expected four concurrent first grants")
    cancelled = proof["proof"]["cancel"]
    retired = [r for r in events("retired") if r["seconds"]>proof["seconds"]]
    require(proof["proof"]=={"status":"verified","premise-count":3,"cancel":cancelled}
            and sorted(cancelled)==sorted(c["lease"] for c in losers)
            and sorted((r["lease"],r["request"]) for r in retired)==
                sorted((c["lease"],c["id"]) for c in losers),
            "Lost withdrawal")
    if case=="compose":
        require(calls[3]["lease"][0]==calls[4]["lease"][0] and
                calls[3]["id"]==events("retired")[0]["request"], "Missing concurrent lease")
    return dict(calls=len(calls), revisions=result["revisions"], winner=winner,
                checks=len(events("checked")), pruned=len(events("pruned")),
                events=len(rows), leases=len(journal_leases(folder)), orders=len(orders),
                first=calls[1]["seconds"], policy=sum(e["elapsed"] for e in orders),
                proof=proof["seconds"], wall=result["wall"])


def journal_leases(folder):
    ledger = [json.loads(s) for s in (folder/"leases.jsonl").read_bytes().splitlines()]
    require(ledger[-1]["idle"]==4 and not ledger[-1]["busy"], "Unsettled leases")
    return ledger


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    root = parser.parse_args().folder
    print(json.dumps({key:verify(root/key,key) for key in CASES},indent=2))
