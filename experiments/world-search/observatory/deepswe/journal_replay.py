"""Export audited handoff paths through the Observatory's offline renderer."""
import argparse
import json
from pathlib import Path

from alongside_replay import document
from audit_index import audit as audit_index
from delegation_control import NESTED, POLICY, audit as audit_control
from index_control import BUDGET, program
from journal_tree import History
from observe_pilot import project, ms, require, count, observation

TITLES = {"shared":"Deadline · Shared handoff","private":"Deadline · Private record",
          "nested":"Nested delegation · Worker revision"}


def trace(root, *, scripts, scripted, live_worker=None):
    history = History(root)
    journal = [observation(e) for e in history.observations()]
    if scripted:
        # A scripted cutoff can include complete synthetic usage. Other
        # fixture replies have character counts without a provider total.
        journal = [{k:v for k,v in row.items() if k!="usage" or row["role"]==live_worker
                    or (isinstance(v,dict) and "total_tokens" in v)}
                   for row in journal]
    events = project(journal,0)
    def matching(source, public):
        return zip((r for r in journal if r["kind"]==source),
                   ((i,e) for i,e in enumerate(events) if e["k"]==public),strict=True)
    offsets = {}
    # A direct command creates its child's journal at selection time,
    # before a model grant. It may never receive a subsequent order.
    for raw,(i,entry) in matching("direct","direct"):
        require(raw["workers"]==entry["workers"])
        offsets[raw["id"]] = i
    for raw,(i,entry) in matching("order","order"):
        offsets[raw["id"]] = i
        # A local replay can quote a fixed fixture script, never an arbitrary
        # model proposal, label, command, argument, prompt or diagnostic.
        if raw["source"] in scripts:
            entry["source"] = raw["source"]
    for raw,(i,entry) in matching("evidence","evidence"):
        if entry.get("citation") or "duplicateOf" in entry:
            message = history.memory.entries[raw["ref"]]
            keys = message["needs"]
            body = json.loads(message["text"])
            if "duplicateOf" in entry:
                require(message["kind"]=="diagnostic" and message["readers"]==entry["readers"]
                        and keys==[raw["duplicate_of"]]==[body["digest"]] and body["worker"]==entry["r"])
            else:
                require(len(keys)>0 and body["cite"]==keys)
            links = [offsets[k] for k in keys]
            require(entry.get("supports",links)==links and
                    all(set(entry["readers"])<=set(events[j]["readers"]) for j in links))
            entry["supports"] = links
        offsets[raw["ref"]] = i
    for raw,(_,entry) in matching("page","page"):
        entry["memory"] = True
        if entry["ok"]:
            entry["pageRef"] = offsets[raw["ref"]]
    for raw,(_,entry) in matching("context","context"):
        require(all(raw["role"] in events[i]["readers"] for i in entry["evidence"]))
    nodes = []
    position = {}
    for key, node in history.walk():
        if node.parent is None:
            continue
        dispatch = offsets[node.dispatch]
        origin = events[dispatch]
        require(node.role in origin["workers" if origin["k"]=="direct" else "granted"])
        position[key] = len(nodes)
        nodes.append(dict(role=node.role, dispatch=dispatch, parent=position.get(node.parent),
                          items=[offsets[ref] for ref in node.evidence]))
    return dict(events=events, journals=nodes, mode="journal", client="ddb",
                cost=sum(e["cost"] for e in events if e["k"]=="order"))


def controls(root):
    for case,label in TITLES.items():
        path = root/case
        audit_control(path,case)
        summary = json.loads((path/"result.json").read_bytes())
        arm = trace(path,scripts=(POLICY,POLICY.replace("10000","60000"),NESTED),scripted=True)
        proof, = [e for e in arm["events"] if e["k"]=="verified"]
        require(summary["product"]==42 and ms(summary["wall"])>=proof["t"])
        yield dict(arm,label=label,calls=count(summary["calls"]),wall=ms(summary["wall"]),
                   proof=proof["t"],fixture=True,passed=True)


def handoffs(root):
    data = audit_index(root)
    for record in data["records"]:
        pair, name = record["pair"],record["arm"]
        path = root/f"{pair}-{name}"/"ddb"
        arm = trace(path,scripts=(program(name=="indexed"),),scripted=False)
        outcome = record["outcome"]
        label = "Indexed" if name=="indexed" else "IDs only"
        yield dict(arm,label=f"Pair {pair} · {label}",calls=len(record["calls"]),
                   wall=ms(record["wall"]),proof=ms(outcome["verdict"]),fixture=False,
                   passed=outcome["verified"],matched=outcome["matched"],
                   used=record["tokens"],outputLimit=BUDGET.output,
                   target=int(outcome["target"].split("-")[1]))


def citations(root):
    from audit_citations import audit
    from citation_control import LIMITS, program
    for pair in audit(root)["records"]:
        number = pair["pair"]
        path = root/str(number)/"ddb"
        preferred = pair["readers"]["preferred"]["role"]
        arm = trace(path,scripts=(program(preferred),),scripted=False)
        readers = {}
        for mode,receipt in pair["readers"].items():
            role = receipt["role"]
            reply, = [e for e in arm["events"] if e["r"]==role and e["k"]=="model_reply"]
            reply["checked"] = receipt["verified"]
            readers[role] = dict(preferred=mode=="preferred",outcome=receipt["outcome"],
                                 verdict=ms(receipt["verdict"]))
        successful = [r["verdict"] for r in readers.values() if r["outcome"]=="correct"]
        yield dict(arm,label=f"Parallel handoff {number}",calls=len(pair["calls"]),used=pair["tokens"],
                   wall=ms(pair["wall"]),proof=min(successful,default=None),passed=bool(successful),
                   matched=pair["cited"],fixture=False,outputLimit=LIMITS.output,readers=readers,
                   overlap=ms(pair["overlap"]),target=int(pair["target"].split("-")[1]))


def partial(root):
    from audit_partial import audit
    from partial_control import program
    for pair in audit(root)["records"]:
        number = pair["case"]
        path = root/str(number)/"ddb"
        arm = trace(path,scripts=(program(number-1),),scripted=False)
        first,second = [e for e in arm["events"] if e["k"]=="evidence"]
        second["supports"] = [arm["events"].index(first)]
        reviews = [dict(role=pair[k]["role"],result=pair[k]["result"],time=ms(pair[k]["seconds"]))
                   for k in ("early","full")]
        times = [r["time"] for r in reviews if r["result"]=="verified"]
        yield dict(arm,label=f"Early feedback {number} · {pair['title']}",calls=2,used=pair["tokens"],
                   wall=ms(pair["wall"]),proof=min(times,default=None),passed=bool(times),reviews=reviews,
                   unique=len(pair["options"])==1,before=pair["before"],available=ms(pair["available"]),
                   matched=len(times)==2,fixture=False,outputLimit=BUDGET.output)


def planner_arms(root):
    from audit_review import audit, interruption
    from review_live import script
    if not (root/"terminal.json").is_file():
        result = interruption(root)
        known = script(50,True,False)["architect"][0]["text"]
        arm = trace(root/"1/review",scripts=(known,),scripted=True)
        events = arm["events"]
        request, = [i for i,e in enumerate(events) if e.get("consult")]
        link = dict(r="architect",request=request,call=events[request]["call"])
        events.extend([dict(link,k="drain-timeout",t=ms(result["cancel"])),
                       dict(link,k="settled",t=ms(result["settlement"]))])
        yield dict(arm,label="Planner review · Interrupted",fixture=True,interrupted=True,
                   calls=1,used=result["usage"]["total_tokens"],wall=ms(result["total"]),
                   proof=ms(result["internalProof"]),passed=False,outputLimit=BUDGET.output,
                   planner=dict(delay=50,grants=4,enabled=True,action="retired",adopted=False,diff=None))
        return
    for pair in audit(root)["pairs"]:
        n = pair["case"]
        for mode in ("review","fixed"):
            result = pair[mode]
            enabled = mode=="review"
            path = root/str(n)/mode
            known = script(pair["delay"],enabled,False)["architect"][0]["text"]
            arm = trace(path,scripts=(known,),scripted=True)
            for entry in arm["events"]:
                if entry["k"]=="model_reply" and arm["events"][entry["request"]].get("consult"):
                    entry.update(prompt=result["prompt"],completion=result["completion"])
            title = "Flash review" if enabled else "Fixed plan"
            yield dict(arm,label=f"Pair {n} · {title} · {pair['delay']} s tool",fixture=True,
                       calls=result["calls"],used=result["tokens"],wall=ms(result["total"]),
                       proof=ms(result["proof"]) if result["verified"] else None,
                       passed=result["verified"],outputLimit=BUDGET.output,
                       planner=dict(delay=pair["delay"],grants=result["grants"],enabled=enabled,
                                    action=result["action"],adopted=result["adopted"],
                                    diff=round(pair["saved"]*1000) if "saved" in pair else None))


def budgets(root):
    from audit_caps import audit
    from turn_caps import program
    for pair in audit(root)["pairs"]:
        n = pair["case"]
        arm = trace(root/str(n)/"ddb",scripts=(program(n-1),),scripted=False)
        for e in arm["events"]:
            if e["k"]=="model_reply":
                receipt = pair["authors"][e["r"]]
                require(e["outputLimit"]==receipt["limit"] and e["completion"]==receipt["completion"])
                e.update(held=ms(receipt["held"]),characters=receipt["characters"])
        times = [ms(r["seconds"]) for r in pair["authors"].values() if r["status"]=="verified"]
        yield dict(arm,label=f"Policy authors · Pair {n}",budgets=True,fixture=False,
                   calls=2,used=pair["tokens"],wall=ms(pair["wall"]),overlap=ms(pair["overlap"]),
                   passed=bool(times),proof=min(times,default=None),matched=len(times)==2)


def question_arm(path,n,mode,receipt,difference=None):
    from question_control import LIMIT, program
    live = "inference" in receipt
    arm = trace(path,scripts=(program(mode),),scripted=True)
    events = arm["events"]
    ctx, = [e for e in events if e["k"]=="context" and events[e["request"]].get("consult")]
    require(len(ctx["evidence"])==receipt["records"] and
            all(events[j].get("peerNote") for j in ctx["evidence"]))
    if live:
        for e in events:
            if e["k"]=="model_reply" and events[e["request"]].get("consult"):
                e.update(prompt=receipt["prompt"],completion=receipt["completion"],
                         reasoning=receipt["reasoning"],tokens=receipt["tokens"])
    title = ("First example" if mode=="early" else "Full evidence")
    label = f"Planner {n} · {title}" if live else "Control · Wrong first choice"
    proof = receipt["proof"]
    return dict(arm,label=label,calls=int(live),fixture=True,used=receipt.get("tokens",0),
                outputLimit=LIMIT.output,wall=ms(receipt.get("total",receipt["wall"])),
                proof=ms(proof) if proof is not None else None,passed=receipt["verified"],
                question=dict(live=live,mode=mode,records=receipt["records"],grants=receipt["grants"],
                              action=receipt["action"],choice=receipt["choice"],
                              backjumps=receipt["backjumps"],firstCorrect=receipt["firstCorrect"],
                              difference=difference))


def questions(root):
    from audit_questions import audit
    for pair in audit(root)["pairs"]:
        n = pair["case"]
        both = pair["early"]["verified"] and pair["full"]["verified"]
        delta = round(1000*(pair["full"]["total"]-pair["early"]["total"])) if both else None
        for mode in ("early","full"):
            yield question_arm(root/str(n)/mode,n,mode,pair[mode],delta)


def interrupted_handoff(root):
    from audit_reactive import interruption, original
    from reactive_control import ARMS, program
    result = interruption(root)
    for mode in ARMS:
        info = result[mode]
        source = program(mode,original(root))
        arm = trace(root/"1"/mode,scripts=(source,),scripted=True)
        events = arm["events"]
        call, = [j for j,e in enumerate(events) if e.get("consult")]
        ctx, = [e for e in events if e["k"]=="context" and e["request"]==call]
        require(len(ctx["evidence"])==1 and events[ctx["evidence"][0]].get("peerNote"))
        passed = info["verified"]
        if not passed:
            require(events[-1]["k"]=="order" and events[-1]["status"]=="invalid")
            events.append(dict(k="settled",t=ms(info["settled"]),r="architect",
                               request=call,call=events[call]["call"]))
        yield dict(arm,label="Handoff · "+("Work during review" if passed else "Wait for answer · Interrupted"),
                   fixture=True,interrupted=not passed,calls=1,used=info["tokens"],
                   wall=ms(info["total"]),proof=ms(info["proof"]) if passed else None,passed=passed,
                   handoff=dict(allocation=ms(info["allocation"]),orders=info["orders"],
                                pending=info.get("pendingAtStop",0)),
                   question=dict(live=True,mode=mode,records=info["records"],grants=info["grants"],
                                 action=info["action"],choice=None,backjumps=info["backjumps"],difference=None))


def recorded_worker(path, label, receipt, other, plan, limits, **details):
    result = trace(path,scripts=(plan,),scripted=True,live_worker="tool")
    events = result["events"]
    live = [e for e in events if e["k"]=="model_reply" and e["r"]=="tool"]
    for event,turn in zip(live,receipt["turns"],strict=True):
        event.update(prompt=turn["prompt"],completion=turn["completion"],reasoning=turn["reasoning"],
                     tokens=turn["prompt"]+turn["completion"],held=ms(turn["held"]),
                     cut=turn["finish"]=="length")
    if len(live)>1 and receipt.get("workerGate"):
        live[1]["gateWait"] = ms(receipt["workerGate"]["wait"])
        first,second = receipt["turns"][:2]
        live[1]["repeat"] = bool(first["command"] and first["command"]==second["command"])
    verified = [e["t"] for e in events if e["k"]=="verified"]
    passed = receipt["verified"]
    proof = ms(receipt["proof"]) if passed else None
    require(verified==([proof] if passed else []))
    diff = ms(other["wall"])-ms(receipt["wall"]) if passed and other["verified"] else None
    study = dict(worker="tool",grants=receipt["grants"],backjumps=receipt["backjumps"],
                 held=ms(receipt["model"]),difference=diff,**details)
    return dict(result,label=label,fixture=False,calls=len(live),wall=ms(receipt["wall"]),used=receipt["tokens"],
                passed=passed,proof=proof,outputLimit=limits.output,workerStudy=study)


def worker_arm(path, title, arm, receipt, other):
    from worker_control import LIMIT, PLAN
    label = title+" · "+("Submission first" if arm=="priority" else "Schedule first")
    elapsed = receipt["replyToCheck"]
    return recorded_worker(path,label,receipt,other,PLAN,LIMIT,sibling="right",
                           priority=arm=="priority",queued=receipt["queued"],
                           check=ms(elapsed) if elapsed is not None else None)


def worker_arms(root):
    from audit_worker import audit
    from worker_control import q
    for n,pair in enumerate(audit(root)["pairs"],1):
        for arm,receipt in pair.items():
            other = pair["priority" if arm=="default" else "default"]
            yield worker_arm(root/str(n)/arm,q.CASES[n-1][0],arm,receipt,other)


def command_arms(root, *, stopped=False):
    from audit_command import audit, interrupted
    from command_control import PLAN, LIMIT, q
    if stopped:
        rows = interrupted(root)["records"]
        groups = [{r["arm"]:r for r in rows if r["case"]==n} for n in (1,2)]
    else:
        groups = audit(root)["pairs"]
    for n,pair in enumerate(groups,1):
        for arm,receipt in pair.items():
            other = pair["optional" if arm=="ordinary" else "ordinary"]
            offered = arm=="optional"
            label = q.CASES[n-1][0]+" · "+("Optional check" if offered else "Separate submit")
            record = recorded_worker(root/str(n)/arm,label,receipt,other,PLAN,LIMIT,
                                     offered=offered,uses=receipt["uses"],attempts=receipt["attempts"])
            if receipt.get("interrupted"):
                record.update(interrupted=True,label=label+" · Interrupted")
            yield record


def cut_arms(root):
    from audit_cut_feedback import audit
    from cut_feedback import CASES, VARIABLE, program
    for n,pair in enumerate(audit(root)["pairs"],1):
        for arm,receipt in pair.items():
            other=pair["steady" if arm=="responsive" else "responsive"]
            yield recorded_worker(root/str(n)/arm,CASES[n-1][0]+" · "+arm,receipt,other,
                    program(arm),VARIABLE,uses=receipt["combined"],caps=receipt["caps"],
                    eligible=len(receipt["opportunities"]),raised=receipt["raised"])


def generation_arms(root):
    from generation_control import RULES, inspect
    for mode in ("variable","fixed"):
        path=root/mode
        summary=inspect(path)
        # This fixture supplies complete synthetic usage records.
        arm=trace(path,scripts=(RULES[mode],),scripted=False)
        yield dict(arm,label="Cut reply · "+mode+" limit",fixture=True,passed=True,
                   generationTest=summary["reserves"],calls=summary["grants"],
                   wall=ms(summary["wall"]),proof=ms(summary["proof"]),
                   outputLimit=max(summary["reserves"]))


def render(root, flash=None, paired=None, progress=None, planner=None, caps=None,
           decisions=None, counterexample=None, handoff=None, workers=None, commands=None, stopped=None,
           generation=None,cut_feedback=None):
    arms = list(controls(root))
    if flash is not None:
        arms += list(handoffs(flash))
    if paired is not None:
        arms += list(citations(paired))
    if progress is not None:
        arms[:0] = partial(progress)
    if planner is not None:
        arms[:0] = planner_arms(planner)
    if caps is not None:
        arms[:0] = budgets(caps)
    if counterexample is not None:
        from audit_questions import scripted
        arms.insert(0,question_arm(counterexample,1,"full",scripted(counterexample)))
    if decisions is not None:
        arms[:0] = questions(decisions)
    if handoff is not None:
        arms[:0] = interrupted_handoff(handoff)
    if workers is not None:
        arms[:0] = worker_arms(workers)
    if commands is not None:
        arms[:0] = command_arms(commands)
    if stopped is not None:
        arms[:0] = command_arms(stopped,stopped=True)
    if generation is not None:
        arms[:0] = generation_arms(generation)
    if cut_feedback is not None:
        arms[:0] = cut_arms(cut_feedback)
    result = document([dict(arm,pair=i+1) for i,arm in enumerate(arms)])
    return result.replace("Commands and policy decisions · Lain Observatory",
                          "Journal handoffs · Lain Observatory")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controls",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--flash",type=Path)
    parser.add_argument("--citations",type=Path)
    parser.add_argument("--partial",type=Path)
    parser.add_argument("--planner",type=Path)
    parser.add_argument("--caps",type=Path)
    parser.add_argument("--questions",type=Path)
    parser.add_argument("--counterexample",type=Path)
    parser.add_argument("--handoff",type=Path)
    parser.add_argument("--workers",type=Path)
    parser.add_argument("--generation",type=Path)
    parser.add_argument("--cut-feedback",type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--commands",type=Path)
    group.add_argument("--stopped-commands",type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.controls,args.flash,args.citations,args.partial,args.planner,args.caps,
                                  args.questions,args.counterexample,args.handoff,args.workers,
                                  args.commands,args.stopped_commands,args.generation,args.cut_feedback))
