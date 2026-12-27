"""Read-only pilot clocks. Only independently regraded terminals enter matched times."""
import argparse
from dataclasses import replace
from collections import Counter
import json
from math import isfinite
from pathlib import Path
import sys

from audit_finished import finished, journal
from check_grader import PLAN, ROOT, pinned, require
from meter import valid_usage
from observe_pilot import arm as observed_arm, feedback, project
from pilot import LIMITS, catalog, client, frozen_profile, materialize, read, selection
from scratch import Scratch
from submission import verifier_inputs

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from matched import DEEPSWE_HORIZONS, deepswe_comparison as comparison, occupancy


def reservations(rows, limits, balance):
    """Receive cancellation as a signal. Only settlement frees capacity."""
    require(rows[0]["event"]=="open" and rows[0]["limits"]==vars(limits), "Unexpected meter")
    preparing, seen, cancelled = set(), set(), set()
    held, spans = {}, []
    used = refusals = 0
    closed = stopping = False
    previous = 0
    for index, e in enumerate(rows):
        t, kind, key = e["seconds"], e["event"], e["id"]
        require(index==e["seq"] and previous<=t and isfinite(t), "Broken meter sequence")
        previous = t
        # Meter.stop holds the lock while it marks the meter closed, emits
        # cancellation signals for pending turns and finally logs close.
        require(not stopping or kind in ("cancel","close"), "Interrupted close sequence")
        if kind=="open":
            require(index==0 and key is None, "Duplicate open")
        elif kind=="request":
            require(key and key not in seen and not closed, "Unexpected turn")
            seen.add(key)
            preparing.add(key)
        elif kind=="reserve":
            cap = e.get("cap",limits.output)
            require(key in preparing and not closed and key not in cancelled and
                    limits.permits(cap) and 0<e["prompt"]<=limits.context-cap, "Invalid reservation")
            preparing.remove(key)
            held[key] = (t,e["prompt"],cap)
        elif kind=="cancel":
            require(key not in cancelled and (key in held or key in preparing), "Unexpected cancel")
            cancelled.add(key)
            stopping = stopping or e["closed"] is True
        elif kind=="refuse":
            if e["reason"]!="duplicate":
                preparing.discard(key)
            refusals += 1
        elif kind=="settle":
            require(key in held, "Unreserved settlement")
            start,prompt,cap = held.pop(key)
            cost = prompt+e["completion"]
            usage = dict(prompt_tokens=e["prompt"], completion_tokens=e["completion"], total_tokens=cost)
            require(valid_usage(prompt,cap,usage,e["finish"]) and
                    e["cancelled"] is (key in cancelled), "Invalid settlement")
            used += cost
            spans.append((start,t))
        elif kind=="close":
            require(key is None and not closed and (set(held)|preparing)<=cancelled,
                    "Invalid meter close")
            stopping = False
            closed = True
        else:
            require(kind in ("count","trace","delivery-failed") and key in seen, "Unexpected meter event")
        reserved = sum(p+cap for _,p,cap in held.values())
        free = limits.tokens-used-reserved
        state = dict(calls=len(seen), active=len(held), preparing=len(preparing), held=reserved,
                     used=used, free=free, closed=closed or stopping, unresolved=0)
        require(free>=0 and len(seen)<=limits.calls and len(held)<=limits.slots and
                all(e[k]==v for k,v in state.items()), "Inconsistent meter balance")
    require(closed and not held and not preparing and state==balance, "Unsettled terminal")
    return dict(**occupancy(spans), calls=len(seen), tokens=used, cancelled=len(cancelled),
                refused=refusals, slots=limits.slots), spans


def activity(log, offset):
    """Request dispatch through receipt includes context work and queueing."""
    calls, tools, outputs = {}, {}, {}
    by_role, revisions = Counter(), Counter()
    solvers, authors, commands, feedback = [], [], [], []
    first = proof = None
    for e in log:
        kind, role, t = e["kind"],e["role"],offset+e["seconds"]
        if kind=="model_request":
            if first is None:
                first = t
            require(e["id"] not in calls, "Duplicate request")
            calls[e["id"]] = (role,t)
            by_role[role] += 1
        elif kind in ("model_reply","retired","ignored"):
            require(e["request"] in calls, "Orphan receipt")
            owner, start = calls.pop(e["request"])
            require(role==owner, "Wrong recipient")
            if role=="architect":
                authors.append((start,t))
            elif not role.startswith("review-"):
                solvers.append((start,t))
        elif kind=="order" and role!="goal" and e.get("source") is not None:
            revisions[e["decision"]["status"]] += 1
        elif kind=="verified":
            proof = t
        elif kind=="output":
            outputs[e["ref"]] = (role,t)
        elif kind=="context":
            owner,start = calls[e["request"]]
            require(owner==role, "Wrong context")
            for ref in e["projection"]["ids"]:
                if ref in outputs and outputs[ref][0]==owner and outputs[ref][1]<=start:
                    feedback.append(start-outputs.pop(ref)[1])
        elif kind=="launched":
            require(role not in tools, "Duplicate command")
            tools[role] = t
        elif kind=="arrived":
            commands.append((tools.pop(role),t))
        elif kind=="acp-tool":
            item = e["fields"]
            key = item["id"]
            if item.get("status") in ("pending","in_progress"):
                tools.setdefault(key,t)
            elif item.get("status") in ("completed","failed"):
                commands.append((tools.pop(key),t))
    require(not calls, "Unfinished solver request")
    return dict(first_dispatch=first, roles=by_role, revisions=revisions, proof=proof,
                solvers=occupancy(solvers), architect=occupancy(authors),
                commands=occupancy(commands), unfinished_tools=len(tools),
                selected_output_delays=feedback, outputs_without_selection=len(outputs),
                elapsed_sums={k:sum(r["elapsed"] for r in log if r["kind"]==k)
                              for k in ("order","context","receipt")})


def measured(path, clock, log, limits, wall):
    life = journal(path/"lifecycle.jsonl")
    meter, spans = reservations(journal(path/"meter.jsonl"),limits,read(path/"balance.json"))
    # Meter construction falls between opening the supervisor and connecting the client.
    lo, hi = life[0]["seconds"],life[1]["seconds"]
    if spans:
        first = min(a for a,_ in spans)
        last = max(b for _,b in spans)
        hi = min(hi,clock["through_removal"]-last)
        require(lo<=hi, "Impossible provider clock")
        meter.update(first_reservation=[lo+first,hi+first],last_settlement=[lo+last,hi+last])
    require(clock["wall"]<=wall and isfinite(wall), "Invalid release clock")
    return dict(reward=clock["reward"], submitted=clock["submitted"], through_grade=clock["wall"],
                wall=wall, release=wall-clock["wall"], removal=clock["through_removal"],
                collection=clock["collection"], grading=clock["grading"], provider=meter,
                outside_reservations=wall-meter["union"], journal=activity(log,clock["offset"]))

def layout(disks, storage, arm):
    roles = storage["plan"]["roles"] if arm=="ddb" else []
    mounts = {e["role"]:{k:e[k] for k in ("source","device","capacity","mib","baseline")}
              for e in disks if e["action"]=="mounted"}
    order = ["collector",*roles]
    released = [(e["role"],e["device"]) for e in disks if e["action"]=="unmounted"]
    require([e["action"] for e in disks]==["opening"]+["mounted"]*len(order)+["ready","retired"]+
            ["unmounted"]*len(order)+["closed"] and list(mounts)==order and
            released==[(r,mounts[r]["device"]) for r in reversed(order)], "Incomplete disk cycle")
    config = dict(storage["branch" if roles else "native"],volumes=mounts)
    Scratch(**config).partition(roles)
    return config


def record(path, number, name, frozen, facts, assembly):
    if not (path/"terminal.json").is_file():
        return dict(status="incomplete" if path.exists() else "pending")
    outer = read(path/"terminal.json")
    require(outer["pair"]==number and outer["client"]==name, "Wrong terminal")
    if outer["status"]!="graded":
        require(outer["status"] in ("timeout","unverified","interrupted"), "Unknown status")
        row = dict(status=outer["status"], wall=outer["wall"], needs_review=True)
        if name=="ddb":
            row["feedback"]=observed_arm(path,number,name,False)["feedback"]
        return row
    root = path.parents[2]
    pair = frozen["pairs"][number-1]
    disks = journal(path/"disks.jsonl")
    config = layout(disks,frozen["storage"],name)
    require(disks[0]["image"]==pair["solver"] and disks[0]["digest"]==pair["disk"] and
            not list(path.glob("volume-*")), "Wrong solver layer or leftover volume")
    agent = client(name,config,assembly=assembly)
    layer,brief = facts[pair["task"]["task"]]
    task = materialize(root,root/"adapter/prompts",number,tools=brief,layer=layer)
    require(task.identity()==pair["task"], "Task drift")
    limits = replace(LIMITS, output=frozen["settings"]["limits"]["output"])
    clock, log = finished(path/"attempt",task,agent,limits,verifier_inputs(root/"grading",task))
    ready,retired = [e["seconds"] for e in disks if e["action"] in ("ready","retired")]
    require(all(outer[k]==clock[k] for k in ("start","reward","submitted")) and
            outer["through_grade"]==clock["wall"] and
            0<=outer["admission"]<=disks[0]["seconds"]<=outer["setup"]<=ready<=clock["offset"] and
            clock["wall"]<=retired<=disks[-1]["seconds"]<=outer["wall"], "Wrong task clocks")
    row = dict(status="graded",setup=outer["setup"],admission=outer["admission"],
               **measured(path/"attempt",clock,log,limits,outer["wall"]))
    if name=="ddb":
        row["feedback"]=feedback(project(log,clock["offset"]))
    return row


def repositories(frozen):
    """Keep the original freeze format. Link labels to the pinned task and order."""
    plan = json.loads(pinned(ROOT/"pairs.json", PLAN))
    require(plan["revision"] == frozen["revision"] and len(plan["pairs"]) == len(frozen["pairs"]),
            "Changed pilot plan")
    labels = []
    for n, (item, pair) in enumerate(zip(plan["pairs"], frozen["pairs"]), 1):
        task = pair["task"]
        require(task["pair"] == n and task["task"] == item["task"] and task["base"] == item["base"]
                and pair["order"] == item["order"], "Changed pilot pair")
        labels.append(item["repo"])
    return labels


def audit(pilot, assembly=None, output=None):
    expected = read(pilot/"frozen.json")
    if "assembly" in expected["settings"]:
        profile = frozen_profile(expected)
        if assembly is None:
            assembly = profile["assembly"]
        if output is None:
            output = profile["output"]
    if output is None:
        output = LIMITS.output
    frozen,facts,_ = catalog(pilot.parent,assembly=assembly,output=output)
    require(frozen==expected, "Changed pilot inputs")
    repos = repositories(frozen)
    pairs = [dict(task=pair["task"]["task"], repo=repos[n-1],
                  **{a:record(pilot/f"{n:02}"/a,n,a,frozen,facts,assembly)
                     for a in pair["order"]}) for n,pair in enumerate(frozen["pairs"],1)]
    return dict(pairs=pairs, comparisons=[comparison(pairs,s) for s in DEEPSWE_HORIZONS])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot",type=Path)
    selection(parser)
    parser.set_defaults(output=None)
    args = parser.parse_args()
    print(json.dumps(audit(args.pilot.resolve(),args.assembly,args.output),indent=2,allow_nan=False))
