"""Read the supervised pilot from outside the solve. Publish only bounded data.

The private controller and evidence archive are never served. The site's two
existing files are enough for navigation and a read-only, scrub-able replay.
"""
import argparse
from collections import deque
import fcntl
import json
import math
import os
from pathlib import Path
import re
import select
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from matched import DEEPSWE_HORIZONS, deepswe_comparison

ROLES = ("goal", "collector", "architect", "left", "right", "tool", "late",
         "review-left", "review-right", "review-tool", "review-late", "autolith")
CLIENTS = ("ddb", "autolith")
FAULTS = ("cut-action", "invalid-action", "rejected-plan")
PUBLIC = ("opening", "opened", "launched", "snapshot", "backjump", "pruned", "promoted",
          "released", "removed", "unverified", "interrupted", "submitted")
RECEIPTS = ("base","split","order","grants","arrival","opening","shell","execute",
            "intent","timer","snapshot","check","refuted","pruned","retain","publish")


def require(ok):
    if not ok:
        raise ValueError("Unexpected pilot record")


def count(n, low=0):
    require(type(n) is int and low <= n <= 2**40)
    return n


def ms(t):
    require(type(t) in (float,int) and math.isfinite(t) and 0 <= t < 10**6)
    return round(t*1000)


def choose(value, pool):
    require(value in pool)
    return pool[pool.index(value)]


def decision_clock(clock):
    require(isinstance(clock, dict) and set(clock) == {"elapsed-ms","remaining-ms","workers"})
    elapsed = count(clock["elapsed-ms"])
    fields = ("model-ms","tool-ms","last-model-ms","last-tool-ms")
    workers = clock["workers"]
    require(isinstance(workers,dict) and set(workers) <= {"left","right","tool","late","architect"})
    active = []
    for role, times in workers.items():
        require(isinstance(times,dict) and set(times) <= set(fields))
        if role=="architect":
            require(set(times) <= {"model-ms","last-model-ms"})
        require(all(count(n) <= elapsed for n in times.values()))
        if times:
            active.append(dict(r=role, **times))
    return dict(elapsed=elapsed, remaining=count(clock["remaining-ms"]), workers=active)


def read(path):
    if not path.exists():
        return None
    data = path.read_bytes()
    # The supervisor writes JSON with exclusive creation followed by newline.
    return json.loads(data) if data.endswith(b"\n") else None


def records(path):
    if path.exists():
        with path.open("rb") as f:
            for line in f:
                if line.endswith(b"\n"):
                    yield json.loads(line)


def goal_rows(agenda):
    """Keep local task positions and edges. Omit private names, briefs and roles outside the roster."""
    tasks = agenda["tasks"]
    require(type(tasks) is list and 1 <= len(tasks) <= 32)
    positions = {}
    opened, reported = set(agenda["open"]), set(agenda["reported"])
    result = []
    for step in tasks:
        key, needs = step["id"], step["needs"]
        require(type(key) is str and key not in positions and type(needs) is list and
                len(needs) <= 128 and all(k in positions for k in needs))
        state = "reported" if key in reported else "open" if key in opened else "blocked"
        result.append(dict(worker=choose(step["worker"], ROLES), state=state,
                           needs=list(dict.fromkeys(positions[k] for k in needs))))
        positions[key] = len(positions)
    require(opened.isdisjoint(reported) and (opened | reported) <= positions.keys())
    for index, step in enumerate(tasks):
        if "parent" in step:
            owner = positions.get(step["parent"])
            require(owner is not None and index in result[owner]["needs"])
            result[index]["parent"] = owner
    return result


def graph_edit(before, tasks, old_rows, rows):
    """Compare declarations privately. Only local indices enter the feed."""
    prior = {task["id"]: i for i, task in enumerate(before)}
    current = {task["id"]: i for i, task in enumerate(tasks)}
    added, changed, kept, lost = [], [], [], []
    for j, task in enumerate(tasks):
        i = prior.get(task["id"])
        if i is None:
            added.append(j)
        elif before[i] != task:
            changed.append(j)
        elif old_rows[i]["state"] == "reported":
            (kept if rows[j]["state"] == "reported" else lost).append(j)
    removed = [i for key, i in prior.items() if key not in current]
    return dict(added=added, removed=removed, changed=changed, kept=kept, lost=lost)


class SignalLinks:
    """Relate private signal receipts to the eight public observations on a board.

    An intent immediately follows its receipt on the same actor's journal.
    Match new observations in order, then use their stable IDs on repeated
    windows. An incomplete history cannot identify an ambiguous occurrence.
    """
    def __init__(self):
        self.receipts = {}
        self.pending = deque(maxlen=8)
        self.visible = {}
        self.last = 0

    def receipt(self, event):
        self.receipts[event["role"]] = (event.get("id"), event.get("name"))

    def intent(self, event, index):
        role = event["role"]
        ref, label = self.receipts.pop(role, (None, None))
        if (ref is not None and ref == event.get("after") and isinstance(label, str)
                and re.fullmatch(r"[a-z][a-z-]{0,33}", label)):
            self.pending.append((role, "signal-"+label, index))
            return True
        return False

    def on_board(self, timeline):
        if not timeline:
            return []
        require(isinstance(timeline, list) and len(timeline) <= 8 and
                all(isinstance(entry, dict) and isinstance(entry.get("kind"), str) for entry in timeline))
        ids = [count(entry["id"], 1) for entry in timeline]
        require(ids == list(range(ids[0], ids[0]+len(ids))) and ids[-1] >= self.last)
        fresh = [entry for entry in timeline if entry["id"] > self.last
                 and entry["kind"].startswith("signal-")]
        if (ids[0] <= self.last+1 and
                [(x["source"], x["kind"]) for x in fresh] == [(r,k) for r,k,_ in self.pending]):
            for entry, (_, _, action) in zip(fresh, self.pending, strict=True):
                self.visible[entry["id"]] = (entry, action)
        self.pending.clear()
        self.last = ids[-1]
        shown = {}
        for entry in timeline:
            item = self.visible.get(entry["id"])
            if item:
                require(item[0] == entry)
                shown[entry["id"]] = item
        self.visible = shown
        return [action for _, action in shown.values()]


def observation(row):
    """A refutation is archived by the solve owner on behalf of its worker.
    Preserve the archive timestamp and event ID. Never expose its body."""
    if row["kind"]!="archive" or "refutation" not in row:
        return row
    binding = row["refutation"]
    require(row["role"]=="goal" and isinstance(row.get("memory"),str)
            and isinstance(row.get("receipt"),dict) and isinstance(row["receipt"].get("id"),str)
            and isinstance(binding,dict) and set(binding)=={"worker","readers"}
            and isinstance(binding["readers"],list) and binding["worker"] in binding["readers"]
            and all(r in ROLES for r in binding["readers"])
            and len(binding["readers"])==len(set(binding["readers"])))
    return dict(row,kind="evidence",role=choose(binding["worker"],ROLES),
                category="refutation",ref=row["receipt"]["id"],readers=binding["readers"])


def project(journal, offset):
    """Use short local numbers for request links, evidence links and dependencies."""
    requests, evidence, edges, prior = {}, {}, {}, {}
    # Link each independent effect to its own intent, even if another
    # role's activity intervenes. No command, source or tool output leaves.
    commands, proposals, tools = {}, {}, {}
    probes, analyzed = {}, set()
    assignment = None
    selection_time = 0.0
    selection_count = 0
    # A withdrawn receipt stops affecting the search immediately. Physical
    # capacity only returns after the workspace owner confirms release.
    withdrawals, closing, discarded, owners = {}, {}, {}, {}
    armed = None
    active, failures, learned, pruned = set(), {}, {}, {}
    leases, stops = {}, {}
    signals = SignalLinks()
    diagnostics, reserves = {}, {}
    previous_tasks = previous_order = last_jump = None
    active_strategy, strategy_change = [], None
    rescue = failed_wake = None
    connection = restoring = None
    runtime = opened = setup = None
    resumes = {}

    def lease(token):
        require(isinstance(token, list) and len(token) == 2)
        return count(token[0], 1), choose(token[1], ROLES)

    view = []
    for raw in journal:
        e = observation(raw)
        kind, role = e["kind"],e["role"]
        if kind=="receipt" and "elapsed" in e:
            # Only publish completed round trips. Buffer until the next
            # visible event so a growing prefix never changes older rows.
            elapsed = e["elapsed"]
            require(ms(elapsed) <= ms(e["seconds"]))
            key = e.get("op")
            bucket = resumes.setdefault(key if key in RECEIPTS else "other", [0,0,0])
            micros = round(elapsed*1_000_000)
            bucket[0] += 1
            bucket[1] += micros
            bucket[2] = max(bucket[2],micros)
        if (assignment is not None and kind=="receipt" and role=="architect"
                and e.get("op")=="opening" and "elapsed" in e):
            ms(e["elapsed"])
            selection_time += e["elapsed"]
            selection_count += 1
        if kind in ("effect","receipt","archive","preparing","mounts"):
            continue
        if kind == "withdraw" and e.get("op") != "shell":
            continue
        if role not in ROLES:
            continue
        if kind == "runtime" and "elapsed" in e:
            runtime = ms(e["elapsed"])
            continue
        if kind == "preparation" and role == "goal":
            setup = e.get("timing")
            continue
        if kind == "opening" and role == "goal" and "timing" in e:
            timing = e["timing"]
            if isinstance(timing, dict) and {"configure","prepare","sample"} <= timing.keys():
                opened = (len(view), ms(sum(count(timing[k]) for k in ("configure","prepare","sample"))/1e9))
        if kind == "signal":
            signals.receipt(e)
            continue
        row = dict(t=ms(offset+e["seconds"]), r=choose(role,ROLES))
        if role in prior:
            row["previous"] = prior[role]
        if kind=="order":
            d=e["decision"]
            row.update(k="order",status=choose(d["status"],("scheduled","invalid","consume","exhausted")),
                       granted=[choose(v["role"],ROLES) for v in d.get("issued",[])],
                       cancel=len(d.get("cancel",[])), cost=ms(e["elapsed"]))
            # Link decisions without copying a private label, validator
            # diagnostic or strategy into the public replay.
            if "recoverable" in d:
                require(d["status"]=="invalid" and role=="goal" and not row["granted"]
                        and not row["cancel"] and rescue is not None and failed_wake is None
                        and count(d["recoverable"])==rescue[0])
                row["rescueFrom"] = rescue[1]
                failed_wake = len(view)
            if "reentry" in d:
                require(d["status"] in ("scheduled","invalid") and role=="goal"
                        and failed_wake is not None and "recoverable" not in d
                        and count(d["reentry"])==rescue[0]
                        and count(d.get("observations",{}).get("resume-at"))==rescue[0])
                row.update(failedWake=failed_wake,rescueFrom=rescue[1])
                rescue = failed_wake = None
            if "rescue" in d:
                require(d["status"]=="scheduled" and count(d["rescue"])<=65535)
            if d["status"] == "scheduled":
                rescue = failed_wake = None
                # The input budget distinguishes review of earlier calls from
                # the order that spent the last grant. Never copy credit names.
                budget = d.get("observations", {}).get("remaining")
                if budget is not None and count(budget) == 0:
                    credits = d.get("offer", {}).get("credits")
                    require(count(d.get("remaining")) == 0 and d.get("issued") == []
                            and isinstance(credits, list))
                    row["atLimit"] = len(credits)
                if "rescue" in d:
                    rescue = (d["rescue"],len(view))
                    row["guarded"] = True
                if "outputs" in d:
                    caps = {}
                    for item in d["outputs"]:
                        worker = choose(item["role"],ROLES)
                        limit = count(item["tokens"],1)
                        require(worker not in caps and worker in d["offer"]["credits"] and limit<131072)
                        caps[worker] = limit
                    row["outputLimits"] = {r:caps[r] for r in row["granted"] if r in caps}
                armed = None
                timeline = d.get("observations", {}).get("timeline")
                visible = signals.on_board(timeline)
                if visible:
                    row["signalActions"] = visible
                # The policy can see the failure and measured costs. The
                # diagnostic body still belongs to the individual worker.
                notices = []
                for entry in timeline or ():
                    link = diagnostics.get(entry["id"])
                    if link is not None or entry["kind"] in FAULTS:
                        require(link is not None and (entry["source"],entry["kind"])==link[:2])
                        stats = view[link[2]].get("generation",{})
                        require(set(entry)=={"source","kind","ms","id"} | set(stats)
                                and all(count(entry[k])==n for k,n in stats.items()))
                        notices.append(link[2])
                if notices:
                    row["diagnostics"] = notices
                phases = d.get("phases-ns") or {}
                if "extend" in phases:
                    elapsed = count(phases["extend"])
                    row["wakeMs"] = ms(elapsed/1e9)
                    if "connect" in phases:
                        connect_ns = count(phases["connect"])
                        require(connect_ns <= elapsed)
                        if connect_ns:
                            row["connectMs"] = ms(connect_ns/1e9)
                            connection = len(view)
                        else:
                            require(d.get("reused") is True)
                            row["connected"] = True
                            if connection is not None:
                                row["connectedAt"] = connection
                if not d.get("resample") or "connect" not in phases:
                    connection = None
                # Source and brief contents are private. Compare the full
                # action history locally. Retention alone proves no gain.
                if "brief" in d:
                    require(isinstance(d["brief"], dict) and 1 <= len(d["brief"]) <= 12)
                    row["briefed"] = True
                if "trials" in d:
                    require(isinstance(d["trials"], list) and 1 <= len(d["trials"]) <= 12)
                    row["trialCount"] = len(d["trials"])
                    # A proposal alone cannot establish that an experiment ran.
                    # Bind the direct monitor's trial groups to earlier tools.
                    through = d.get("observations",{}).get("measurements",{}).get("save-clock",[0])[0]
                    tests = [entry for entry in timeline or () if entry["kind"]=="probe"
                             and entry["id"]>through and entry["exit"] in (0,1)]
                    if tests and d.get("resample") and role=="goal" and not e.get("source"):
                        groups = [[x["source"] for x in tests if x["exit"]==code] for code in (0,1)]
                        require(d["trials"]==groups)
                        row["tested"] = []
                        for item in tests:
                            token = count(item["id"],1)
                            require(token in probes and token not in analyzed)
                            index = probes[token]
                            require((view[index]["r"],view[index]["exit"])==(item["source"],item["exit"]))
                            analyzed.add(token)
                            row["tested"].append(index)
                        del row["trialCount"]
                if strategy_change is not None:
                    row["priorStrategy"] = strategy_change
                if "retained" in d:
                    actions = d["retained"]
                    require(isinstance(actions, list) and len(actions) <= 16)
                    if actions != active_strategy:
                        active_strategy, strategy_change = actions, len(view)
                        row["strategySize"] = len(actions)
                if d.get("cancel"):
                    row["stops"] = []
                    for token in d["cancel"]:
                        request = leases.get(lease(token))
                        require(request in active and request not in stops)
                        row["stops"].append(request)
                        stops[request] = len(view)
                if "idle" in d and "capacity" in d.get("observations", {}):
                    capacity = count(d["observations"]["capacity"])
                    idle = count(d["idle"])
                    require(idle <= capacity)
                    row.update(capacity=capacity, idle=idle)
            if "clock" in d.get("observations", {}):
                row["clock"] = decision_clock(d["observations"]["clock"])
            if "from-sample" in d:
                require(d["from-sample"] is True and d.get("alarm") is True)
                row["fromSample"] = True
            if "await-idle" in d:
                require(d["await-idle"] is True and d.get("alarm") is True)
                row["awaitIdle"] = True
            if "alarm" in d:
                require(d["status"] == "scheduled" and d["alarm"] is True)
                delay = count(d["wake-ms"], 1)
                require(delay <= 7200000)
                armed = (count(d["observations"]["turn"], 1), delay, len(view))
                row["alarm"] = delay
            if "renewed" in d:
                require(type(d["renewed"]) is bool)
                row["renewed"] = d["renewed"]
            if "preparation" in d:
                prep = d["preparation"]
                require(isinstance(prep, dict) and type(prep.get("reserved", False)) is bool)
                row["startup"] = dict(reserved=prep.get("reserved", False),
                                      wait=ms(count(prep["startup-ns"])/1e9),
                                      library=ms(count(prep["prepared-ns"])/1e9))
                if "restore-ns" in prep or "restore-wait-ns" in prep:
                    # pooled-query! can also restore accepted history on a
                    # cold launch. Only a prefetched worker carries :reserved.
                    require("reserved" not in prep or prep["reserved"] is True)
                    row["startup"].update(restore=ms(count(prep.get("restore-ns"))/1e9),
                                          restoreWait=ms(count(prep.get("restore-wait-ns"))/1e9))
                    if restoring is not None and row["startup"]["reserved"]:
                        row["restoredFrom"] = restoring
                restoring = None
            context = d.get("turn-setup", d.get("preparation", {}))
            if "turn-wait-ns" in context or "turns-ns" in context:
                require(isinstance(setup,dict) and setup.get("preparing-turns") is True
                        and "turns-ns" not in setup)
                duration = count(context.get("turns-ns"))
                wait = count(context.get("turn-wait-ns"))
                require(wait <= e["elapsed"] * 1e9)
                row["turnSetup"] = dict(duration=ms(duration/1e9), wait=ms(wait/1e9))
            elif isinstance(setup,dict) and "turns-ns" in setup:
                require("preparing-turns" not in setup)
                row["turnSetup"] = dict(duration=ms(count(setup["turns-ns"])/1e9))
            if "turnSetup" in row:
                details = row["turnSetup"]
                details["port"] = ms(count(setup["open-ns"])/1e9)
                if runtime is not None:
                    details["runtime"] = runtime
                if opened is not None:
                    details["from"], details["program"] = opened
            setup = None
            if "restoring" in d:
                require(d["restoring"] is True and d.get("renewed") is True and d["status"]=="scheduled")
                row["restoring"] = True
                restoring = len(view)
            elif d.get("renewed") is True:
                restoring = None
            if d["status"] == "scheduled":
                if "agenda" in d:
                    row["goals"] = goal_rows(d["agenda"])
                    tasks = d["agenda"]["tasks"]
                    # The same public positions can refer to unrelated
                    # tasks after a revision. Compare full declarations
                    # privately and publish only local indices.
                    if previous_tasks == tasks:
                        before = view[previous_order]["goals"]
                        lost = [j for j, g in enumerate(before)
                                if g["state"]=="reported" and row["goals"][j]["state"]!="reported"]
                        if lost:
                            row.update(withdrawnReports=lost, priorAgenda=previous_order)
                            if last_jump is not None and last_jump > previous_order:
                                row["recentJump"] = last_jump
                    elif previous_tasks is not None:
                        row["graphEdit"] = graph_edit(previous_tasks, tasks, view[previous_order]["goals"],
                                                      row["goals"])
                        row["priorAgenda"] = previous_order
                        if last_jump is not None and last_jump > previous_order:
                            row["recentJump"] = last_jump
                    previous_tasks, previous_order = tasks, len(view)
                else:
                    previous_tasks = previous_order = None
            for name in row["granted"]:
                edges[name]=len(view)
            if role in proposals:
                row["intent"]=proposals.pop(role)
                action = view[row["intent"]]
                if action["k"]=="direct":
                    require(role=="architect" and action.get("proposal") is True
                            and not set(row["granted"]).intersection(action["workers"])
                            and all(r in tools and view[tools[r]].get("intent")==row["intent"]
                                    for r in action["workers"]))
        elif kind=="timer":
            require(role == "goal" and armed is not None and
                    (count(e["turn"], 1), count(e["delay"], 1)) == armed[:2])
            row.update(k="timer", delay=armed[1], origin=armed[2], outstanding=sorted(active))
            order = view[armed[2]]
            if order.get("fromSample") and "clock" in order:
                due = order["clock"]["elapsed"]+armed[1]
                row["lagMs"] = ms(e["seconds"])-due
            if tools:
                row["tools"] = sorted(tools.values())
            armed = None
        elif kind=="model_request":
            require(e["id"] not in requests)
            if "lease" in e:
                token = lease(e["lease"])
                require(token[1] == role and token not in leases)
                leases[token] = len(view)
            requests[e["id"]]=len(view)
            active.add(len(view))
            row.update(k="request",call=len(requests))
            if e.get("purpose")=="consult":
                require(role=="architect" and "lease" in e)
                row["consult"] = True
            if tools:
                row["pendingTools"] = sorted(tools.values())
            if role in edges:
                row["grant"]=edges.pop(role)
                limit = view[row["grant"]].get("outputLimits",{}).get(role)
                if limit is not None:
                    row["outputLimit"] = limit
        elif kind in ("context","model_reply","retired","ignored"):
            request=requests[e["request"]]
            require(view[request]["r"]==role)
            if request in stops:
                require(kind == "retired" and request in active and
                        leases.get(lease(e.get("lease"))) == request)
                row["stop"] = stops[request]
            if kind != "context":
                active.discard(request)
            row.update(k=choose(kind,("context","model_reply","retired","ignored")),
                       request=request,call=view[request]["call"])
            if "outputLimit" in view[request]:
                row["outputLimit"] = view[request]["outputLimit"]
                if kind=="context":
                    require(e["projection"]["reserve"]==row["outputLimit"])
            if kind=="context":
                p=e["projection"]
                if "reserve" in p:
                    reserves[request] = count(p["reserve"],1)
                row.update(tokens=count(p["tokens"]),revision=count(p["version"]),
                           evidence=[evidence[key] for key in p["ids"] if key in evidence],
                           shown=len(p["ids"]),known=len(p.get("observed",[])))
                require(all(role in view[i]["readers"] for i in row["evidence"]
                            if view[i].get("peerNote") or "assignedBy" in view[i]
                            or "refutedBy" in view[i] or "duplicateOf" in view[i]))
                delivered = set()
                for i in row["evidence"]:
                    require(delivered.issuperset(view[i].get("supports",())))
                    delivered.add(i)
            if kind=="model_reply":
                usage=e.get("usage")
                if usage:
                    detail=usage.get("completion_tokens_details") or {}
                    row.update(tokens=count(usage["total_tokens"]),completion=count(usage["completion_tokens"]))
                    if "outputLimit" in row:
                        require(row["completion"]<=row["outputLimit"])
                    if "reasoning_tokens" in detail:
                        row.update(reasoning=count(detail["reasoning_tokens"]))
        elif kind=="verdict" and "limit" in e:
            reply = view[prior[role]]
            require(reply["k"]=="model_reply" and count(e["limit"],1)==reply["outputLimit"])
            status = choose(e["status"],("truncated","invalid","wrong","verified"))
            passed = count(e["passed"])
            require(passed<=9 and (status=="verified")==(passed==9))
            row.update(k="policy-check",status=status,passed=passed)
        elif kind=="direct":
            names = e.get("workers")
            require(role=="architect" and role in prior and view[prior[role]]["k"]=="model_reply"
                    and isinstance(names,list) and 0<len(names)<=4)
            workers = [choose(name,("left","right","tool","late")) for name in names]
            require(len(set(workers))==len(workers) and not any(
                name in commands or name in tools for name in workers))
            row.update(k="direct",workers=workers)
            if "checks" in e:
                checks = e["checks"]
                require(isinstance(checks,list) and checks and all(r in workers and
                        r in e.get("assigned",[]) for r in checks) and len(checks)==len(set(checks)))
                row["checks"] = checks
            if "proposal" in e:
                require(e["proposal"] is True and role not in proposals)
                row["proposal"] = True
                proposals[role] = len(view)
            if "assigned" in e:
                targets = e["assigned"]
                require(isinstance(targets,list) and 0<len(targets)<=len(workers)
                        and all(name in workers for name in targets) and len(set(targets))==len(targets))
                row["assigned"] = targets
            assignment,selection_time,selection_count = len(view),0.0,0
            for name in workers:
                commands[name]=len(view)
        elif kind=="intent":
            name = e["action"]
            # Keep custom continuation names private. The public view can
            # still link the command and its result without publishing code.
            if isinstance(name,str) and re.fullmatch(r"(inspect|share)\+[a-z][a-z-]{0,32}",name):
                base,tag = name.split("+")
                if tag not in ("revise","submit"):
                    name = base+"+custom"
            row.update(k="intent",action=choose(name,(
                "inspect","share","revise","inspect+revise","share+revise",
                "inspect+submit","share+submit","inspect+custom","share+custom",
                "yield","signal","submit","leave","invalid")))
            if row["action"] == "signal":
                require("attached" not in e)
                signals.intent(e, len(view))
            elif "attached" in e:
                # Link the same action to its command or revision and to
                # the boards which actually observed the reported label.
                require(e["attached"] is True and row["action"] not in ("yield","invalid")
                        and signals.intent(e,len(view)))
                row["attached"] = True
            if "note" in e:
                # Only a local index leaves the projector. A previous note
                # from a different role cannot be claimed as this action.
                idx = evidence.get(e["note"])
                require((row["action"]=="signal" or row.get("attached")) and idx is not None and prior.get(role)==idx
                        and view[idx].get("peerNote") and view[idx]["r"]==role)
                row["noteIndex"] = idx
            if row["action"].split("+")[0] in ("inspect","share"):
                if "check" in e:
                    require(e["check"] is True and name=="share" and e.get("attached") is True
                            and "noteIndex" in row and "architect" in view[row["noteIndex"]]["readers"])
                    row["checks"] = [role]
                commands[role]=len(view)
            if row["action"] in ("revise","inspect+revise","share+revise"):
                proposals[role]=len(view)
        elif kind=="launched":
            require(role not in closing and role not in withdrawals)
            row["k"]="launched"
            if role in commands:
                row["intent"]=commands.pop(role)
                if assignment==row["intent"]:
                    # Attach timing to the first actual start. Do not edit an
                    # earlier live event, or include receipt values in the feed.
                    author = view[assignment]["previous"]
                    delay = count(row["t"]-view[author]["t"])
                    if selection_count:
                        require(ms(selection_time)<=delay+1)
                        row["dispatch"] = dict(author=author,delay=delay,
                                               receipts=selection_count,processing=ms(selection_time))
                    assignment = None
            tools[role]=len(view)
        elif kind=="withdraw":
            row["k"]="withdraw"
            if role in tools:
                row["launch"]=tools.pop(role)
                withdrawals[role]=len(view)
        elif kind=="opened":
            row["k"]="opened"
            if "containers" in e:
                owners[role]=e["containers"][role]
        elif kind=="release-requested":
            require(type(e.get("busy")) is bool and role not in closing)
            if role in owners:
                require(e.get("container")==owners[role])
            row.update(k="closing",busy=e["busy"])
            if role in withdrawals:
                require(e["busy"])
                row["withdrawal"]=withdrawals[role]
            closing[role]=len(view)
        elif kind=="arrived" and role in closing:
            begin = closing[role]
            require(view[begin]["busy"] and role not in discarded)
            row.update(k="discard",closeStart=begin,exit=count(e["exit"],-4096))
            discarded[role]=len(view)
        elif kind=="released":
            row["k"]="released"
            if role in owners:
                owner = owners.pop(role)
                require(role not in e["grants"] and role not in e["containers"]
                        and owner not in e["containers"].values())
            if role in closing:
                begin = closing.pop(role)
                require(view[begin]["busy"]==(role in discarded))
                row.update(closeStart=begin,releaseMs=count(row["t"]-view[begin]["t"]))
                if role in discarded:
                    row["discard"]=discarded.pop(role)
                if role in withdrawals:
                    end = withdrawals.pop(role)
                    row.update(withdrawal=end,afterWithdrawalMs=count(row["t"]-view[end]["t"]))
            tools.pop(role,None)
            withdrawals.pop(role,None)
            commands.pop(role,None)
        elif kind=="evidence":
            require(e["ref"] not in evidence)
            evidence[e["ref"]]=len(view)
            row.update(k="evidence",item=len(evidence),readers=[choose(r,ROLES) for r in e["readers"]])
            if e.get("category")=="refutation":
                jump = learned.get(e["ref"])
                require(jump is not None and view[jump]["r"]==role and role in row["readers"])
                row["refutedBy"] = jump
                if e.get("legacy") is True:
                    row["legacy"] = True
            if "duplicate_of" in e:
                key = e["duplicate_of"]
                require(e.get("category")=="diagnostic" and row["readers"]==[role]
                        and isinstance(key,str) and key in learned and key in evidence
                        and evidence[key]<len(view) and view[evidence[key]].get("refutedBy")==learned[key]
                        and role in view[evidence[key]]["readers"] and (role,key) in pruned)
                row.update(duplicateOf=pruned.pop((role,key)),supports=[evidence[key]])
            if "fault" in e or "observation" in e:
                require(e.get("category")=="diagnostic" and row["readers"]==[role])
                fault = choose(e.get("fault"),FAULTS)
                oid = count(e.get("observation"),1)
                require(oid > signals.last and oid not in diagnostics)
                diagnostics[oid] = (role,fault,len(view))
                row["fault"] = fault
                if "generation" in e:
                    require(fault=="cut-action" and role in prior)
                    reply = view[prior[role]]
                    require(reply["k"]=="model_reply" and reply["request"] in reserves)
                    expected = dict(cap=reserves[reply["request"]],completion=reply["completion"])
                    if "reasoning" in reply:
                        expected["reasoning"] = reply["reasoning"]
                    raw = e["generation"]
                    require(isinstance(raw,dict) and set(raw)==set(expected)
                            and all(count(raw[k])==n for k,n in expected.items())
                            and expected.get("reasoning",0)<=expected["completion"]<=expected["cap"]<131072)
                    row.update(generation=expected)
            # A selected destination alone does not imply delivery. Only
            # link a private result for its still outstanding direct tool.
            if e.get("category")=="shell" or "assignment" in e:
                origin = view[tools[role]].get("intent") if role in tools else None
                expected = origin is not None and role in view[origin].get("assigned",[])
                require(e.get("assignment",False) is expected)
                if expected:
                    require(e.get("category")=="shell" and row["readers"]==[role])
                    row["assignedBy"] = origin
            if e.get("category") in ("peer","citation"):
                readers = row["readers"]
                require(len(readers)>1 and readers[0]==role and len(set(readers))==len(readers)
                        and role!="architect" and set(readers)<={"left","right","tool","late","architect"})
                row["peerNote"] = True
                if e.get("category")=="citation":
                    row["citation"] = True
                    if "cites" in e:
                        refs = e["cites"]
                        require(isinstance(refs,list) and 1<=len(refs)<=8
                                and all(isinstance(s,str) and s in evidence for s in refs)
                                and len(set(refs))==len(refs))
                        links = [evidence[key] for key in refs]
                        require(all(i<len(view) and set(readers)<=set(view[i]["readers"]) for i in links))
                        row["supports"] = links
        elif kind=="output":
            row.update(k="output",exit=count(e["exit"],-4096),size=count(e["stdout"]+e["stderr"]),
                       link=evidence[e["ref"]])
            if "probe" in e:
                token = count(e["probe"],1)
                require(role in tools and token not in probes and "intent" in view[tools[role]])
                declaration = view[tools[role]]["intent"]
                require(role in view[declaration].get("checks",[]))
                row["probeFrom"] = declaration
                probes[token] = len(view)
            if active:
                row["pendingModels"] = sorted(active)
            if role in tools:
                row["launch"]=tools.pop(role)
        elif kind=="page":
            commands.pop(role,None)
            row.update(k="page",ok=e["available"] is True)
            if row["ok"] and e["source"] in evidence:
                row["link"]=evidence[e["source"]]
        elif kind=="checked":
            row.update(k="checked",ok=e["passed"] is True)
            if e["passed"] is False and "digest" in e:
                failures[(role,e["digest"])] = len(view)
        elif kind=="backjump":
            last_jump = len(view)
            row["k"] = "backjump"
            key = (role,e.get("digest"))
            if key in failures:
                row["rejected"] = failures.pop(key)
                learned[key[1]] = len(view)
            if "supports" in e:
                row["supports"] = count(e["supports"], 1)
        elif kind=="pruned":
            row["k"] = "pruned"
            if e.get("digest") in learned:
                row["learned"] = learned[e["digest"]]
                pruned[role,e["digest"]] = len(view)
        elif kind=="verified":
            row.update(k="verified",support=count(e["proof"]["premise-count"]))
        elif kind=="acp-tool":
            state=e["fields"].get("status")
            row.update(k="native",state=state if state in ("completed","pending","in_progress","failed") else "update")
        elif kind in ("acp-start","acp-end") and e["fields"].get("method")=="session/prompt":
            row["k"]="prompt" if kind=="acp-start" else "answer"
        elif kind in PUBLIC:
            row.update(k=choose(kind,PUBLIC))
        else:
            continue
        if kind in ("intent","direct") and "wrapped" in e:
            require(e["wrapped"] is True and e.get("action")!="invalid")
            row["wrapped"] = True
        if resumes:
            row["resumes"] = resumes
            resumes = {}
        prior[role]=len(view)
        view.append(row)
    return view


def feedback(events):
    """Measure handoffs using only projected journal links and the task clock.

    An addressed note, a signal visible to a policy, a delivered note, an
    accepted revision and a worker request are independent observations.
    No assumption about which evidence caused a model decision is needed.
    """
    reviews, proposals, grants = {}, {}, {}
    pending, notes, delivered, started = set(), set(), set(), set()
    current = answered = None
    first = {}
    last = 0
    for i, e in enumerate(events):
        k, role, now = e["k"], e["r"], e["t"]
        if current is not None and pending:
            # Count wall time once even when several workers are in flight.
            reviews[current]["overlapMs"] += count(now-last)
        last = now
        if k in ("launched","output","checked","verified","backjump","pruned"):
            first.setdefault(k, now)
        if k=="launched":
            started.add(role)
        if e.get("peerNote") and "architect" in e["readers"] and role!="architect":
            notes.add(i)
        if k=="request":
            if role=="architect":
                answered = None
                if e.get("consult"):
                    require(current is None)
                    current = i
                    grant = e.get("grant")
                    signals = [] if grant is None else events[grant].get("signalActions",[])
                    reviews[i] = dict(request=i, startMs=now, grant=grant, signals=signals,
                                      notes=[], refutations=[], overlapMs=0, dispatched=[], newWorkers=[])
            elif not role.startswith("review-"):
                pending.add(i)
                if e.get("grant") in grants:
                    item = grants[e["grant"]]
                    item["dispatched"].append(i)
                    item.setdefault("firstWorkerMs",now)
                    if role not in started:
                        item["newWorkers"].append(role)
                started.add(role)
        elif k=="context" and role=="architect":
            selected = [j for j in e["evidence"] if j in notes]
            delivered.update(selected)
            if e["request"] in reviews:
                item = reviews[e["request"]]
                failed = [j for j in e["evidence"] if "refutedBy" in events[j]]
                item.update(context=i, notes=selected, contextMs=now, refutations=failed,
                            deliveryMs=[count(now-events[j]["t"]) for j in selected],
                            backjumpMs=[count(now-events[events[j]["refutedBy"]]["t"]) for j in failed])
        elif k in ("model_reply","retired","ignored"):
            request = e["request"]
            pending.discard(request)
            if request in reviews:
                require(current==request)
                current = None
                item = reviews[request]
                item.update(receipt=i, receiptMs=now, result=k)
                if k=="model_reply":
                    answered = item
        elif k=="intent" and role=="architect" and answered is not None:
            answered.update(intent=i,action=e["action"],actionMs=now)
            if e["action"]=="invalid" and "previous" in e:
                diagnostic = events[e["previous"]]
                if diagnostic.get("fault") and diagnostic.get("previous")==answered["receipt"]:
                    answered.update(fault=diagnostic["fault"],diagnostic=e["previous"])
            if e["action"]=="revise":
                proposals[i] = answered
            answered = None
        elif k=="order" and role=="architect" and e.get("intent") in proposals:
            item = proposals.pop(e["intent"])
            item.update(order=i,status=e["status"],decisionMs=now)
            if e["status"]=="scheduled":
                grants[i] = item
    return dict(firstMs=first, addressed=len(notes), delivered=len(delivered),
                consultations=list(reviews.values()))


def arm(path, number, name, live):
    return projected_arm(path, number, name, live)[0]


def projected_arm(path, number, name, live):
    """Read the terminal once. Only the displayed event clocks round to milliseconds."""
    attempt=path/"attempt"
    task=attempt/"task"
    terminal=read(path/"terminal.json")
    opened=read(task/"opened.json")
    events=[]
    if opened:
        require(opened["client"]==name and opened["task"]["pair"]==number)
        offset=opened["task"]["seconds"]-opened["seconds"]
        events=project(records(task/"events.jsonl"),offset)
    meter=list(records(attempt/"meter.jsonl"))
    last=meter[-1] if meter else {}
    row=dict(client=choose(name,CLIENTS),events=events,status="running" if live else "unknown",
             calls=count(last.get("calls",0)),used=count(last.get("used",0)),
             held=count(last.get("held",0)),active=count(last.get("active",0)),
             peak=max((count(x["active"]) for x in meter),default=0))
    if name=="ddb":
        row["feedback"]=feedback(events)
    for e in records(attempt/"lifecycle.jsonl"):
        if e["kind"]=="grading":
            events.append(dict(t=ms(e["seconds"]),k="grading",r="goal"))
    timing = dict(status="incomplete")
    if terminal:
        require(count(terminal["pair"],1)==number and terminal["client"]==name)
        row.update(status=choose(terminal["status"],("graded","unverified","interrupted","timeout")),
                   wall=ms(terminal["wall"]))
        timing["status"] = row["status"]
        if row["status"]=="graded":
            require(count(terminal["reward"]) in (0,1))
            timing.update(reward=terminal["reward"], submitted=terminal["submitted"],
                          through_grade=terminal["through_grade"], wall=terminal["wall"])
            row.update(grade=terminal["reward"],submitted=ms(terminal["submitted"]),
                       graded=ms(terminal["through_grade"]))
            require(row["submitted"]<=row["graded"]<=row["wall"])
        events.append(dict(k="terminal",r="goal",t=row["wall"]))
    return row, timing


def snapshot(pilot, active=None):
    config=read(pilot/"frozen.json")
    output, pairs = [], []
    require(config["settings"]["limits"]["slots"]==4)
    for n,item in enumerate(config["pairs"],1):
        require(n<=10 and sorted(item["order"])==sorted(CLIENTS))
        pair = {a:dict(status="pending") for a in CLIENTS}
        for name in item["order"]:
            path=pilot/f"{n:02}"/name
            if path.exists():
                row,pair[name]=projected_arm(path,n,name,path==active)
                if "output" in config["settings"]["limits"]:
                    row["outputLimit"]=count(config["settings"]["limits"]["output"],1)
                output.append(dict(pair=n,**row))
        pairs.append(pair)
    return dict(observed=int(time.time()), arms=output,
                comparisons=[deepswe_comparison(pairs,s) for s in DEEPSWE_HORIZONS])


def page(previous):
    marker='<a id="flash-link"'
    other='<a href="#goal">SWE replay'
    require(previous.count(marker)==previous.count(other)==previous.count("</body>")==1 and
            'id="ds"' not in previous)
    nav='<a class="ds-link" href="#deepswe">DeepSWE ↗</a>'
    return (previous.replace(marker,nav+marker).replace(other,nav+other)
            .replace("</body>",(HERE/"pilot_view.html").read_text()+"</body>"))


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        out.write(data)
    os.replace(out.name,path)


def watch(pilot, base, site, pid=None, client=None):
    require(base.resolve()!=site.resolve())
    site.mkdir(mode=0o700,parents=True,exist_ok=True)
    original=(base/"index.html").read_bytes()
    html=page(original.decode()).encode()
    prior=json.loads((base/"index.json").read_bytes())
    require(prior["privateSource"] is False and "deepswe" not in prior and
            all(prior[k]["status"]=="complete" for k in ("flash","session","slots")))
    target=site/"index.json"
    existing=target.read_bytes() if target.exists() else None
    if existing is not None:
        old=json.loads(existing)
        old.pop("deepswe",None)
        require(old==prior)
    home=site/"index.html"
    require(not home.exists() or home.read_bytes() in (original,html))
    wait=select.poll()
    if pid:
        handle=os.pidfd_open(pid)
        wait.register(handle,select.POLLIN)
        start=json.loads((client.parent/(client.name+"-start.json")).read_bytes())
        unit=start["unit"]
        require(re.fullmatch(r"lain-test-[0-9a-f]{32}\.service",unit) and
                Path(f"/proc/{pid}/cgroup").read_text().strip().endswith("/"+unit))
    first=True
    while True:
        alive=pid and not wait.poll(0)
        data=snapshot(pilot,client if alive else None)
        require(data["arms"])
        blob=json.dumps(dict(prior,deepswe=data),separators=(",",":"),allow_nan=False).encode()
        # Do not overwrite another publisher or a changed historical snapshot.
        require((target.read_bytes() if target.exists() else None)==existing)
        write(target,blob)
        existing=blob
        if first:
            write(home,html)
            first=False
            print("Published redacted DeepSWE feed",flush=True)
        if not alive or (read(client/"terminal.json") is not None
                         and not any(e["status"]=="running" for e in data["arms"])):
            break
        wait.poll(5000)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("pilot","base","site"):
        parser.add_argument(key,type=Path)
    parser.add_argument("--pid",type=int)
    parser.add_argument("--client",type=Path)
    args=parser.parse_args()
    require(bool(args.client)==bool(args.pid))
    with (args.pilot/"observer.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        watch(args.pilot,args.base,args.site,args.pid,args.client)
