"""Read the OpenSession control journals and reconcile withdrawal, release and proof."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from alongside_replay import document
from audit_finished import journal
from audit_incremental import continuations
from check_grader import require
from focus_control import DELAY, GOAL, WAKE_MS, program, script, slots
from observe_pilot import project
from pilot import client
from pilot_metrics import read

LABELS = {
    "keep": "Keep the pending worker",
    "switch": "Release and replace",
    "again": "Reuse a released worker",
    "independent": "Preserve an independent request",
    "recover": "Reassign after a failed check",
}
ROLES = ("architect", "left", "right", "tool", "late")


def verify(path, case, *, feedback=True):
    rows = journal(path/"events.jsonl")
    continuations(rows)
    ledger = [json.loads(s) for s in (path/"leases.jsonl").read_text().splitlines()]
    result = read(path/"result.json")
    require(script(case) == read(path/"replies.json"), "Changed script")
    width, switch = slots(case), case != "keep"
    gate = 3 if case == "recover" else 2
    winner = {"again":"left", "recover":"late"}.get(case, "right")
    agent = client("ddb",assembly="open")

    def events(kind):
        return [r for r in rows if r["kind"] == kind]

    def entries(action):
        return [r for r in ledger if r["action"] == action]

    attempts = events("order")
    orders = [r for r in attempts if r["decision"]["status"] == "scheduled"]
    grants = entries("scheduled")
    calls = events("model_request")
    require([e["source"] for e in attempts] == [agent.initial, program(case)]+[None]*(len(attempts)-2)
            and result["revisions"] == 1 and len(grants) == len(orders)
            and len(entries("observed")) == len(attempts), "Unexpected author or order")
    require(all(e["decision"]["status"] in ("consume","scheduled") for e in attempts),
            "Failed allocation")
    expected = ["architect","left"] + {
        "independent": ["right","tool","tool","right"],
        "recover": ["right","right","tool","late","tool","late"],
    }.get(case, [winner,winner])
    require([e["role"] for e in calls] == expected and result["calls"] == len(expected), "Wrong workers")
    issued = [item["request"] for e in orders for item in e["decision"]["issued"]]
    require(issued == [e["lease"] for e in calls], "Request outside its grant")
    require([e["seq"] for e in ledger] == list(range(len(ledger))) and
            [e["ms"] for e in ledger] == sorted(e["ms"] for e in ledger), "Discontinuous lease history")
    aliases = dict(zip(ROLES, ledger[0]["roles"]))

    def alias(lease):
        turn, role = lease
        return [turn, aliases[role]]

    left = calls[1]["lease"]
    require(left == [5,"left"] and len(entries("retired")) == len(events("retired")) == int(switch),
            "Wrong retirement count")
    charged = 0
    for entry in ledger:
        charged += len(entry["issued"])
        require(entry["remaining"] == 24-charged and entry["capacity"] == width
                and len(entry["busy"]) <= width and entry["idle"] == width-len(entry["busy"])
                and all(r in entry["busy"] for r in entry["draining"]), "Capacity or charge mismatch")
    require(charged == len(calls) and len(entries("accepted")) == charged-int(switch)
            and ledger[-1]["action"] == "verified" and ledger[-1]["sealed"]
            and not ledger[-1]["busy"], "Unsettled request")

    views = {}
    for i,(order,grant) in enumerate(zip(orders,grants,strict=True)):
        d = order["decision"]
        b = d["observations"]
        turn = b["turn"]
        before = ledger[grant["seq"]-1]
        workers = [item["role"] for item in d["issued"]]
        stops = [left] if switch and i == gate else []
        require(d["cancel"] == stops and grant["cancel"] == list(map(alias,stops))
                and grant["draining"] == list(map(alias,stops)) and grant["version"] == turn
                and grant["remaining"] == d["remaining"] and d["idle"] == grant["idle"]
                and d["offer"]["credits"] == workers and grant["issued"] == [[turn,aliases[r]] for r in workers]
                and grant["proposal"]["team"] == [aliases[r] for r in d["offer"]["team"]]
                and before["action"] == "observed" and len(before["busy"]) == b["busy"]
                and [aliases[r] for r in b["roster"]["running"]] == [r for _,r in before["busy"]]
                and b["capacity"] == width and b["draining"] == 0, "Decision and lease disagree")
        view = dict(capacity=width, busy_before=b["busy"], running_before=b["roster"]["running"],
                    draining_before=0, issued=workers, idle_after=d["idle"])
        if stops and feedback:
            view["withdrawn_now"] = ["left"]
        views[turn] = (view,b["timeline"])
    timeline = [dict(id=1, ms=0, source="session", kind="open")]
    labels = {"timer":"timer", "backjump":"refutation", "pruned":"pruned", "signal":"signal-obsolete"}
    if feedback:
        labels["retired"] = "retired"
    for row in rows:
        kind = row["kind"]
        if kind in labels:
            timeline.append(dict(id=len(timeline)+1, kind=labels[kind],
                                 source="session" if kind=="timer" else row["role"]))
        if kind=="order":
            actual = row["observations"]["timeline"]
            for a,w in zip(actual,timeline,strict=True):
                w.setdefault("ms",a["ms"])
            require(actual == timeline and row["decision"].get("observations",{}).get("timeline",actual)==actual,
                    "Unexpected feedback")
    replies = {e["request"]:e for e in events("model_reply")+events("retired")}
    require(len(replies)==len(calls)==len(events("model_reply"))+len(events("retired")), "Duplicate receipt")
    for call,context in zip(calls, events("context"),strict=True):
        uid, role = call["id"],call["role"]
        reply = replies[uid]
        messages = read(path/(uid+".json"))
        packet = json.loads(messages[2]["content"])
        board = packet.get("board",packet)
        view, timeline = views[call["lease"][0]]
        require(context["request"]==uid and role==call["lease"][1]==reply["role"]
                and call["lease"]==reply["lease"] and call["seconds"]<=context["seconds"]<=reply["seconds"]
                and messages[1]["content"]==GOAL and "plan:focus" in board["guide"]
                and packet.get("active",packet.get("policy"))==(agent.initial if role=="architect" else program(case))
                and board["allocation"]==view and board["experiment"]["events"]==timeline,
                "Incorrect worker feedback or request link")

    require(len(events("timer"))==len(entries("wake"))==int(case!="recover"), "Wrong timer count")
    if case!="recover":
        tick, = events("timer")
        wake, = entries("wake")
        require(tick["turn"]==grants[1]["version"] and tick["delay"]==WAKE_MS
                and wake["ms"]-grants[1]["ms"] >= WAKE_MS-1 and wake["busy"]==grants[1]["busy"]
                and calls[1]["seconds"] < tick["seconds"] < orders[gate]["seconds"], "Early or unrelated timer")

    old = replies[calls[1]["id"]]
    if case!="recover":
        require(old["seconds"]-calls[1]["seconds"] >= DELAY, "Missing controlled hold")
    if switch:
        retired, = entries("retired")
        stopped = grants[gate]
        require(old["kind"]=="retired" and "result" not in old and "usage" not in old
                and not events("signal") and retired["receipt"]==alias(left)
                and retired["seq"]==stopped["seq"]+1 and retired["remaining"]==stopped["remaining"]
                and retired["idle"]==stopped["idle"]+1==1 and not retired["draining"]
                and alias(left) in stopped["busy"] and alias(left) not in retired["busy"]
                and orders[gate]["seconds"] < old["seconds"] < orders[gate+1]["seconds"],
                "Premature release or exposed obsolete result")
        replacement = {"again":"left","switch":"right","independent":"tool","recover":"late"}[case]
        next_grant, = orders[gate+1]["decision"]["issued"]
        require(next_grant["role"]==replacement and next_grant["request"]!=left,
                "No fresh request after release")
    else:
        signal, = events("signal")
        require(old["kind"]=="model_reply" and signal["role"]=="left" and signal["name"]=="obsolete"
                and old["seconds"] < signal["seconds"] < orders[gate+1]["seconds"], "Lost valid signal")
    checks = events("checked")
    if width==2:
        failed, good = checks
        jump, = events("backjump")
        require(failed["passed"] is False and failed["role"]==jump["role"]==
                ("tool" if case=="independent" else "right") and jump["supports"]==1
                and failed["digest"]==jump["digest"]!=good["digest"]
                and failed["seconds"] < jump["seconds"] < good["seconds"], "Wrong backjump")
        if case=="recover":
            repeat, = events("pruned")
            require(repeat["role"]=="tool" and repeat["digest"]==failed["digest"]
                    and jump["seconds"] < orders[gate]["seconds"] < calls[4]["seconds"] < old["seconds"]
                    < calls[5]["seconds"] < repeat["seconds"] < replies[calls[5]["id"]]["seconds"],
                    "Duplicate or peer was lost")
        else:
            require(not events("pruned") and calls[2]["seconds"] < old["seconds"] < jump["seconds"]
                    < replies[calls[2]["id"]]["seconds"], "Independent peer did not survive")
    else:
        good, = checks
        require(not events("backjump") and not events("pruned"), "Unexpected conflict")

    proof, = events("verified")
    promoted, = events("promoted")
    patch = (path/"model.patch").read_bytes()
    require(result["patch"]==good["digest"]==promoted["digest"]==sha256(patch).hexdigest()
            and result["product"]==42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and good["passed"] is True and good["role"]==promoted["role"]==winner and result["support"]==3
            and proof["proof"]==dict(status="verified",cancel=[],**{"premise-count":3})
            and good["seconds"] < promoted["seconds"] < proof["seconds"] <= rows[-1]["seconds"] < result["wall"]
            and proof["remaining"] == ledger[-1]["remaining"], "Proof or promotion mismatch")
    return rows, dict(calls=len(calls), slots=width, leases=len(ledger), orders=len(orders), attempts=len(attempts),
                      decision=orders[gate]["seconds"], receipt=old["seconds"], next=orders[gate+1]["seconds"],
                      policy=sum(e["elapsed"] for e in attempts), proof=proof["seconds"], wall=result["wall"])


def compare(root):
    arms, results, patches = [], {}, set()
    for case,label in LABELS.items():
        rows,result = verify(root/case,case)
        patches.add((root/case/"model.patch").read_bytes())
        events = project([{k:v for k,v in row.items() if k != "usage"} for row in rows],0)
        # Embed only the source already matched to the local script.
        for event,raw in zip((e for e in events if e["k"]=="order"),
                             (r for r in rows if r["kind"]=="order"),strict=True):
            if raw["source"] is not None:
                event["source"] = raw["source"]
        result["stop_event"] = next((i for i,e in enumerate(events,1) if e.get("stops")),None)
        arms.append(dict(pair=len(arms)+1, label=label, client="ddb", events=events, calls=result["calls"],
                         proof=round(1000*result["proof"]), wall=round(1000*result["wall"]),
                         cost=round(1000*result["policy"])))
        results[case] = result
    require(len(patches)==1, "Changed patch across controls")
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
