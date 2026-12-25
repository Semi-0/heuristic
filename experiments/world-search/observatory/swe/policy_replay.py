"""Re-execute recorded Lain decisions. Never replay a model or repository effect."""
import argparse
import briefings
import source_context
from briefings import experiment_id, fingerprint
import json
from pathlib import Path
import tempfile
import time

from score import digest, require
from review import check_outcome, delivery_ms, opening_ms, plan_ms, plan_watch, planner_ms, reply_ms, watch_scope

SEARCH_MS = 7200000
CURRENT_EDITION = len(json.loads(Path(__file__).with_name("controllers.json").read_text()))


# Explicit input schemas keep arbitrary journal entries out of the effect API.
QUERIES = {"seek":{"capacity","reserve","edition"}, "compare":{"event"}, "dispatch":{"board"}, "judge":{"event"}, "react":{"event"},
           "withdraw":{"nodes","target"}, "resume":{"ticket","value","experiment"},
           "known":{"ticket","experiment"}}


class Decisions:
    """Assign stable local identities to the fresh tickets and checkpoint lineage."""
    def __init__(self, send, journal=None):
        self.transport, self.journal = send,journal
        self.tickets, self.checkpoints = {},{}
        self.count = 0
        self.seconds = 0.0

    def snapshot(self,result):
        out = dict(result)
        for key in ("program","policy"):
            if key in out:
                out[key] = fingerprint(out[key])
        if "pending" in out:
            pending = []
            for t in out["pending"]:
                ticket = self.tickets.setdefault(t["ticket"],len(self.tickets))
                checkpoint = self.checkpoints.setdefault(t["checkpoint"],len(self.checkpoints))
                pending.append(dict(t,ticket=ticket,checkpoint=checkpoint))
            out["pending"] = pending
        return out

    def __call__(self, op, **args):
        if op not in QUERIES:
            return self.transport(op,**args)
        if op=="seek":
            args.setdefault("edition",CURRENT_EDITION)
            require(type(args["edition"]) is int and 1<=args["edition"]<=CURRENT_EDITION,
                    "Invalid controller edition")
        require(set(args)==QUERIES[op],"Unknown decision parameters")
        if op=="seek":
            n = args["capacity"]
            require(n is None or type(n) is int and n>0,"Invalid model capacity")
            require(type(args["reserve"]) is int and args["reserve"] in (0,1),"Invalid planner reserve")
        inputs = dict(args)
        if "ticket" in inputs:
            inputs["ticket"] = self.tickets[inputs["ticket"]]
        start=time.monotonic()
        result = self.transport(op,**args)
        # These timings describe one physical execution. The same decisions
        # may be replayed in a fresh or already prepared interpreter.
        measurements={}
        if op=="seek" and "opening" in result:
            result=dict(result)
            measurements["opening"]=result.pop("opening")
        self.count += 1
        self.last = self.snapshot(result)
        elapsed = time.monotonic()-start
        self.seconds += elapsed
        if self.journal:
            self.journal.event("owner","policy",index=self.count,operation=op,inputs=inputs,
                               output=self.last,elapsed=elapsed,**measurements)
        return result

    def check(self, row):
        op,args = row["operation"],dict(row["inputs"])
        if op=="seek":
            args.setdefault("edition",1)
        require(op in QUERIES and set(args)==QUERIES[op],"Unsupported replay operation")
        require(row["index"]==self.count+1 and (op=="seek")== (self.count==0),
                "Missing, reordered or duplicate policy event")
        if "ticket" in args:
            i = args["ticket"]
            require(type(i) is int and 0<=i<len(self.tickets),"Unknown ticket in replay")
            args["ticket"] = list(self.tickets)[i]
        self(op,**args)
        # Compare canonical JSON to keep Boolean receipts distinct from integers.
        require(json.dumps(self.last,sort_keys=True)==json.dumps(row["output"],sort_keys=True),
                f"Lain decision {self.count} ({op}) diverged")


def replay(path,send):
    """Use a fresh scope and exactly the original completion order."""
    decisions = Decisions(lambda op,**args: send(op,scope="policy-replay",**args))
    recorded = Decisions(None)
    winner = join = None
    pending = {}
    resumed = None
    revisions = 0
    base, candidates, observations, passed, lineage = {}, {}, {}, set(), {}
    created_ms, calls = {}, set()
    policy_hash = None
    planning, priorities, owners = {}, {}, {}
    scopes, seeds, assignments = {}, {}, {}
    continuations, invoking, armed = {}, {}, set()
    experiments, dispatched, running_tools, measured = {}, set(), set(), {}
    tool_outputs={}
    tool_reports = {}
    trial_count=0
    admitted, submitted_plans, returned, working = {}, {}, {}, {}
    paired_splits, paired_checks = {}, {}
    watches,done,reports,upon={},{},{},{}
    nodes,trial_nodes={},{}
    drops,retirements={},[]
    scheduled_cut=None
    timeouts=last_wait_ms=0
    base_commit = completed_base = None
    problem=reading=None
    library=[]
    opening=True
    paired_bases, base_status = {}, {}
    previews,held,awaiting={},{},{}
    scheduled_previews=[]
    preview_count=discarded=0
    edition=1
    superseded=0
    pruned=set()
    interrupts,stopping=[],set()
    released=0
    check_pairs = 0
    handoffs = 0
    retired,compiled=set(),{}
    paired=cancelled=0
    expected_receipt = None
    facts, checks, deliveries = {}, {}, {}
    arrivals, samples = {}, {}
    delivered = 0
    requested = {}
    request_times = {}
    reply_times = {}
    reserve_ms=0
    reserved=claimed=planned=False
    preparing=False
    prepared_role=None
    notice = None
    submissions = {}
    diagnostics=briefings.Diagnostics()
    commands,grants,replies={},{},{}
    history, ranking, incumbent = {}, [], []
    last_failure,prior_slots=0,{}
    challenger = retained = None
    learned = None
    comparisons = 0
    plan_start, split_times = {}, {}
    last_plan = slots = 0
    previous_policy = 0
    runtime = None

    def check_resources(budget,now):
        require(budget["slots"]==slots and budget["last-plan-ms"]==last_plan and
                budget["checks"]==len(checks) and
                budget["failures"]==sum(r["kind"]=="failed" for r in history.values()) and
                budget["check-ms"]==sum(r.get("ms",0) for r in history.values()) and
                max(0,SEARCH_MS-int(now*1000))<=budget["remaining-ms"]<=max(0,SEARCH_MS-int(previous_policy*1000)),
                "Changed revision budget")

    with (path/"events.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            if learned and row["role"]=="owner":
                require(row["kind"]=="retained" and not row.get("revision")
                        and type(row.get("actions")) is int and (row.get("target"),row["actions"])==learned,
                        "Missing or changed learned strategy receipt")
                learned=None
            if "opening" in row:
                opening_ms(row,runtime)
            if "planner" in row:
                planner_ms(row,plan_start.get(row.get("target")),prepared_role==row.get("target"))
            if row["kind"] in ("plan","rejected") and row.get("target")==prepared_role:
                prepared_role=None
            if row["kind"]=="search_start":
                require(base_commit is None,"Duplicate starting revision")
                base_commit=row["base_commit"]
                problem=row.get("problem")
            elif row["kind"]=="reading":
                data=row["data"]
                require(reading is not None and opening and row["target"]=="architect" and
                        0<=row["elapsed"]<=row["seconds"] and
                        row["receipt"]==source_context.receipt(base_commit,problem,reading,data),
                        "Changed source observations")
                library=data["entries"]
                reading=None
            elif row["kind"]=="runtime":
                require(base_commit is not None and runtime is None and not decisions.count and
                        row["role"]=="architect" and type(row["fresh"]) is bool and
                        type(row["elapsed"]) in (int,float) and 0<=row["elapsed"]<=row["seconds"],
                        "Invalid interpreter startup")
                runtime=row
            elif row["kind"]=="policy":
                require(not dispatched,"Missing tool launch")
                require(not paired_checks,"Missing paired check")
                if runtime and not decisions.count:
                    require(runtime["seconds"]<=row["seconds"] and runtime["elapsed"]<=row["elapsed"],
                            "Interpreter startup outside opening seek")
                require(join is None,"Decision after supported join")
                require(all(kind!="share" for kind,_,_ in admitted.values()),"Missing paired finding")
                require(not interrupts,"Missing check interruption")
                require(not retirements and (scheduled_cut is None or row["operation"]=="withdraw"),
                        "Unfinished withdrawal")
                require(retained is None,"Missing retained check strategy")
                if challenger:
                    require(row["operation"]=="compare","Skipped strategy comparison")
                if row["operation"]=="compare":
                    e=row["inputs"]["event"]
                    require(type(e.get("prior-slot")) is int and e["prior-slot"]==last_failure,
                            "Changed comparison predecessor")
                    require(challenger and e["role"]==challenger[0] and
                            e["proposal"]==challenger[1]["ranks"] and e["current"]==ranking,
                            "Changed candidate ranking")
                    require(e["checks"]==list(checks) and e["observations"]==list(history.values()),
                            "Changed comparison observations")
                    require(e["slots"]==slots and e["planning-ms"]==last_plan,"Changed comparison timing")
                if row["operation"]=="dispatch":
                    board=row["inputs"]["board"]
                    require(reading is None and
                            board["inbox"].get("library",[])==[r["facts"] for r in library],
                            "Missing or changed source observations")
                    require(not scheduled_previews and not awaiting,"Incomplete conditional check")
                    require(board["alternatives"]==[k for k in candidates if k not in pruned],
                            "Changed candidate order")
                    check_resources(board["inbox"],row["seconds"])
                    now=board["now-ms"]
                    require(type(now) is int and int(previous_policy*1000)<=now<=int(row["seconds"]*1000)
                            and now>=max(created_ms.values(),default=0)
                            and all(now>=w.get("since-ms",0) for w in watches.values()),"Changed dispatch clock")
                    require(board["calls"]==sorted(calls),"Changed active calls")
                    require(type(board["agents"]) is int and
                            0<=board["agents"]<=limits["agents"]-len(calls),
                            "Changed model capacity")
                    require(board["retired"]==sorted(retired),"Changed retired roles")
                    running=[role for role,kind in working if kind=="base"]
                    require(board["base-owners"]==running and board["pending-tests"]==len(running),
                            "Changed base workload")
                    active=[dict(operation=working[r,"base"][0],test=working[r,"base"][1]) for r in running]
                    provisional=[key for group in previews.values() for key in group]
                    require(board["active-tests"]==active and board["previews"]==list(previews) and
                            board["provisional"]==provisional,
                            "Changed conditional workload")
                    require(board["background"]==sum(other is not None for _,_,_,other in planning.values())
                            and board["background"]<=board["inflight"],"Changed background workload")
                    require(board["ranking"]==ranking,"Changed selected ranking")
                    require(type(board.get("prior-slot")) is int and board["prior-slot"]==last_failure,
                            "Changed dispatch predecessor")
                    require(board["observations"]==list(history.values()) and
                            all(type(obs.get("prior-slot")) is int for obs in board["observations"]),
                            "Changed check history")
                    occupied=len(stopping)+sum(r["kind"]=="pending" for r in history.values())
                    occupied+=len(active)+sum(pair not in held for group in previews.values() for pair in group.values())
                    require(type(board["tools"]) is int and 0<=board["tools"]<=slots-occupied,
                            "Reused verifier capacity before release")
                    require(board["tools"]<=slots-occupied-len(running_tools),
                            "Reused experiment capacity before release")
                    require(board["owners"]==owners,"Changed recovery assignment")
                    require(board["done"]==done,"Changed completed group")
                    require(board["inbox"]["trials"]==limits["trials"]-trial_count,"Changed trial budget")
                    queued=set(experiments)-retired-running_tools-set(tool_reports)
                    offered=[o for o in board["offers"] if o["role"] in experiments]
                    require(len(queued)==len(offered) and queued=={o["role"] for o in offered}
                            and all(o["kind"]=="trial" and o["needs"]==dict.fromkeys(nodes[o["role"]][1:],True)
                                    for o in offered),"Changed experiment dependencies")
                    require(set(watches)<={o["role"] for o in board["offers"] if o["kind"]=="continue"},
                            "Missing delegated continuation")
                    require(set(upon)-retired<={o["role"] for o in board["offers"] if o["kind"] in ("delegate","trial")},
                            "Missing dependent job")
                    require(board["inbox"]["facts"]==[f for f,_ in facts.values()],
                            "Changed observation history")
                    if edition>=9 or "fact-ms" in board:
                        stamps=board.get("fact-ms")
                        require(stamps==list(arrivals.values()) and all(type(t) is int and t<=now for t in stamps),
                                "Changed publication clock")
                    require([r["id"] for r in board["requirements"]]==list(checks)==list(base),
                            "Changed accepted checks")
                    for offer in row["inputs"]["board"]["offers"]:
                        gate=upon.get(offer["role"]) if offer["kind"]=="trial" and offer["role"] in experiments else None
                        require(json.dumps(offer.get("gate"),sort_keys=True)==json.dumps(gate,sort_keys=True)
                                and ("gate" in offer)==(gate is not None),"Changed tool activation rule")
                        if offer["kind"]=="base":
                            submission=submissions.get(offer["role"])
                            require(submission and offer["operation"]==submission[0] and
                                    offer["test"]==experiment_id(base_commit,*submission)
                                    and base_status.get(offer["test"])=="pending",
                                    "Changed offered base check")
                        if offer["kind"] in ("continue","delegate"):
                            local=diagnostics.observations(offer["role"],base_status)
                            require(json.dumps(offer.get("diagnostics",[]),sort_keys=True)==json.dumps(local,sort_keys=True),
                                    "Changed private command observations")
                            dependencies=nodes[offer["role"]][1:]
                            require(offer["needs"]==dict.fromkeys(dependencies,True)
                                    and all(value is True for value in offer["needs"].values()),
                                    "Changed job dependencies")
                            watch=(upon if offer["kind"]=="delegate" else watches).get(offer["role"])
                            require(json.dumps(offer.get("watch"),sort_keys=True)==json.dumps(watch,sort_keys=True)
                                    and "signal" not in offer,
                                    "Changed delegation condition")
                            require(offer["planning"] is (offer["role"] in planning),
                                    "Changed planner availability")
                            saved=continuations.get(offer["role"])
                            require(offer.get("continuation")== (saved["event"] if saved else None),
                                    "Changed continuation offer")
                            require(json.dumps(offer.get("wake-cost"),sort_keys=True)==
                                    json.dumps(saved.get("cost") if saved else None,sort_keys=True),
                                    "Changed continuation costs")
                            require(offer["role"] in priorities and offer["priority"]==priorities[offer["role"]],
                                    "Priority differs from accepted strategy")
                            if offer.get("subject"):
                                require(offer["subject"] in candidates,"Unknown follow-up candidate")
                            require(offer.get("since-ms")==created_ms.get(offer.get("subject"))
                                    and "delay" not in offer,"Changed candidate clock")
                if row["operation"]=="react":
                    check_resources(row["inputs"]["event"]["budget"],row["seconds"])
                if row["operation"]=="judge":
                    e=row["inputs"]["event"]
                    pair=e["experiment"]
                    if edition>=2 and e["kind"]=="verify":
                        require(pair in observations,"Missing verifier observation")
                        candidate=history[pair]["candidate"]
                        coverage=dict(candidate=candidate,test=history[pair]["test"],
                            pending=sorted(k for k,state in base_status.items() if state=="pending"),
                            requirements=list(checks),
                            checks=[r for r in history.values() if r["candidate"]==candidate])
                        require(json.dumps(e.get("coverage"),sort_keys=True)==json.dumps(coverage,sort_keys=True),
                                "Changed verifier coverage")
                    else:
                        require("coverage" not in e,"Unexpected verifier coverage")
                previous_policy=row["seconds"]
                decisions.check(row)
                op,out = row["operation"],decisions.last
                require(resumed is None and (expected_receipt is None or op=="resume"),
                        "Missing proof receipt")
                if op=="seek":
                    edition=row["inputs"].get("edition",1)
                    limits=out["limits"]
                    slots = out["limits"]["tools"]
                    reserve_ms=out["limits"]["reserve-after-ms"]
                    preparing=out["limits"].get("prepare-planner",False)
                    policy_hash = out["policy"]
                    owners = out["owners"]
                    priorities = {member["role"]:member.get("priority",{}) for member in out["members"]}
                    nodes={member["role"]:["",*member.get("needs",[])] for member in out["members"]}
                elif op=="withdraw":
                    target=row["inputs"]["target"]
                    parent=target.rpartition("/")[0]
                    if scheduled_cut is not None:
                        require((parent,target)==scheduled_cut,"Changed deadline target")
                        scheduled_cut=None
                    else:
                        require(drops.pop(parent,None)==target,"Unrequested withdrawal")
                    expected=[]
                    for name,sources in nodes.items():
                        providers=upon.get(name,{}).get("roles",[])
                        expected.append(dict(id=name,sources=sources,providers=providers) if edition>=5 else
                                        dict(id=name,sources=sources+providers))
                    expected.extend(dict(id=name,sources=[owner]) for owner in nodes
                                    for name in trial_nodes.get(owner,[]))
                    require(row["inputs"]["nodes"]==expected and target not in retired and
                            any(node["id"]==target for node in expected),"Changed withdrawal graph")
                    retirements=[(parent,name) for name in out["roles"] if name not in retired]
                    for name,providers in out.get("watches",{}).items():
                        require(name in upon and name.startswith(parent+"/") and name not in out["roles"] and
                                providers and providers==[p for p in upon[name]["roles"] if p not in out["roles"]],
                                "Invalid surviving providers")
                        upon[name]=dict(upon[name],roles=providers)
                    if edition>=5:
                        for name in out["roles"]:
                            upon.pop(name,None)
                elif op=="react":
                    e=row["inputs"]["event"]
                    role=e["role"]
                    delivery=returned.pop(role,None)
                    if e["kind"]=="compiled":
                        require(role in planning and planning[role][1] is None,"Unexpected plan arrival")
                        compiled[role]=planning.pop(role)
                        delivery=("compiled",compiled[role][3] is not None)
                        tools,_=scopes.get(role,({},""))
                        require(e.get("grants",[])==list(tools) and
                                e["budget"]["trials"]==limits["trials"]-trial_count,"Changed experiment grants")
                        if out["effect"]=="delegate":
                            require(e["budget"]["units"]>=len(e.get("bindings",[])),
                                    "Invalid number of tool assignments")
                            if e.get("continuation"):
                                require(e["continuation"] is True and not e["background"]
                                        and role not in armed,"Unexpected continuation admission")
                                armed.add(role)
                            require(out.get("experiments",[])==e.get("bindings",[]),"Changed experiment assignment")
                            assignments[role]=(out.get("experiments",[]),e["budget"]["units"])
                    if e["kind"]=="measured":
                        require(role in running_tools and role not in measured and
                                out==dict(effect="share",after="finish"),"Unexpected experiment result")
                        measured[role]=None
                    require(e["planning"] is (role in planning),"Changed planner availability")
                    require(e["background"] is (delivery is not None and delivery[1]) and
                            (delivery is None or delivery[0]==e["kind"]),"Changed planner delivery")
                    if e["kind"] in ("probe","guard"):
                        check=submissions.get(role)
                        require(check and check[0]==e["kind"] and
                                e["previous"]==base_status.get(experiment_id(base_commit,*check),"unseen"),
                                "Changed foreground check history")
                    if e.get("alongside"):
                        require(role in submitted_plans and
                                submitted_plans[role][0]==e["alongside"]["kind"] and
                                submitted_plans[role][2]==e["kind"],"Changed action pair")
                        kind,source,_=submitted_plans[role]
                        if kind in ("probe","guard"):
                            key=experiment_id(base_commit,kind,source)
                            require(e["alongside"]["previous"]==base_status.get(key,"unseen"),
                                    "Changed paired check history")
                        elif kind=="share":
                            require(e["alongside"]["previous"]=="unseen","Changed finding history")
                    if edition>=25:
                        for item in (e,e.get("alongside",{})):
                            if item.get("kind")=="split":
                                paired_plan=item is e and e.get("alongside")
                                require(role in (paired_splits if paired_plan else submitted_plans),
                                        "Missing proposed split")
                                body=paired_splits[role] if paired_plan else submitted_plans[role][1]
                                labels=list(body["tools"]) if briefings.bound_plan(body) else None
                                require(item.get("grants")==labels and ("grants" in item)==bool(labels),
                                        "Changed proposed grants")
                    if "background" in out or out["effect"] in ("compile","revise"):
                        effect=out.get("background",out["effect"])
                        kind,source,other=submitted_plans.pop(role,(None,None,None))
                        require(kind and role not in admitted and role not in paired_checks
                                and (other is not None)==("background" in out),
                                "Invalid paired admission")
                        if effect=="base":
                            require(kind in ("probe","guard") and other in ("try","command","use","split")
                                    and (other=="split")== (out["effect"]=="compile"),
                                    "Invalid paired check")
                        elif effect=="share":
                            require(kind=="share" and isinstance(source,str) and source.strip()
                                    and other==e["kind"],"Invalid paired finding")
                        else:
                            require(role not in planning and kind==("revise" if effect=="revise" else "split"),
                                    "Invalid plan admission")
                        if other=="split":
                            require(effect=="base" and role not in planning and role in paired_splits,
                                    "Invalid foreground plan")
                            admitted[role]=("split",paired_splits.pop(role),None)
                            paired_checks[role]=(kind,source,other)
                        else:
                            admitted[role]=(kind,source,other)
                    elif e.get("alongside"):
                        # A rejected pair cannot authorize a later action.
                        submitted_plans.pop(role)
                        paired_splits.pop(role,None)
                    if out["effect"]=="base":
                        kind,cmd=submissions[role]
                        key=experiment_id(base_commit,kind,cmd)
                        require(key not in base_status and kind==e["kind"],"Repeated base experiment")
                        base_status[key]="pending"
                elif op=="compare":
                    ranking=out["ranking"]
                    if out["accepted"]:
                        incumbent=challenger[1]["actions"]
                        retained=challenger[0]
                    challenger=None
                    comparisons+=1
                elif op=="judge":
                    e = row["inputs"]["event"]
                    pair = e["experiment"]
                    require(e["preview"] is (pair in previews),"Changed conditional prerequisite")
                    require(not notice,"Missing verification notice")
                    notice=(out["notice"],pair,e["role"])
                    if e["kind"]=="verify":
                        require(pair in observations and e["background"] is False,"Missing verifier observation")
                        role,value = observations.pop(pair)
                        require(e["role"]==role and (value is e["observed"] if value is not None
                                else e["observed"]=="unknown"),"Changed verifier observation")
                        history[pair]["kind"]={"accept":"passed","reject":"failed","unknown":"unknown"}[out["decision"]]
                        if out["decision"]=="reject" and out["tell"]:
                            last_failure=list(checks).index(history[pair]["test"])+1
                        if out["decision"]=="accept":
                            passed.add(pair)
                        if "winner" in out:
                            require(edition>=2 and not awaiting and winner is None and
                                    out["winner"]==candidate and out["decision"]=="accept" and not out["tell"] and
                                    not coverage["pending"] and "probe" in base.values() and
                                    all(experiment_id(candidate,t) in passed for t in base),
                                    "Unsupported winning verdict")
                            winner=candidate
                            expected_receipt=(out["port"],True,None)
                    else:
                        require("winner" not in out,"Unexpected clean-base verdict")
                        require(completed_base is not None,"Missing clean-base observation")
                        role,kind,key,background,value=completed_base
                        require(role==e["role"] and kind==e["kind"] and pair==key and
                                background is e["background"] and (value is e["observed"] if value is not None
                                else e["observed"]=="unknown"),"Changed clean-base observation")
                        completed_base=None
                        if pair in previews:
                            awaiting[pair]=out["preview"]
                        if out["decision"]=="unknown":
                            base_status.pop(pair)
                        else:
                            base_status[pair]=out["decision"]+"ed"
                        if out["decision"]=="accept":
                            require(kind in ("probe","guard") and pair not in base,
                                    "Repeated or unknown base check")
                            base[pair] = kind
                    if out["tell"]:
                        expected_receipt = (out["port"],out["accepted"],None if out["accepted"] else pair)
                elif op=="dispatch" and out["winner"]=="none":
                    if "withdraw" in out:
                        cut=out["withdraw"]
                        watch=watches.get(cut["role"])
                        require(watch and watch.get("target")==cut["target"] and
                                watch["since-ms"]+watch["limit-ms"]==cut["until-ms"]<=now,
                                "Unjustified deadline withdrawal")
                        scheduled_cut=cut["role"],cut["target"]
                        continue
                    interrupts=list(out.get("interrupt",[]))
                    if out["recover"]!="none":
                        continue
                    for tool in out["tools"]:
                        actor=tool["role"]
                        if actor in experiments:
                            require(actor in queued and actor not in dispatched and tool["kind"]=="trial"
                                    and set(nodes[actor][1:])<=done.keys(),"Unexpected tool dispatch")
                            dispatched.add(actor)
                            upon.pop(actor,None)
                    if "preview" in out:
                        preview=out["preview"]
                        test=preview["test"]
                        keys=preview["candidates"] if "candidates" in preview else [preview["candidate"]]
                        scheduled_previews=[(test,key) for key in keys]
                        used=len(out["tools"])+sum(len(g["tests"]) for g in out["checks"])
                        require(keys and len(keys)==len(set(keys)) and set(keys)<=set(board["alternatives"])
                                and not set(keys).intersection(provisional)
                                and used+len(keys)<=board["tools"],"Invalid conditional dispatch")
                    for group in out["checks"]:
                        key=group["candidate"]
                        for check in group["tests"]:
                            pair=experiment_id(key,check)
                            require(key in candidates and check in checks and pair not in history,
                                    "Unknown or repeated scheduled check")
                            history[pair]=dict(candidate=key,test=check,experiment=pair,kind="pending",
                                               **{"prior-slot":prior_slots.setdefault(key,last_failure)})
                    require(sum(o["briefing"].get("continuation")!="invoke" for o in out["agents"])
                            <=board["agents"],"Model capacity exceeded")
                    for offer in out["agents"]:
                        require(offer["role"] not in experiments,"A tool consumed a model slot")
                        role=offer["role"]
                        seeds[role]=offer.get("patch","")
                        require(role not in calls,"Concurrent requests for the same actor")
                        watch=(upon if offer["kind"]=="delegate" else watches).pop(role,{})
                        if "limit-ms" in watch:
                            last_wait_ms=now-watch["since-ms"]
                            timeouts+=int(offer["signal"]["state"]=="expired")
                        saved=continuations.pop(role,None)
                        if offer["briefing"].get("continuation")=="invoke":
                            require(saved and saved["event"]==offer["continuation"] and
                                    saved["seed"]==seeds[role] and role not in admitted and
                                    role not in invoking and watch,"Invalid continuation dispatch")
                            samples[role]=briefings.activation(offer,facts,arrivals,split_times[role])
                            invoking[role]=dict(saved,scope=watch_scope(offer,len(facts)))
                            admitted[role]=("split",saved["body"],None)
                            continue
                        calls.add(role)
                        available=diagnostics.deliver(offer)
                        _,receipt=briefings.render(offer,facts,checks,list(pending),history,available,library,
                                                  arrivals=arrivals,split_ms=split_times.get(offer["role"],0))
                        samples[offer["role"]]=briefings.plan_inputs(receipt)
                        briefings.report_context(offer,reports,receipt)
                        require(offer["id"] not in deliveries,"Duplicate dispatch")
                        deliveries[offer["id"]]=(offer["role"],receipt,available)
                    opening=False
                    library=[]
                elif op=="dispatch" and out["winner"]!="none":
                    require(winner is None and out["winner"] in candidates,"Unknown or repeated winner")
                    winner = out["winner"]
                    require("pending" not in base_status.values() and "probe" in base.values() and
                            all(experiment_id(winner,t) in passed for t in base),
                            "Incomplete check coverage for winner")
                    expected_receipt = (out["port"],True,None)
                elif op=="resume":
                    require(expected_receipt is not None,"Receipt without verifier decision")
                    args = row["inputs"]
                    require(args["value"] is expected_receipt[1] and args["experiment"]==expected_receipt[2],
                            "Changed proof receipt")
                    resumed = pending.get(expected_receipt[0])
                    require(resumed and recorded.tickets[resumed["ticket"]]==args["ticket"],
                            "Unknown or stale proof ticket")
            elif row["kind"]=="opened":
                require(decisions.count==1 and not pending and recorded.snapshot(row["state"])==decisions.last,
                        "Changed opening state")
                if problem and problem!=source_context.digest(""):
                    reading=row["state"].get("reading")
                pending = {t["role"]:t for t in row["state"]["pending"]}
            elif row["kind"]=="receipt":
                request = row["request"]
                require(request==resumed and expected_receipt and (request["role"],row["value"],row.get("experiment"))==expected_receipt
                        and row["value"] is expected_receipt[1] and recorded.snapshot(row["state"])==decisions.last,
                        "Changed proof state")
                pending = {t["role"]:t for t in row["state"]["pending"]}
                expected_receipt = resumed = None
            elif row["kind"]=="submitted" and "action" in row:
                role=row["role"]
                require(role in replies,"Submission without a completed request")
                resolved=briefings.resolve({row["action"]:row["submission"]},replies.pop(role))
                require(resolved is not None,"Unknown private command reference")
                action,body=next(iter(resolved.items()))
                submitted_plans.pop(role,None)
                if action=="alongside":
                    first,second=body
                    action,body=next(iter(second.items()))
                    submitted_plans[role]=(*next(iter(first.items())),action)
                    if action=="split":
                        paired_splits[role]=body
                elif action in ("revise","split"):
                    submitted_plans[role]=(action,body,None)
                if action in ("probe","guard"):
                    submissions[role]=(action,body)
                if action=="command":
                    commands[role]=body
                if action=="drop":
                    drops[role]=role+"/"+body
            elif row["kind"]=="check_pair":
                role=row["target"]
                if role in paired_checks:
                    require(role in planning,"Paired check before planner launch")
                    kind,command,other=paired_checks.pop(role)
                else:
                    kind,command,other=admitted.pop(role,(None,None,None))
                key=experiment_id(base_commit,kind,command)
                require(kind in ("probe","guard") and kind==row["operation"] and other==row["alongside"]
                        and key==row["experiment"] and key not in base_status and role not in paired_bases,
                        "Changed paired check")
                submissions[role]=(kind,command)
                base_status[key]="pending"
                paired_bases[role]=key
                check_pairs+=1
            elif row["kind"]=="trial_start":
                role=row["target"]
                if role in experiments:
                    label,seed,experiment=experiments[role]
                    require(role in dispatched and role not in running_tools and
                            (row.get("tool"),row.get("seed"),row.get("experiment"))==(label,seed,experiment),
                            "Unapproved or changed experiment launch")
                    dispatched.remove(role)
                    running_tools.add(role)
                else:
                    require(not any(k in row for k in ("tool","seed","experiment")),"Unknown tool launch")
            elif row["kind"]=="tool_response" and row["role"] in running_tools:
                # When the checkout records its CLI transcript, the last
                # response is the trial itself, after optional patch setup.
                tool_outputs[row["role"]]=row["output"]
            elif row["kind"]=="work_start":
                role=row["target"]
                op=row["operation"]
                lane="base" if op in ("guard","probe") else "edit"
                require((role,lane) not in working,"Overlapping work on the same tree")
                key=row.get("experiment")
                if lane=="base":
                    require(role in submissions and op==submissions[role][0] and
                            key==experiment_id(base_commit,*submissions[role]) and
                            base_status.get(key)=="pending" and row["background"] is (role in paired_bases) and
                            paired_bases.pop(role,key)==key,"Changed base launch")
                working[role,lane]=(op,key,row.get("background",False))
            elif row["kind"]=="work_finish":
                role,op=row["target"],row["operation"]
                lane="base" if op in ("guard","probe") else "edit"
                started,key,background=working.pop((role,lane),(None,None,None))
                require(started==op and key==row.get("experiment"),"Unmatched work result")
                if op=="command":
                    require(role in commands and "diagnostic" in row,"Missing private command observation")
                    observed=diagnostics.add(base_commit,role,commands.pop(role),row["diagnostic"]["exit"])
                    require(type(row["diagnostic"].get("id")) is int and row["diagnostic"]==observed,
                            "Changed private command result")
                else:
                    require("diagnostic" not in row,"Unexpected private command result")
                if lane=="base":
                    require(completed_base is None and (type(row["value"]) is bool or row["value"] is None),
                            "Invalid base observation")
                    completed_base=(role,op,key,background,row["value"])
            elif row["kind"]=="shared":
                item=row["fact"]
                text=row["finding"]
                check_outcome(item,text,edition>=17)
                if item["source"] in experiments and item["kind"]=="trial":
                    actor=item["source"]
                    require(actor in measured and measured[actor] is None,"Unexpected tool evidence")
                    if actor in tool_outputs:
                        require(text.partition("\n")[2]==tool_outputs.pop(actor),"Changed experiment output")
                    measured[actor]=text[:2000]
                require(item["source"]==row["target"] and item["id"]==len(facts)+1 and
                        item["parent"]==item["source"].rpartition("/")[0] and
                        item["digest"]==fingerprint(text),"Changed shared observation")
                expected=admitted.get(item["source"])
                if "alongside" in row or (expected and expected[0]=="share"):
                    require(expected==("share",text,row.get("alongside")) and item["kind"]=="finding"
                            and set(item)=={"id","source","parent","kind","digest"} and row.get("command") is None,
                            "Changed paired finding")
                    admitted.pop(item["source"])
                    handoffs+=1
                if item["kind"] not in ("finding","proposal","trial"):
                    require(notice==(item["kind"],item.get("experiment"),item["source"]),
                            "Changed verification notice")
                    notice=None
                if item["kind"]=="accepted":
                    key=item["experiment"]
                    require(key in base and key not in checks and isinstance(row["command"],str)
                            and submissions.get(row["target"])==(base[key],row["command"]),
                            "Unverified check in briefing")
                    checks[key]=(row["target"],base[key],row["command"])
                facts[item["id"]]=(item,text)
                arrivals[item["id"]]=int(row["seconds"]*1000)
            elif row["kind"]=="model_request":
                receipt=row.get("briefing",{})
                expected=deliveries.pop(receipt.get("offer"),None)
                require(expected and expected[0]==row["role"] and
                        json.dumps(expected[1],sort_keys=True)==json.dumps(receipt,sort_keys=True),
                        "Changed or missing model briefing")
                if "guide" in receipt:
                    require(list(expected[1]["guide"])==list(receipt["guide"]),
                            "Changed instruction order")
                require(row["id"] not in requested,"Repeated model request")
                requested[row["id"]]=row["role"]
                grants[row["id"]]=expected[2]
                replies.pop(row["role"],None)
                request_times[row["id"]]=row["seconds"]
                delivered+=1
            elif row["kind"]=="model_response":
                key=row.get("requestId")
                require(requested.get(key)==row["role"],"Response without matching model briefing")
                if "delivery" in row:
                    delivery_ms(row,request_times[key])
                    reply_times[row["role"]]=reply_ms(request_times[key],row["delivery"]["polled"])
                else:
                    reply_times.pop(row["role"],None)
                requested[key]=None
                available=grants.pop(key)
                if row["finish"]=="stop":
                    replies[row["role"]]=available
                calls.remove(row["role"])
            elif row["kind"]=="preview":
                key,test,pair=row["sha256"],row["test"],row["experiment"]
                phase=row["phase"]
                require(pair==experiment_id(key,test) and candidates.get(key)==row["target"]
                        and pair not in history,"Mismatched conditional check")
                if phase=="start":
                    require(scheduled_previews and scheduled_previews.pop(0)==(test,key)
                            and key not in previews.get(test,{}) and
                            any(lane=="base" and value[1]==test for (_,lane),value in working.items()),
                            "Conditional check without running prerequisite")
                    previews.setdefault(test,{})[key]=pair
                    preview_count+=1
                elif phase=="held":
                    require(previews.get(test,{}).get(key)==pair and pair not in held and test not in awaiting and
                            base_status.get(test)=="pending","Invalid early result")
                    held[pair]=row
                else:
                    group=previews.get(test,{})
                    require(phase in ("admit","discard") and awaiting.get(test)==phase and
                            group and next(iter(group))==key and group.pop(key)==pair and row["held"] is (pair in held) and
                            not notice and (phase=="admit") == (test in checks),
                            "Unsupported conditional result")
                    if not group:
                        del previews[test],awaiting[test]
                    if phase=="admit":
                        history[pair]=dict(candidate=key,test=test,experiment=pair,kind="pending",
                                           **{"prior-slot":prior_slots.setdefault(key,last_failure)})
                    else:
                        discarded+=1
                        held.pop(pair,None)
            elif row["kind"]=="pruned" and "sha256" in row:
                require(row["sha256"] in candidates and row["sha256"] in decisions.last["pruned"],
                        "Unjustified candidate pruning")
                pruned.add(row["sha256"])
            elif row["kind"]=="check_superseded":
                key,test,pair=row["sha256"],row["test"],row["experiment"]
                require(edition>=2 and join and winner==row.get("by")==join["sha256"] and key!=winner and
                        candidates.get(key)==row["target"] and pair==experiment_id(key,test) and
                        history.get(pair,{}).get("kind")=="pending" and row.get("held") is (pair in held) and
                        "value" not in row and "ms" not in row,"Invalid superseded check")
                history[pair]["kind"]="superseded"
                held.pop(pair,None)
                superseded+=1
            elif row["kind"] in ("check_interrupt","check_released"):
                key,test,pair=row["sha256"],row["test"],row["experiment"]
                entry=history.get(pair,{})
                require(key in pruned and candidates.get(key)==row["target"] and
                        pair==experiment_id(key,test) and entry.get("candidate")==key and
                        entry.get("test")==test and "value" not in row and "ms" not in row,
                        "Mismatched check interruption")
                if row["kind"]=="check_interrupt":
                    require(interrupts and pair==interrupts.pop(0) and entry["kind"]=="pending"
                            and pair not in observations,"Unjustified check interruption")
                    entry["kind"]="cancelled"
                    stopping.add(pair)
                else:
                    require(pair in stopping,"Unrequested or duplicate check release")
                    stopping.remove(pair)
                    released+=1
            elif row["kind"]=="candidate":
                key = row["sha256"]
                require(key not in candidates,"Duplicate candidate")
                candidates[key] = row["target"]
                created_ms[key] = int(row["seconds"]*1000)
            elif row["kind"]=="check":
                key,test,pair = row["sha256"],row["test"],row["experiment"]
                require(row["value"] is None or type(row["value"]) is bool,"Invalid check observation")
                require(test in base and candidates.get(key)==row["target"] and
                        pair==experiment_id(key,test) and pair not in observations and
                        history.get(pair,{}).get("kind")=="pending","Mismatched check")
                observations[pair] = row["target"],row["value"]
                if pair in held:
                    require(not awaiting and next(iter(held))==pair,"Changed conditional result order")
                    early=held.pop(pair)
                    require("value" in early and early["value"] is row["value"] and early["ms"]==row["ms"],
                            "Changed early result")
                require(type(row.get("ms")) is int and row["ms"]>0,"Invalid verifier duration")
                history[pair]["ms"]=row["ms"]
            elif row["kind"]=="pair_declined":
                role=row["target"]
                require(role in admitted and admitted[role][2] in ("try","use"),"Unexpected declined pair")
                admitted.pop(role)
            elif row["kind"]=="sandbox_reserve":
                key=row["request"]
                require(not planned and reserve_ms>0 and requested.get(key)==row["target"]
                        and row["target"] not in retired and type(row["success"]) is bool
                        and (row["seconds"]-request_times[key])*1000>=reserve_ms,
                        "Unexpected sandbox reservation")
                reserved=row["success"]
                reserve_ms=0
            elif row["kind"]=="sandbox_claimed":
                require(reserved and not claimed and row["target"] in planning,
                        "Unexpected sandbox claim")
                claimed=True
                if preparing:
                    prepared_role=row["target"]
            elif row["kind"]=="planning":
                role=row["target"]
                active=invoking.get(role)
                require(row.get("resume")== (active["event"] if active else None),
                        "Changed continuation origin")
                require(all(type(row["observations"][k]) is int for k in ("timeouts","last-wait-ms"))
                        and row["observations"]["timeouts"]==timeouts and
                        row["observations"]["last-wait-ms"]==last_wait_ms,"Changed delegation observations")
                require(row["observations"]["sandbox-reserved"]==int(reserved and not planned),
                        "Changed sandbox availability")
                planned=True
                kind,source,other=admitted.pop(role,(None,None,None))
                revision=row.get("revision",False)
                require(kind and revision is (kind=="revise") and other==row.get("alongside")
                        and role not in planning,"Changed planning request")
                if isinstance(source,dict):
                    require(kind=="split" and briefings.bound_plan(source) and
                            row.get("grants")==list(source["tools"]) and row.get("seed")==seeds[role] and
                            (not row["seed"] or row["seed"] in candidates),"Changed experiment scope")
                    scopes[role]=(source["tools"],row["seed"])
                    source=source["source"]
                else:
                    require("grants" not in row and "seed" not in row,"Unexpected experiment scope")
                window={} if revision else samples.get(role,{})
                observed=briefings.plan_inputs(row["observations"])
                require(json.dumps(observed,sort_keys=True)==json.dumps(window,sort_keys=True),
                        "Changed experiment history")
                plan_start[role]=row["seconds"]
                check_resources(row["observations"],row["seconds"])
                planning[role]=(row["observations"],incumbent if revision else None,source,other)
                paired+=int(other is not None)
            elif row["kind"]=="plan_cancelled":
                role=row["target"]
                invoking.pop(role,None)
                scopes.pop(role,None)
                require(role in planning and (join or role in retired),"Unexpected plan cancellation")
                planning.pop(role)
                plan_start.pop(role)
                cancelled+=1
            elif row["kind"]=="yielded":
                actor=row["target"]
                if actor in experiments:
                    require(actor in running_tools and actor in measured and measured[actor]==row["report"],
                            "Changed experiment report")
                    tool_reports[actor]=measured.pop(actor)
                    running_tools.remove(actor)
                done[row["target"]]=True
                reports[row["target"]]=row["report"]
            elif row["kind"]=="retired":
                running_tools.discard(row["target"])
                continuations.pop(row["target"],None)
                if "by" in row:
                    require(retirements and (row["by"],row["target"])==retirements.pop(0),
                            "Changed withdrawn role")
                else:
                    require(join is not None,"Early retirement without withdrawal")
                watches.pop(row["target"],None)
                calls.discard(row["target"])
                retired.add(row["target"])
            elif row["kind"]=="rejected":
                role=row["target"]
                invoking.pop(role,None)
                scopes.pop(role,None)
                plan_start.pop(role)
                if role in compiled:
                    compiled.pop(role)
                else:
                    require(role in planning,"Rejected plan was not pending")
                    returned[role]=("result",planning.pop(role)[3] is not None)
            elif row["kind"]=="retained" and row.get("revision"):
                require(retained==row["target"] and row["actions"]==len(incumbent),
                        "Unapproved check strategy retained")
                retained=None
            elif row["kind"]=="plan" and "source" in row:
                # The only generated source path is the credential-free child.
                role = row["target"]
                finished=planning if row.get("revision") else compiled
                metrics,initial,source,other=finished.pop(role,(None,None,None,None))
                revision=initial is not None
                require(metrics and source==row["source"] and
                        json.dumps(row.get("observations"),sort_keys=True)==json.dumps(metrics,sort_keys=True)
                        and revision is row.get("revision",False),
                        "Changed planning observations")
                elapsed=plan_ms(plan_start.pop(role),row["seconds"])
                if revision:
                    last_plan=elapsed
                    returned[role]=("result",other is not None)
                active=invoking.pop(role,None)
                prior = initial if revision else active["prior"] if active else lineage.get(role,[])
                require((type(row.get("reused")) is bool if active else "reused" not in row)
                        and not (row.get("reused") and row.get("sandbox_use",0)<2),
                        "Invalid continuation execution")
                require(row.get("prior",[])==prior and fingerprint(row["state"]["program"])==policy_hash,
                        "Changed inherited strategy or controller")
                restored = send("replay-plan",source=row["source"],prior=prior,observations=metrics,
                                revision=revision,**(dict(origin=active["history"]) if active else {}))
                require("error" not in restored,"Isolated strategy replay failed")
                expected = {k:v for k,v in row["state"].items() if k!="program"}
                require(json.dumps(restored,sort_keys=True)==json.dumps(expected,sort_keys=True),
                        "Isolated strategy replay diverged")
                if revision:
                    require(challenger is None,"Overlapping comparison records")
                    challenger=(role,restored)
                    continue
                tools,seed=scopes.pop(role,({},""))
                bound=briefings.plan_bindings(restored)
                labels=[r["tool"] for r in bound]
                trial_count+=len(bound)
                jobs=sum(map(len,restored["waves"]))
                require((bound,jobs)==assignments.pop(role,None) and set(labels)<=tools.keys()
                        and len(set(labels))==len(bound)<=limits["width"] and trial_count<=limits["trials"],
                        "Changed approved experiments")
                require(len(nodes)+jobs<=limits["actors"] and
                        len(nodes)-len(experiments)+jobs-len(bound)<=limits.get("authors",limits["actors"]),
                        "Exceeded graph or author limit")
                for binding in bound:
                    label=binding["tool"]
                    experiments[role+"/"+binding["id"]]=(label,seed,experiment_id(base_commit,seed,tools[label]))
                require(bool(restored.get("continuation"))==(role in armed),
                        "Changed continuation admission")
                if role in armed:
                    armed.remove(role)
                    remaining={k:v for k,v in tools.items() if k not in labels}
                    body=dict(source=source,tools=remaining) if remaining else source
                    history_inputs=(active["history"] if active else [])+[metrics]
                    continuations[role]=dict(event=row["id"],body=body,prior=prior,
                                             history=history_inputs,seed=seeds[role])
                    if "margin-ms" in restored:
                        require(role in reply_times and active,"Missing continuation clocks")
                        continuations[role]["cost"]={"margin-ms":restored["margin-ms"],
                                                     "split-ms":elapsed,"reply-ms":reply_times[role]}
                # The callback closes over the original prior. Its first
                # split may already have retained a newer strategy for
                # descendants. Keep that strategy unless replaced.
                lineage[role] = restored.get("retained",lineage.get(role,[]))
                if "basis" in restored:
                    learned=(role,len(lineage[role]))
                split_times[role]=elapsed
                if "wake" in restored and other is None:
                    watches[role]=plan_watch(role,restored,len(facts),int(row["seconds"]*1000),
                                             active["scope"] if active else None)
                for wave in restored["waves"]:
                    for job in wave:
                        child = role+"/"+job["id"]
                        require(child not in priorities,"Reused actor identity")
                        lineage[child] = lineage[role]
                        split_times[child]=elapsed
                        priorities[child] = job.get("priority",{})
                        nodes[child]=[role,*(role+"/"+name for name in job["needs"])]
                        if "upon" in job:
                            edge=job["upon"]
                            upon[child]=dict(edge,roles=[role+"/"+name for name in edge["roles"]],since=len(facts))
                revisions += 1
            elif row["kind"]=="plan" and row["target"]!="architect":
                role=row["target"]
                trial_count+=sum(map(len,row["state"]["waves"]))
                trial_nodes.setdefault(role,[]).extend(role+"/"+job["id"]
                    for wave in row["state"]["waves"] for job in wave)
            elif row["kind"]=="join":
                require(join is None and winner and decisions.last.get("status")=="completed" and
                        resumed is None and expected_receipt is None,"Missing proof or repeated supported join")
                join = row
    require(join and winner and join["sha256"]==winner and decisions.count>0,
            "Incomplete decision trace")
    require(not planning and not returned and not admitted and not compiled
            and not paired_splits and not paired_checks,
            "Incomplete planner lifecycle")
    require(not invoking and not armed and not continuations,"Incomplete continuation lifecycle")
    require(not scopes and not assignments and not dispatched and not measured and not running_tools
            and experiments.keys()<=tool_reports.keys()|retired,"Incomplete experiment lifecycle")
    require(not retirements and scheduled_cut is None,"Incomplete withdrawal")
    require(not interrupts and not stopping,"Incomplete check interruption")
    require(edition==1 or all(r["kind"]!="pending" for r in history.values()),"Unclosed verifier request")
    require(not paired_bases and completed_base is None and "pending" not in base_status.values(),
            "Incomplete base lifecycle")
    require(not scheduled_previews and not previews and not awaiting and not held,
            "Incomplete conditional check lifecycle")
    require(retained is None and challenger is None,"Incomplete check order revision")
    require(learned is None,"Missing learned strategy receipt")
    require(not notice and not observations and expected_receipt is None and join["checks"]==list(base) and
            join["winner"]==candidates[winner],"Incomplete or mismatched evidence")
    require(decisions.last.get("status")=="completed" and not decisions.last["pending"] and
            decisions.last["support"]==join["support"]>0,"Unsupported replay result")
    require(len(winner)==64 and all(ch in "0123456789abcdef" for ch in winner),
            "Invalid candidate identity")
    require(digest(path/"changes"/(winner+".patch"))==winner,"Changed winner bytes")
    submission = path/"submission.patch"
    if submission.exists():
        require(digest(submission)==winner,"Changed final submission")
    return dict(decisions=decisions.count,plans=revisions,comparisons=comparisons,paired=paired,check_pairs=check_pairs,
                previews=preview_count,discarded=discarded,cancelled=cancelled,released=released,
                briefings=delivered,winner=winner,support=join["support"],superseded=superseded,handoffs=handoffs)


if __name__=="__main__":
    from solve import bridge
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task",type=Path,help="Private protocol 3 task folder containing events.jsonl")
    opts = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp,bridge(Path(tmp)) as send:
        print(json.dumps(replay(opts.task,send),indent=2))
