"""Audit scripted timer cases without executing the recorded programs."""
import argparse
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
from timer_control import ALARM_MS, DELAY, GOAL, program, responses
import tool_timer_control as tool

LABELS = {
    "wait": "Delayed · Wait for Left",
    "early": "Prompt · Left replies first",
    "keep": "Delayed · Keep Left",
    "recover": "Refutation · Keep independent work",
    "expand": "Delayed · Invite Right",
}


TOOL_LABELS = {
    "wait": "Tool · No timer",
    "early": "Tool · Prompt output",
    "keep": "Tool · Keep waiting",
    "replace": "Tool · Worker replaces timer",
    "expand": "Tool · Invite Right",
}


def verify_tools(case, events, orders, grants, wakes, ticks, armed, winner):
    """Track the original shell across the wake, including a zero-grant replacement."""
    receipts = events("receipt")
    counts = [e["value"] for e in receipts if e["op"] == "grants"]
    clock = [e for e in receipts if e["op"] == "timer"]
    require(counts == [len(grants[i]["issued"]) for i in armed] and
            [i for i,e in enumerate(r for r in receipts if r["op"] == "order")
             if e["value"] == "timed"] == armed and len(clock) == int(bool(armed))
            and all(e["role"] == "@clock" and e["value"] is (case != "early") for e in clock),
            "Clock or grant count changed")
    for i in armed:
        delay = 30000 if case == "replace" and i == 1 else tool.CHECK_MS
        require(orders[i]["decision"]["wake-ms"] == grants[i]["proposal"]["wake-ms"] == delay,
                "Changed opening delay")
    launches = events("launched")
    require([e["role"] for e in launches] == (["left",winner] if winner != "left" else ["left"]),
            "Duplicated or missing command")
    first = launches[0]["seconds"]
    shell, = [e for e in events("effect") if e["role"] == "left" and e["instruction"]["op"] == "shell"]
    arrived, = [e for e in events("arrived") if e["role"] == "left"]
    output, = events("output")
    require(shell["seconds"] <= first < arrived["seconds"] and output["role"] == winner and output["exit"] == 0,
            "Wrong command result")
    if wakes:
        i = armed[-1]
        start, wake = grants[i], wakes[0]
        alarm, = events("timer")
        require(start["version"] == alarm["turn"] == (8 if case == "replace" else 5)
                and alarm["delay"] == tool.CHECK_MS and wake["ms"]-start["ms"] >= tool.CHECK_MS-1
                and wake["seq"] == start["seq"]+(1 if case == "replace" else 2)
                and wake["version"] == 6+(2 if case == "replace" else 0)
                and not wake["busy"] and not wake["issued"] and not wake["cancel"]
                and wake["remaining"] == start["remaining"] == 22 and wake["idle"] == 4
                and first < alarm["seconds"] < ticks[0]["seconds"] < orders[i+1]["seconds"] < arrived["seconds"]
                and dict(ticks[0]["pending"]).get("left") == shell["ticket"],
                "Wake changed owner, credit or pending tool")
    if winner != "left":
        cut, = events("withdraw")
        stop, = events("release-requested")
        require(cut["role"] == stop["role"] == "left" and cut["ticket"] == shell["ticket"]
                and cut["op"] == "shell" and stop["busy"] and output["seconds"] < events("checked")[0]["seconds"]
                < cut["seconds"] < stop["seconds"] <= arrived["seconds"] < first+tool.DELAY,
                "Late result escaped withdrawal")
    else:
        end, = [e for e in receipts if e["op"] == "shell"]
        require(not events("withdraw") and end["ticket"] == shell["ticket"] and
                arrived["seconds"] < output["seconds"] < end["seconds"] < orders[-1]["seconds"],
                "Tool result lost")
        if case == "early":
            require(output["seconds"]-orders[1]["seconds"] < tool.CHECK_MS/1000, "Slow early output")
        else:
            require(arrived["seconds"]-first >= tool.DELAY, "Missing controlled delay")


def verify(path, case, *, tools=False):
    return verify_script(path, case, tools=tools, source=tool.policy(case) if tools else program(case),
                         script=tool.script(case) if tools else responses(case))


def verify_script(path, case, *, tools, source, script, helper="right", alarm_ms=ALARM_MS):
    rows = journal(path/"events.jsonl")
    continuations(rows)
    ledger = journal_leases(path)
    result = read(path/"result.json")
    require(read(path/"replies.json") == script, "Wrong script")

    def events(kind):
        return [r for r in rows if r["kind"] == kind]

    fired = case in ("expand", "keep", "recover", "replace")
    winner = helper if case in ("expand", "replace") else "left"
    expected = ["architect", "left"] + {
        "keep": [None, "left"], "expand": [helper, helper],
        "replace": [None, "right", "right"],
        "recover": ["right", "right", "tool", "tool", None, "left"],
    }.get(case, ["left"])
    calls = events("model_request")
    orders = events("order")
    grants = [e for e in ledger if e["action"] == "scheduled"]
    require(len(orders) == len(expected) == len(grants) and result["calls"] == len(calls)
            and result["revisions"] == 1+int(case == "replace"), "Grant or call count")
    agent = client("ddb", assembly="open")
    sources = [("goal",agent.initial), ("architect",source)]
    if case == "replace":
        sources.append(("left",tool.policy("expand")))
    require([(e["role"],e["source"]) for e in orders] == sources+[("goal",None)]*(len(orders)-len(sources)),
            "Wrong author program")
    armed = [] if case == "wait" else list(range(1,len(sources)))
    require([i for i, e in enumerate(orders) if e["decision"].get("alarm")] == armed, "Unrequested timer")
    alarms = events("timer")
    wakes = [e for e in ledger if e["action"] == "wake"]
    ticks = [e for e in events("receipt")
             if (e["op"] == "arrival" and e["value"] is False)
             or (e["op"] == "timer" and e["role"] == "@clock" and e["value"] is True)]
    require(len(alarms) == len(wakes) == len(ticks) == int(fired), "Wrong timer count")
    if tools:
        verify_tools(case, events, orders, grants, wakes, ticks, armed, winner)
    elif fired:
        start, wake = grants[1], wakes[0]
        require(wake["version"] == start["version"] == alarms[0]["turn"] == 5
                and alarms[0]["delay"] == start["proposal"]["wake-ms"] == alarm_ms
                and wake["ms"]-start["ms"] >= alarm_ms-1 and wake["seq"] == start["seq"]+1
                and wake["busy"] == start["busy"] == [[5,"W2"]]
                and wake["remaining"] == start["remaining"] == 22
                and not wake["issued"] and not wake["cancel"]
                and calls[1]["seconds"] < alarms[0]["seconds"] < ticks[0]["seconds"] < orders[2]["seconds"],
                "Timer spent credit, lost work or fired out of order")

    requests, timeline = [], [dict(id=1, ms=0, source="session", kind="open")]
    current = 0
    aliases = dict(zip(("architect","left","right","tool","late"), ledger[0]["roles"]))
    for e in rows:
        if e["kind"] in ("timer", "backjump", "pruned"):
            sender, label = {"timer":("session","timer"), "backjump":("right","refutation"),
                             "pruned":("tool","pruned")}[e["kind"]]
            timeline.append(dict(id=len(timeline)+1, source=sender, kind=label))
        if e["kind"] != "order":
            continue
        d, lease, who = e["decision"], grants[current], expected[current]
        obs = d["observations"]
        turn = obs["turn"]
        held = fired and current >= 2 and (winner != "left" or current < len(orders)-1)
        running = ["left"] if held and not tools else []
        if tools and current:
            ready = ["right","tool","late"]
            if held and current == len(orders)-1:
                # The worker returning from its own shell is ready first.
                ready = [winner] + [role for role in ready if role != winner]
            require(obs["roster"]["ready"] == (ready if held else ["left",*ready]), "Wrong tool occupancy")
        roles = [who] if who else []
        requests.extend([turn, role] for role in roles)
        require(d["status"] == "scheduled" and lease["version"] == turn and
                lease["issued"] == [[turn, aliases[r]] for r in roles] and
                d["issued"] == [dict(role=r, request=[turn,r]) for r in roles] and
                d["offer"]["credits"] == roles and d["offer"]["team"] == running+roles and
                obs["roster"]["running"] == running and d["remaining"] == lease["remaining"] == 24-len(requests)
                and lease["idle"] == d["idle"] == 4-len(running)-len(roles)
                and not d["cancel"] and lease["wake"] is (current >= len(sources)), "Lease mismatch")
        for actual, want in zip(obs["timeline"], timeline, strict=True):
            want.setdefault("ms", actual["ms"])
        require(obs["timeline"] == e["observations"]["timeline"] == timeline, "Stale timer or evidence")
        current += 1

    require([e["lease"] for e in calls] == requests, "Wrong launch")
    replies = {e["request"]:e for e in events("model_reply")+events("retired")}
    require(len(replies) == len(calls) == len(events("model_reply"))+len(events("retired")),
            "Missing or duplicate terminal receipt")
    for call, context in zip(calls, events("context"), strict=True):
        uid, role = call["id"], call["role"]
        reply = replies[uid]
        order, = [e for e in orders if e["decision"]["observations"]["turn"] == call["lease"][0]]
        d = order["decision"]
        messages = read(path/(uid+".json"))
        packet = json.loads(messages[2]["content"])
        board = packet.get("board", packet)
        require(role == call["lease"][1] == reply["role"] and context["request"] == uid
                and reply["lease"] == call["lease"] and call["seconds"] <= context["seconds"] <= reply["seconds"]
                and messages[1]["content"] == GOAL and "plan:after" in board["guide"]
                and packet.get("active",packet.get("policy")) ==
                next(e["source"] for e in reversed(orders[:orders.index(order)+1]) if e["source"] is not None)
                and board["experiment"]["events"] == d["observations"]["timeline"]
                and board["allocation"]["running_before"] == d["observations"]["roster"]["running"]
                and board["allocation"]["issued"] == [role], "Missing author, feedback or receipt")
    proof, = events("verified")
    left = replies[calls[1]["id"]]
    lag = left["seconds"] - calls[1]["seconds"]
    if tools:
        require(left["seconds"] < events("launched")[0]["seconds"], "Tool started before reply")
    elif case == "early":
        require(lag < alarm_ms/1000, "Slow early reply")
    elif case != "recover":
        require(lag >= DELAY, "Missing delay")
    cancelled = [[5, "left"]] if case == "expand" and not tools else []
    require(len(events("retired")) == len(cancelled)
            and (not cancelled or (left["kind"] == "retired" and left["seconds"] > proof["seconds"]
                                   and ledger[-1]["action"] == "retired" and "result" not in left)),
            "Lost retirement")
    checked = events("checked")
    if case == "recover":
        bad, good = checked
        jump, = events("backjump")
        duplicate, = events("pruned")
        require(not bad["passed"] and bad["role"] == jump["role"] == "right" and jump["supports"] == 1
                and duplicate["role"] == "tool" and bad["digest"] == jump["digest"] == duplicate["digest"]
                and bad["digest"] != good["digest"] and
                bad["seconds"] < jump["seconds"] < duplicate["seconds"] < left["seconds"] < good["seconds"],
                "Missing selective backjump or redundant check")
    else:
        good, = checked
        require(not events("pruned") and not events("backjump"), "Unexpected rejection")
    patch = (path/"model.patch").read_bytes()
    promoted, = events("promoted")
    require(result["patch"] == good["digest"] == promoted["digest"] == sha256(patch).hexdigest()
            and result["product"] == 42 and patch.endswith(b"@@ -0,0 +1 @@\n+42\n")
            and good["passed"] and good["role"] == promoted["role"] == winner and result["support"] == 3
            and proof["proof"] == {"status":"verified","premise-count":3,"cancel":cancelled}
            and ledger[-1]["sealed"] and ledger[-1]["remaining"] == proof["remaining"] == 24-len(calls)
            and good["seconds"] < promoted["seconds"] < proof["seconds"] <= rows[-1]["seconds"] < result["wall"],
            "Proof or retirement mismatch")
    return rows, dict(calls=len(calls), leases=len(ledger), orders=len(orders), first=calls[1]["seconds"],
                      left_end=left["seconds"], proof=proof["seconds"], wall=result["wall"],
                      alarm=alarms[0]["seconds"] if alarms else None,
                      policy=sum(e["elapsed"] for e in orders))


def compare(root, *, tools=False):
    return replay_cases(root, TOOL_LABELS if tools else LABELS,
                        lambda path, case: verify(path, case, tools=tools))


def replay_cases(root, labels, audit):
    arms, results, patches = [], {}, set()
    for case, label in labels.items():
        rows, result = audit(root/case, case)
        patches.add((root/case/"model.patch").read_bytes())
        events = project([{k:v for k,v in row.items() if k != "usage"} for row in rows], 0)
        for event, raw in zip((e for e in events if e["k"] == "order"),
                              (r for r in rows if r["kind"] == "order"), strict=True):
            if raw["source"] is not None:
                event["source"] = raw["source"]
        result["timer_event"] = next((i for i,e in enumerate(events,1) if e["k"] == "timer"), None)
        results[case] = result
        arms.append(dict(pair=len(arms)+1, label=label, client="ddb", events=events, calls=result["calls"],
                         proof=round(1000*result["proof"]), wall=round(1000*result["wall"]),
                         cost=round(1000*result["policy"])))
    require(len(patches) == 1, "Different promoted patches")
    return results, document(arms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--tools", action="store_true", help="Audit the delayed tool controls")
    args = parser.parse_args()
    summary, page = compare(args.folder, tools=args.tools)
    if args.replay:
        args.replay.write_text(page)
    print(json.dumps(summary, indent=2))
