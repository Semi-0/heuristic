"""Nonblocking effects for seek.lain and frontier.lain. One writer owns the search."""
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, SimpleQueue
from dataclasses import dataclass, field, replace
import hashlib
import json
import re
import subprocess
import threading
import time
import uuid

from score import require, digest
from policy_replay import Decisions, experiment_id, SEARCH_MS
from review import carried_roles, plan_ms, plan_watch, reply_ms, trial_outcome, watch_scope
from solve import SYSTEM, Worker, audit_transport, pilot
import briefings
import source_context

class Tools:
    """Track only containers created by this search, including disposable copies."""
    def __init__(self):
        self.lock = threading.Lock()
        self.active = {}
        self.current = threading.local()
        self.reaper = ThreadPoolExecutor(max_workers=1,thread_name_prefix="release")
        self.closed = False

    def interruptible(self, stop, fn, *args):
        # A job may use several tools (apply, then verify). A pool thread
        # can later serve a different experiment on the same actor.
        self.current.stop = stop
        try:
            if stop.is_set():
                raise pilot.Stop("cancelled")
            return fn(*args)
        finally:
            del self.current.stop

    def check(self, stop, fn, command, patch):
        return self.interruptible(stop,fn,command,patch)

    def run(self, arm, command):
        stop = getattr(self.current,"stop",None)
        with self.lock:
            if self.closed or stop is not None and stop.is_set():
                raise pilot.Stop("cancelled")
            require(arm.name not in self.active,"Simultaneous use of one container")
            self.active[arm.name]=stop
        try:
            return arm.tool("cli", [command])
        finally:
            with self.lock:
                self.active.pop(arm.name)

    def interrupt(self,stop):
        with self.lock:
            stop.set()
            if stop in self.active.values():
                self.reaper.submit(self.drain)

    def remove(self,names):
        subprocess.run(["docker","rm","-f",*names], capture_output=True, timeout=15)

    def drain(self):
        # A docker run may still be starting when its sibling succeeds.
        while True:
            with self.lock:
                names=tuple(name for name,stop in self.active.items()
                            if self.closed or stop is not None and stop.is_set())
            if not names:
                return
            self.remove(names)
            time.sleep(.05)

    def close(self):
        with self.lock:
            self.closed=True
        self.reaper.shutdown(wait=True)
        self.drain()


@dataclass(frozen=True)
class Continuation:
    event: str
    source: str
    history: tuple
    prior: tuple
    tools: dict
    seed: str
    margin_ms: int | None = None
    scope: tuple | None = None


@dataclass
class Actor:
    role: str
    brief: str
    needs: tuple = ()
    worker: object = None
    patch: str = ""
    mode: str = "ready"
    notes: list = field(default_factory=list)
    audited: bool = False
    group: int = 0
    children: list = field(default_factory=list)
    strategy: tuple = ()
    priority: dict = field(default_factory=dict)
    upon: dict = None
    planning: str = ""
    planned_at: float = 0
    split_ms: int = 0
    reply_ms: int = 0
    plan_inputs: dict = field(default_factory=dict)
    tool: str = ""
    continuation: Continuation | None = None


@dataclass
class Effect:
    kind: str
    actor: Actor
    args: tuple
    key: str = field(default_factory=lambda: uuid.uuid4().hex)
    background: bool = False
    started: float = 0
    stop: threading.Event | None = None

    @property
    def role(self):
        return self.args[0] if self.kind=="trial" else self.actor.role

    def offer(self,depth,created_ms,diagnostics,base_tests):
        offer = dict(id=self.key,role=self.role,kind=self.kind,
                     needs=dict.fromkeys(self.actor.needs, True),priority=self.actor.priority)
        if self.kind=="base":
            offer.update(operation=self.args[0],test=self.args[2])
        if self.kind=="trial" and self.actor.tool and self.actor.upon:
            offer["gate"]=self.actor.upon
        if self.kind in ("continue","delegate"):
            observed=diagnostics.observations(self.role,base_tests)
            if observed:
                offer["diagnostics"]=observed
            offer.update(subject=self.args[0] if self.args else "",patch=self.actor.patch,planning=bool(self.actor.planning),
                         children=bool(self.actor.children),depth=depth-self.actor.role.count("/"))
            if offer["subject"]:
                offer["since-ms"]=created_ms[offer["subject"]]
            watch=self.actor.upon if self.kind=="delegate" else (self.args[1] if len(self.args)>1 else None)
            if watch is not None:
                offer["watch"]=watch
            if self.actor.continuation is not None:
                offer["continuation"]=self.actor.continuation.event
                margin=self.actor.continuation.margin_ms
                if margin is not None:
                    offer["wake-cost"]={"margin-ms":margin,"split-ms":self.actor.split_ms,
                                        "reply-ms":self.actor.reply_ms}
        return offer


class Exploration:
    def __init__(self, task, root, path, send, journal, stages, worker_type=Worker, audit=audit_transport, *, capacity=None, reserve=1):
        require(capacity is None or type(capacity) is int and capacity>0,"Invalid model capacity")
        require(type(reserve) is int and reserve in (0,1),"Invalid planner reserve")
        self.reserve,self.reserve_ms,self.reserved=reserve,0,False
        self.capacity = capacity
        self.task, self.root, self.path = task,root,path
        self.send = Decisions(send,journal)
        self.journal, self.stages, self.worker_type, self.audit = journal, stages, worker_type, audit
        self.actors, self.reports = {}, {}
        self.queue, self.local, self.remote = {}, {}, {}
        self.completed = SimpleQueue()
        self.changes, self.checks, self.results = {}, {}, {}
        self.created_ms,self.alarm_ms={},0
        self.timeouts,self.last_wait_ms=0,0
        self.facts = {}
        self.arrivals = {}
        self.library = []
        self.diagnostics=briefings.Diagnostics()
        self.pruned = set()
        self.base_tests = {}
        self.previews, self.held = {}, {}
        self.candidate = None
        self.tools = Tools()
        self.retired = set()
        self.trials = 0
        self.refutations = 0
        self.ranking, self.incumbent = [], []
        self.last_failure,self.prior_slots=0,{}
        self.proposals = set()
        self.last_plan_ms = 0
        self.winner = None

    def event(self, name, **fields):
        return self.journal.event("owner",name,**fields)

    def progress(self):
        self.journal.progress("running", self.stages)

    def queue_effect(self, kind, actor, *args, background=False):
        effect = Effect(kind, actor, args,background=background)
        self.queue[effect.key] = effect

    def actor(self, role, brief, needs=(), strategy=(), priority=None, upon=None, *, split_ms=0, experiment=None):
        a = self.actors[role] = Actor(role,brief,tuple(needs),strategy=strategy,priority=priority or {},
                                      upon=upon,split_ms=split_ms)
        self.stages[role] = "pending"
        if experiment is None:
            self.queue_effect("delegate",a,"")
        else:
            author,a.tool,command,seed=experiment
            a.worker=author.worker
            self.queue_effect("trial",a,role,command,seed,0)

    def follow(self,a,after,note="",subject="",*,watch=None):
        """Interpret the lifecycle command issued by the Lain policy."""
        if a.role in self.retired:
            return
        if after=="request":
            if note:
                a.notes.append(note)
            if a.mode!="ready":
                self.queue_effect("continue",a,subject,watch)
                a.mode = "ready"
        elif after=="remember":
            if note:
                a.notes.append(note)
        elif after=="finish":
            self.reports[a.role] = note
            self.stages[a.role] = a.mode = "done"
            self.event("yielded",target=a.role,report=note[:2000])
        elif after in ("wait","testing"):
            a.mode = "waiting" if after=="wait" else after
        else:
            require(after=="none","Unknown lifecycle transition")

    def resources(self):
        return dict(checks=len(self.checks),revisions=self.limits["revisions"]-len(self.proposals),
                    failures=sum(row["kind"]=="failed" for row in self.results.values()),
                    slots=self.limits["tools"],**{
                        "check-ms":sum(row.get("ms",0) for row in self.results.values()),
                        "last-plan-ms":self.last_plan_ms,
                        "remaining-ms":max(0,SEARCH_MS-int((time.monotonic()-self.journal.start)*1000))})

    def react(self,a,kind,*,group=0,previous="unseen",units=1,alongside=None,background=False,assignments=None):
        budget = dict(self.resources(),actors=self.limits["actors"]-len(self.actors),width=self.limits["width"],
                      trials=self.limits["trials"]-self.trials,units=units,
                      depth=self.limits["depth"]-a.role.count("/"))
        facts = dict(kind=kind,role=a.role,mode=a.mode,group=group,current=a.group,
                     patch=bool(a.patch),children=len(a.children),depth=a.role.count("/"),
                     previous=previous,budget=budget,planning=bool(a.planning),background=background)
        if alongside is not None:
            facts["alongside"]=alongside
        if assignments:
            facts.update(assignments)
        return self.send("react",event=facts)

    def feedback(self,a,note,subject="",*,background=False):
        self.follow(a,self.react(a,"result",background=background)["after"],note,subject)

    def share(self,role,note,kind="finding",*,subject=None,experiment=None,command=None,alongside=None):
        # The policy sees immutable references. Only the renderer reads bodies.
        index=len(self.facts)+1
        fact=dict(id=index,source=role,parent=role.rpartition("/")[0],kind=kind,digest=briefings.fingerprint(note))
        if subject:
            fact["subject"]=subject
        if experiment:
            fact["experiment"]=experiment
        fact.update(trial_outcome(fact,note))
        self.facts[index]=(fact,note)
        self.event("shared",target=role,fact=fact,finding=note,command=command,
                   **({"alongside":alongside} if alongside else {}))
        self.arrivals[index]=int(self.journal.at["owner"]*1000)

    def ticket(self, role):
        return next((t for t in self.state["pending"] if t["role"]==role), None)

    def receipt(self, port, role, value, experiment=None):
        ticket = self.ticket(port)
        require(ticket, "No open proof obligation")
        self.state = self.send("resume", ticket=ticket["ticket"], value=value, experiment=experiment)
        self.event("receipt",target=role,request=ticket,value=value,state=self.state,
                   experiment=experiment,dependsOn=self.journal.last.get(role))
        if not value:
            self.refutations += 1
            retry = self.ticket(port)
            require(retry and retry["checkpoint"]==ticket["checkpoint"] and
                    retry["kind"]=="repair" and retry["ticket"]!=ticket["ticket"],
                    "Did not restore the failed branch")
            require(self.known(port,experiment), "Lost the supported rejection")

    def known(self, port, experiment):
        t = self.ticket(port)
        return bool(t and t["kind"]=="repair" and
                    self.send("known",ticket=t["ticket"],experiment=experiment)["known"])

    def observations(self):
        return {**self.resources(),"actors-left":self.limits["actors"]-len(self.actors),
                "timeouts":self.timeouts,"last-wait-ms":self.last_wait_ms,
                "sandbox-reserved":int(self.reserved),
                "trials-left":self.limits["trials"]-self.trials,
                "agents":self.limits["agents"], "tools":self.limits["tools"],
                "inflight":len(self.remote)+len(self.local), "refutations":self.refutations,
                "requests":len(self.journal.requests), "tokens":self.journal.tokens,
                "candidates":len(self.changes),
                "elapsed-ms":int((time.monotonic()-self.journal.start)*1000),
                "policy-ms":int(self.send.seconds*1000)}

    def board(self,a,offer):
        packet=offer["briefing"]
        goals=[t["role"] for t in self.state["pending"]]
        require(offer["role"]==a.role,"Misdirected agent briefing")
        available=self.diagnostics.deliver(offer)
        evidence,receipt=briefings.render(offer,self.facts,self.checks,goals,self.results,available,self.library,
                                          arrivals=self.arrivals,split_ms=a.split_ms)
        reports=briefings.report_context(offer,self.reports,receipt)
        peers=", ".join(x.role+" "+x.mode for x in self.actors.values())
        changes=", ".join(k[:12]+" by "+role+(" (refuted)" if k in self.pruned else "")
                          for k,(_,_,role) in list(self.changes.items())[-packet["patches"]:])
        status=(f"\nActors: {peers}. Your patch: {a.patch[:12] or 'clean'}. "
                f"\nSearch observations: {json.dumps(self.observations())}. "
                f"Shared diffs: {changes}.\n")
        if packet["revise"]:
            status+=f"Last failed check slot: {self.last_failure} (0 if none). "
            status+="Ranks in slot order (after rows start at 0, empty or stale uses registration order): "+str(self.ranking)+"\n"
            status+="Selected check strategy (untrusted source): "+json.dumps(self.incumbent)[-1800:]+"\n"
        if a.strategy and packet["split"]:
            status+="Inherited untrusted strategy: "+json.dumps(a.strategy)[-3000:]+"\n"
        return status,evidence,receipt,briefings.instructions(packet),available,reports

    def request(self,a,board,notes):
        status,evidence,receipt,brief,available,reports=board
        if a.worker is None:
            context = "\nYour initial focus: "+a.brief+reports
            a.worker = self.worker_type(self.task,a.role,self.path/"actors"/a.role/"session",
                                        self.journal,brief=brief,context=context)
            a.worker.tools = self.tools
            a.original = a.worker.messages[1]["content"]
        w = a.worker
        if notes:
            w.feedback("\n".join(notes))
        # Keep a single fresh board even after context compaction.
        w.messages[0]["content"] = SYSTEM+brief
        w.messages[1]["content"] = a.original + status + f"{int(w.remaining())} seconds left.\n" + evidence
        w.briefing = (evidence,receipt)
        a.plan_inputs=briefings.plan_inputs(receipt)
        w.recall = available
        return w.request()

    def start_plan(self,a,effect,source,revision,alongside=None,*,resume=None):
        tools={}
        if effect=="compile" and briefings.bound_plan(source):
            source,tools=source["source"],source["tools"]
        require(not a.planning and isinstance(source,str),"Conflicting planner request")
        if effect=="revise":
            require(self.resources()["revisions"]>0 and revision and revision not in self.proposals,
                    "Invalid revision admission")
            self.proposals.add(revision)
            prior=self.incumbent
        else:
            require(effect=="compile" and len(self.actors)<self.limits["actors"]
                    and a.role.count("/")<self.limits["depth"],"Invalid planner admission")
            prior=a.strategy
        key=uuid.uuid4().hex
        facts=self.observations()
        if effect=="compile":
            facts.update(a.plan_inputs)
        # A real request supersedes the one-shot delayed reservation.
        self.reserve_ms,self.reserved=0,False
        # A concurrent edit can change the author's working tree before the
        # planner returns. Bind grants to this immutable revision only.
        seed=a.patch
        extra,link={},{}
        if resume:
            require(effect=="compile" and resume.source==source and not alongside
                    and a.patch==resume.seed,"Stale continuation")
            prior,tools=resume.prior,resume.tools
            extra=dict(origin=resume.history)
            link=dict(resume=resume.event)
        scope=dict(seed=seed,grants=list(tools)) if tools else {}
        self.event("planning",target=a.role,revision=effect=="revise",observations=facts,alongside=alongside,**scope,**link)
        a.planned_at=self.journal.at["owner"]
        self.send("start",id=key,source=source,prior=prior,observations=facts,revision=effect=="revise",**extra)
        a.planning=key
        args=(source,facts,prior)
        if effect=="compile":
            args+=(tools,seed,resume)
        self.remote[key]=Effect(effect,a,args,background=alongside is not None)

    def queue_base(self,a,op,cmd,key,alongside=None):
        require(key and key not in self.base_tests,"Repeated base effect")
        self.base_tests[key]="pending"
        if alongside:
            self.event("check_pair",target=a.role,operation=op,alongside=alongside,experiment=key)
        self.queue_effect("base",a,op,cmd,key,background=bool(alongside))

    def model(self, a, reply, call):
        if not a.audited:
            self.audit(self.root, [call])
            a.audited = True
        action = a.worker.step(dict(reply,requestId=call["id"]),explore=True)
        op,arg = next(iter(action.items())) if action else ("invalid","")
        companion=None
        other_test=None
        if op=="alongside":
            left,right=arg
            op,arg=next(iter(right.items()))
            other,source=next(iter(left.items()))
            if other in ("probe","guard"):
                other_test=experiment_id(self.task["base_commit"],other,source)
            companion=dict(kind=other,previous=self.base_tests.get(other_test,"unseen"))
            if other=="split" and briefings.bound_plan(source):
                companion["grants"]=list(source["tools"])
        else:
            other,source=op,arg
        test = experiment_id(self.task["base_commit"],op,arg) if op in ("guard","probe") else None
        previous = self.base_tests.get(test,"unseen")
        revision=None
        if other=="revise":
            revision = experiment_id(source,self.incumbent,list(self.checks),list(self.results.values()))
            seen = "seen" if revision in self.proposals else "unseen"
            if companion is None:
                previous=seen
            else:
                companion["previous"]=seen
        grants=dict(grants=list(arg["tools"])) if op=="split" and briefings.bound_plan(arg) else None
        decision = self.react(a,op,previous=previous,alongside=companion,assignments=grants,
                              units=len(arg) if isinstance(arg,dict) else 1)
        effect,note = decision["effect"],""
        if effect=="edit":
            self.queue_effect("command",a,op,arg)
        elif effect=="adopt":
            keys = [k for k in self.changes if len(arg)>=8 and k.startswith(arg)]
            if len(keys)!=1:
                if "background" in decision:
                    self.event("pair_declined",target=a.role)
                return self.feedback(a,"Choose one known patch ID.")
            self.queue_effect("command",a,op,keys[0])
        elif effect=="fork":
            if not self.trial_group(a,arg):
                if "background" in decision:
                    self.event("pair_declined",target=a.role)
                return self.feedback(a,"Use fresh lowercase hypothesis names and shell strings within the trial limits.")
        elif effect=="base":
            self.queue_base(a,op,arg,test)
        elif effect=="prune":
            self.event("pruned",target=a.role,experiment=test)
            note = "This exact check is "+self.base_tests[test]+". Use the board."
        elif effect=="capacity":
            note = "Outside the available budget or group size. Continue directly or reduce fan-out."
        elif effect=="skip-revision":
            note = "No check-order experiment available with this evidence, capacity and time left. Continue directly."
        elif effect=="duplicate":
            note = "This revision was already tried with the same observations. Continue with the edit."
        elif effect in ("revise","compile"):
            self.start_plan(a,effect,arg,revision)
        elif effect=="busy":
            note = "Your previous plan is still running. Continue independent work."
        elif effect=="incompatible":
            note = "Neither action ran. Pair a finding, fresh check or available plan with independent work, or send one action."
        elif effect=="share":
            self.share(a.role,arg)
            note = arg if decision["after"]=="finish" else "Shared."
        elif effect=="withdraw":
            note = self.withdraw(a,arg)
        elif effect=="missing":
            note = "Still missing evidence. Submit a probe or implement the fix."
        else:
            require(effect=="feedback","Unknown action effect")
        if decision.get("background")=="share":
            # Commit the notice only after the foreground effect was admitted.
            # The next dispatch can consume it before that effect finishes.
            require(other=="share" and isinstance(source,str) and source.strip(),"Invalid shared finding")
            self.share(a.role,source,alongside=op)
        elif decision.get("background")=="base":
            self.queue_base(a,other,source,other_test,op)
        elif "background" in decision:
            self.start_plan(a,decision["background"],source,revision,op)
        self.follow(a,decision["after"],note)

    def withdraw(self,a,name):
        target = a.role+"/"+name
        if target not in a.children or target in self.retired:
            return "Choose one active direct child by name."
        nodes = [dict(id=role,sources=[role.rpartition("/")[0],*child.needs],
                      providers=(child.upon or {}).get("roles",[]))
                 for role,child in self.actors.items()]
        nodes.extend(dict(id=role,sources=[role.rpartition("/")[0]])
                     for owner in self.actors.values() for role in owner.children
                     if role not in self.actors)
        decision = self.send("withdraw",nodes=nodes,target=target)
        roles = decision["roles"]
        require(all(r in self.stages and r.startswith(a.role+"/") for r in roles),
                "Withdrawal outside delegated scope")
        # Lain specifies the surviving alternatives. The effect boundary
        # can only narrow an unconsumed subscription within this delegation.
        for role,providers in decision["watches"].items():
            watch=self.actors[role].upon
            require(watch and role.startswith(a.role+"/") and role not in roles and
                    providers and providers==[p for p in watch["roles"] if p not in roles],
                    "Invalid provider update")
            self.actors[role].upon=dict(watch,roles=providers)
        for role in roles:
            if role in self.retired:
                continue
            self.retired.add(role)
            if role in self.actors:
                self.actors[role].upon=None
                self.actors[role].mode="retired"
            self.stages[role]="stopped"
            self.event("retired",target=role,by=a.role)
        # Verification of an immutable proposal is independent of its author's
        # continued participation. Never cancel an already submitted check.
        for key,e in list(self.queue.items()):
            if e.role in self.retired and e.kind not in ("base","verify"):
                del self.queue[key]
        for job,e in self.local.items():
            if e.role in roles and e.kind=="trial" and not e.stop.is_set():
                self.tools.interrupt(e.stop)
                job.cancel()
        for key,e in list(self.remote.items()):
            if e.role in self.retired:
                self.send("cancel-one",id=key)
                if key==e.actor.planning:
                    self.event("plan_cancelled",target=e.role)
                    e.actor.planning=""
                del self.remote[key]
        return "Withdrawn: "+", ".join(roles)

    def split(self, a, source, facts, prior, tools, seed, resume, background, graph, sandbox_use, reused=None, **timing):
        roles = [a.role+"/"+j["id"] for w in graph.get("waves",[]) for j in w]
        scope=resume.scope if resume else None
        if "carry" in graph:
            try:
                carried_roles(a.role,graph,scope)
            except ValueError as exc:
                graph={"error":str(exc)}
        if "error" in graph or any(r in self.stages for r in roles):
            reason = graph.get("error","Use fresh names within the delegation limit.")
            self.event("rejected",target=a.role,reason=reason,sandbox_use=sandbox_use,**timing)
            return self.feedback(a,"Continue directly or revise your hypotheses. "+reason,background=background)
        bindings=briefings.plan_bindings(graph)
        assignments=dict(bindings=bindings,grants=list(tools)) if tools or bindings else None
        if graph.get("continuation"):
            assignments=dict(assignments or {},continuation=True)
        decision = self.react(a,"compiled",units=len(roles),background=background,assignments=assignments)
        if decision["effect"] in ("capacity","unbound","incompatible"):
            reason=("Use a distinct tool from this split for each experiment." if decision["effect"]=="unbound"
                    else "Use on-wake with a standalone split." if decision["effect"]=="incompatible"
                    else "Team no longer fits. Revise it or continue directly.")
            self.event("rejected",target=a.role,reason=reason,sandbox_use=sandbox_use,**timing)
            return self.follow(a,decision["after"],reason)
        require(decision["effect"]=="delegate","Unexpected compiled plan decision")
        require(len(self.actors)+len(roles)<=self.limits["actors"],"Too many actors")
        selected=decision.get("experiments",[])
        labels=[r["tool"] for r in selected]
        require(selected==bindings and len(set(labels))==len(labels)<=self.limits["width"]
                and set(labels)<=tools.keys() and self.trials+len(selected)<=self.limits["trials"],
                "Unapproved experiment assignment")
        authors=sum(not actor.tool for actor in self.actors.values())
        require(authors+len(roles)-len(selected)<=self.limits.get("authors",self.limits["actors"]),
                "Author limit exceeded")
        self.trials+=len(selected)
        operations={r["id"]:r["tool"] for r in selected}
        base=self.changes[seed][1] if selected and seed else None
        require((type(reused) is bool if resume else reused is None),"Unexpected planner checkpoint")
        event=self.event("plan",target=a.role,source=source,state=graph,prior=prior,
                         observations=facts,sandbox_use=sandbox_use,**timing,
                         **(dict(reused=reused) if reused is not None else {}))
        if graph.get("continuation"):
            require(not background and "wake" in graph and a.continuation is None,"Unexpected continuation")
            remaining={k:v for k,v in tools.items() if k not in labels}
            history=(resume.history if resume else ())+(facts,)
            a.continuation=Continuation(event,source,history,tuple(prior),remaining,seed,
                                        graph.get("margin-ms"))
        accepted_ms=int(self.journal.at["owner"]*1000)
        a.split_ms=plan_ms(a.planned_at,self.journal.at["owner"])
        if "retained" in graph:
            a.strategy = tuple(graph["retained"])
            self.event("retained",target=a.role,actions=len(a.strategy))
        a.children.extend(roles)
        for wave in graph["waves"]:
            for job in wave:
                edge=job.get("upon")
                watch=(dict(edge,roles=[a.role+"/"+name for name in edge["roles"]],since=len(self.facts))
                       if edge else None)
                label=operations.get(job["id"])
                self.actor(a.role+"/"+job["id"],job["owns"][0]+". "+job["brief"],
                           [a.role+"/"+d for d in job["needs"]],a.strategy,job.get("priority"),watch,
                           split_ms=a.split_ms,experiment=(a,label,tools[label],base) if label else None)
        watch=plan_watch(a.role,graph,len(self.facts),accepted_ms,scope) if "wake" in graph else None
        message=("Continued the previous watch." if not roles and watch else
                 "Delegated. Continue or yield with done." if roles
                 else "Saved network returned control without new jobs. Review the latest evidence.")
        self.follow(a,decision["after"],message+
                    (" Your reported trial values were "+str(graph["trials"]) if "trials" in graph else ""),watch=watch)

    def revised(self,a,source,facts,prior,background,graph,sandbox_use,**timing):
        if "error" in graph:
            self.event("rejected",target=a.role,reason=graph["error"],sandbox_use=sandbox_use,**timing)
            return self.feedback(a,"Check order unchanged. "+graph["error"],background=background)
        self.event("plan",target=a.role,source=source,state=graph,prior=prior,
                   observations=facts,revision=True,sandbox_use=sandbox_use,**timing)
        self.last_plan_ms=plan_ms(a.planned_at,self.journal.at["owner"])
        comparison=self.send("compare",event=dict(role=a.role,checks=list(self.checks),
            observations=list(self.results.values()),current=self.ranking,proposal=graph["ranks"],
            slots=self.limits["tools"],**{"planning-ms":self.last_plan_ms,"prior-slot":self.last_failure}))
        self.ranking=comparison["ranking"]
        if comparison["accepted"]:
            self.incumbent=graph["actions"]
            self.event("retained",target=a.role,actions=len(self.incumbent),revision=True)
        timing=comparison["timing"]
        self.feedback(a,f'Estimated verdict time on {timing["slots"]} workers across '
                      f'{len(comparison["cases"])} complete cases: {timing["before"]} → {timing["after"]} ms. '
                      f'Planning took {timing["planning"]} ms. '
                      f'Decision: {comparison["reason"]}. Current ranks: {self.ranking}.',background=background)

    def trial_group(self,a,commands):
        require(len(commands)<=self.limits["width"] and a.role.count("/")<self.limits["depth"]
                and self.trials+len(commands)<=self.limits["trials"],"Too many trials")
        if any(not re.fullmatch("[a-z][a-z-]{0,40}",n) or a.role+"/"+n in self.stages or
               not isinstance(c,str) or not c.strip() for n,c in commands.items()):
            return False
        self.trials += len(commands)
        a.group += 1
        jobs = [dict(id=n,owns=["evidence"],needs=[]) for n in commands]
        self.event("plan",target=a.role,state=dict(waves=[jobs],program=self.frontier))
        seed = self.changes[a.patch][1] if a.patch else None
        for name,cmd in commands.items():
            role = a.role+"/"+name
            a.children.append(role)
            self.stages[role] = "pending"
            self.queue_effect("trial",a,role,cmd,seed,a.group)
        return True

    def freeze(self,a,role,patch):
        if not patch:
            return ""
        key = hashlib.sha256(patch).hexdigest()
        if key not in self.changes:
            path = self.path/"changes"/(key+".patch")
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(patch)
            self.changes[key]=(a,path,role)
            self.event("candidate",target=role,sha256=key)
            self.created_ms[key]=int(self.journal.at["owner"]*1000)
            self.share(role,"New patch "+key[:12]+"\n"+patch[:1500].decode(errors="replace"),
                       "proposal",subject=key)
        return key

    def judge(self,kind,role,observed,experiment,a,background=False,*,coverage=None):
        event=dict(kind=kind,role=role,mode=a.mode,experiment=experiment,
                   preview=experiment in self.previews,
                   background=background,observed="unknown" if observed is None else observed)
        if coverage is not None:
            event["coverage"]=coverage
        ruling = self.send("judge",event=event)
        if ruling["tell"]:
            ok = ruling["accepted"]
            self.receipt(ruling["port"],role,ok,None if ok else experiment)
        return ruling

    def base(self,a,op,cmd,key,result,background):
        ok,output = result
        ruling = self.judge(op,a.role,ok,key,a,background)
        if ruling["decision"]=="unknown":
            self.base_tests.pop(key)
        else:
            self.base_tests[key] = ruling["decision"]+"ed"
        if ruling["decision"]=="accept":
            self.checks[key] = (a.role,op,cmd)
            self.share(a.role,op+" accepted on base. "+output[:1000],ruling["notice"],experiment=key,command=cmd)
            note = cmd+"\n"+output
        else:
            note = f"{op} {key[:12]} did not establish the requested behavior on base. Revise it.\n"+cmd+"\n"+output
            self.share(a.role,note,ruling["notice"],
                       experiment=key)
        self.follow(a,ruling["after"],note)
        if key in self.previews:
            self.release_preview(key,ruling["preview"])

    def pending_check(self,key,test,pair):
        require(pair not in self.results and test in self.checks,"Duplicate or unknown test")
        previous=self.prior_slots.setdefault(key,self.last_failure)
        self.results[pair]=dict(candidate=key,test=test,experiment=pair,kind="pending",**{"prior-slot":previous})

    def interrupt_checks(self,ids):
        active={e.args[2]:(job,e) for job,e in self.local.items() if e.kind=="verify"}
        require(len(set(ids))==len(ids) and all(pair in active for pair in ids),
                "Unknown or repeated check interruption")
        for pair in ids:
            job,e=active[pair]
            key,test,_=e.args
            row=self.results[pair]
            require(key in self.pruned and row["kind"]=="pending" and row["candidate"]==key
                    and row["test"]==test and pair==experiment_id(key,test),
                    "Only pending work on a refuted alternative may be interrupted")
            self.release_event(e,"check_interrupt")
            row["kind"]="cancelled"
            e.kind="stopping"
            self.tools.interrupt(e.stop)
            job.cancel()

    def release_event(self,e,kind):
        key,test,pair=e.args
        self.event(kind,target=self.changes[key][2],sha256=key,test=test,experiment=pair)

    def preview_event(self,e,phase,**fields):
        key,test,pair=e.args
        self.event("preview",target=self.changes[key][2],phase=phase,sha256=key,
                   test=test,experiment=pair,**fields)

    def release_preview(self,test,action):
        # Register every sibling before any verdict can change the history
        # used to order its checks. Held results follow observed arrival order.
        group=self.previews.pop(test)
        require(action in ("admit","discard") and (action=="admit") == (test in self.checks),
                "Unjustified conditional check")
        for e in group.values():
            held=e.args[2] in self.held
            self.preview_event(e,action,held=held)
            if action=="discard":
                e.kind="discarded"
                if not held:
                    self.tools.interrupt(e.stop)
            else:
                self.pending_check(*e.args)
                e.kind="verify"
        for pair,(e,job) in list(self.held.items()):
            if e.args[1]==test:
                del self.held[pair]
                if action=="admit":
                    self.checked(e.actor,*e.args,job.result())
                    if self.candidate is not None:
                        return

    def checked(self,a,key,check,pair,result):
        ok,output,ms = result
        _,_,role = self.changes[key]
        probe,_,cmd = self.checks[check]
        row = self.results[pair]
        require(row["kind"]=="pending" and row["candidate"]==key and row["test"]==check,
                "Stale or mismatched verifier response")
        self.event("check",target=role,probe=probe,test=check,value=ok,sha256=key,experiment=pair,ms=ms)
        row["ms"]=ms
        # Send observations, including queued prerequisites. The Lain judge
        # decides whether this result suffices or another dispatch is needed.
        coverage=dict(candidate=key,test=check,requirements=list(self.checks),
                      pending=sorted(k for k,v in self.base_tests.items() if v=="pending"),
                      checks=[dict(r) for r in self.results.values() if r["candidate"]==key])
        ruling = self.judge("verify",role,ok,pair,a,coverage=coverage)
        decision = ruling["decision"]
        row["kind"] = {"accept":"passed","reject":"failed","unknown":"unknown"}[decision]
        if decision=="reject" and ruling["tell"]:
            self.last_failure=list(self.checks).index(check)+1
        if decision=="accept":
            self.share(role,key[:12]+" passed "+probe+" "+check[:12],ruling["notice"],subject=key,experiment=pair)
            if "winner" in ruling:
                require(ruling["winner"]==key,"Verdict selected another patch")
                self.commit(key,ruling["port"])
            return
        note = key[:12]+(" failed " if decision=="reject" else " inconclusive ")+cmd+"\n"+output
        self.share(role,note,ruling["notice"],
                   subject=key,experiment=pair)
        self.follow(a,ruling["after"],note)

    def commit(self,key,port):
        # The host independently enforces the evidence boundary before publication.
        a,patch,role = self.changes[key]
        require(digest(patch)==key and self.checks and "pending" not in self.base_tests.values() and
                any(op=="probe" for _,op,_ in self.checks.values()) and
                all(self.results[experiment_id(key,c)]["kind"]=="passed" for c in self.checks),
                "Missing or changed verifier evidence")
        self.receipt(port,role,True)
        require(self.state["status"]=="completed" and self.state["support"]==len(self.contract),
                "Missing supported verification")
        self.candidate,self.winner = patch,role
        self.event("join",target="architect",support=self.state["support"],winner=role,sha256=key,
                   checks=list(self.checks))
        # The proof is closed. Even an already returned sibling no longer
        # owns a verifier receipt. Outstanding processes stop in teardown.
        for pair,row in self.results.items():
            if row["kind"]=="pending":
                other=row["candidate"]
                row["kind"]="superseded"
                self.event("check_superseded",target=self.changes[other][2],sha256=other,
                           test=row["test"],experiment=pair,held=pair in self.held,by=key)
                self.held.pop(pair,None)

    def launch(self,e,offer=None):
        a,w = e.actor,e.actor.worker
        if e.kind in ("continue","delegate"):
            self.stages[a.role] = "running"
            saved,a.continuation=a.continuation,None
            if offer["briefing"].get("continuation")=="invoke":
                require(saved and saved.event==offer["continuation"],"Missing continuation")
                a.plan_inputs=briefings.activation(offer,self.facts,self.arrivals,a.split_ms)
                a.mode="waiting"
                self.start_plan(a,"compile",saved.source,None,
                                resume=replace(saved,scope=watch_scope(offer,len(self.facts))))
                return
            a.mode = "thinking"
            if e.kind=="delegate":
                a.upon=None  # The initial request consumed this edge.
                self.event("dispatch",target=a.role)
            notes,a.notes = a.notes,[]
            job = self.pool.submit(self.request,a,self.board(a,offer),notes)
        elif e.kind=="trial":
            self.stages[e.args[0]] = "running"
            scope={}
            if a.tool:
                a.upon=None
                seed=e.args[2].stem if e.args[2] else ""
                scope=dict(tool=a.tool,seed=seed,experiment=experiment_id(self.task["base_commit"],seed,e.args[1]))
            self.event("trial_start",target=e.role,**scope)
            e.stop=threading.Event()
            job = self.pool.submit(self.tools.interruptible,e.stop,w.experiment,*e.args[:3])
        elif e.kind=="command":
            op,arg = e.args
            self.event("work_start",target=e.role,operation=op)
            job = (self.pool.submit(w.adopt,self.changes[arg][1]) if op=="use"
                   else self.pool.submit(w.edit,arg))
        elif e.kind=="base":
            self.event("work_start",target=e.role,operation=e.args[0],experiment=e.args[2],background=e.background)
            job = self.pool.submit(w.check,e.args[1])
        elif e.kind in ("verify","preview"):
            key,check,_ = e.args
            if e.kind=="preview":
                require(key not in self.previews.get(check,{}) and self.base_tests.get(check)=="pending",
                        "Missing or duplicate conditional check")
                source,=[op for op in self.local.values() if op.kind=="base" and op.args[2]==check]
                self.previews.setdefault(check,{})[key]=e
                self.preview_event(e,"start")
                command=source.args[1]
            else:
                command=self.checks[check][2]
            e.stop=threading.Event()
            job=self.pool.submit(self.tools.check,e.stop,w.timed_check,command,self.changes[key][1])
        else:
            raise ValueError("Unknown effect")
        self.track(job,e)

    def track(self,job,e):
        self.local[job] = e
        job.add_done_callback(self.completed.put)

    def consume(self,e,result):
        a = e.actor
        if e.kind in ("command","base"):
            extra=dict(experiment=e.args[2],value=result[0]) if e.kind=="base" else {}
            if e.args[0]=="command":
                match=re.match(r"exit (-?\d+)\n",result[0])
                code=int(match[1]) if match else "unknown"
                extra["diagnostic"]=self.diagnostics.add(self.task["base_commit"],e.role,e.args[1],code)
            self.event("work_finish",target=e.role,operation=e.args[0],**extra)
        if e.kind in ("delegate","continue"):
            key = result["id"]
            self.send("start",id=key,call=result)
            self.remote[key] = Effect("model",a,(result,),started=time.monotonic())
        elif e.kind=="command":
            op,arg = e.args
            if op=="use":
                a.patch = arg
                self.feedback(a,"Applied "+arg[:12],a.patch)
            else:
                output,patch = result
                a.patch = self.freeze(a,a.role,patch)
                self.feedback(a,output,a.patch)
        elif e.kind=="trial":
            role = e.args[0]
            self.stages[role] = "done"
            output,patch = result
            # The author owns repair. A tool-only leaf has no conversation.
            owner=self.actors[role.rpartition("/")[0]] if a.tool else a
            key = self.freeze(owner,role,patch)
            result_note = role+" "+key[:12]+"\n"+output
            decision = self.react(a,"measured" if a.tool else "observed",group=e.args[3])
            if decision["effect"]=="share":
                self.share(role,result_note,"trial",subject=key)
            self.event("observed",target=role)
            self.follow(a,decision["after"],result_note,key)
        elif e.kind=="base":
            self.base(a,*e.args,result,e.background)
        elif e.kind=="verify":
            self.checked(a,*e.args,result)

    def schedule(self):
        # A fresh decision for each changed set of observations. The cursor
        # and proof never cross the process boundary.
        while True:
            calls = [e.role for e in self.local.values() if e.kind in ("continue","delegate")]
            tools = len(self.local)-len(calls)
            calls.extend(e.role for e in self.remote.values() if e.kind=="model")
            board = dict(agents=self.limits["agents"]-len(calls),tools=self.limits["tools"]-tools,done=dict.fromkeys(self.reports,True),
                         calls=sorted(role for role in calls if role not in self.retired),
                         inflight=len(self.remote)+len(self.local),owners=self.owners,
                         background=sum(e.background for e in self.remote.values()),
                         alternatives=[k for k in self.changes if k not in self.pruned],
                         requirements=[dict(id=k) for k in self.checks],ranking=self.ranking,
                         observations=list(self.results.values()),
                         inbox=dict(self.resources(),facts=[f for f,_ in self.facts.values()],
                                    actors=self.limits["actors"]-len(self.actors),
                                    trials=self.limits["trials"]-self.trials),
                         offers=[e.offer(self.limits["depth"],self.created_ms,self.diagnostics,self.base_tests)
                                 for e in self.queue.values()])
            bases=[e for e in self.local.values() if e.kind=="base"]
            board["base-owners"] = [e.role for e in bases]
            board["prior-slot"] = self.last_failure
            board["active-tests"] = [dict(operation=e.args[0],test=e.args[2]) for e in bases]
            board["previews"] = list(self.previews)
            board["provisional"] = [key for group in self.previews.values() for key in group]
            board["pending-tests"] = len(board["base-owners"])
            board["retired"] = sorted(self.retired)
            if self.library:
                board["inbox"]["library"]=[r["facts"] for r in self.library]
            board["fact-ms"] = list(self.arrivals.values())
            board["now-ms"] = int((time.monotonic()-self.journal.start)*1000)
            decision = self.send("dispatch",board=board)
            if "withdraw" in decision:
                cut=decision["withdraw"]
                parent=self.actors[cut["role"]]
                target=cut["target"]
                require(decision["winner"]=="none" and target in parent.children and
                        target not in self.retired and target not in self.reports and
                        cut["until-ms"]<=board["now-ms"],"Invalid delegation withdrawal")
                parent.notes.append(self.withdraw(parent,target.rpartition("/")[2]))
                continue
            self.alarm_ms=decision["alarm-ms"]
            self.wake_preview=decision["wake-preview"]
            require(type(self.wake_preview) is bool,"Invalid conditional wake instruction")
            require(type(self.alarm_ms) is int and (self.alarm_ms==0 or self.alarm_ms>board["now-ms"]),
                    "Invalid dispatch alarm")
            for key in decision["pruned"]:
                if key not in self.pruned:
                    self.event("pruned",target=self.changes[key][2],sha256=key)
                    self.pruned.add(key)
            if decision["winner"]!="none":
                self.commit(decision["winner"],decision["port"])
                return
            self.wake_release=decision.get("wake-release",True)
            if "interrupt" in decision:
                self.interrupt_checks(decision["interrupt"])
            if decision["recover"]!="none":
                self.follow(self.actors[decision["recover"]],"request",
                           "Goal still open. Change the hypothesis or run a distinguishing check.")
                continue
            effects = []
            for group in decision["checks"]:
                key = group["candidate"]
                for test in group["tests"]:
                    pair = experiment_id(key,test)
                    self.pending_check(key,test,pair)
                    effects.append(Effect("verify",self.changes[key][0],(key,test,pair)))
            effects.extend(self.queue.pop(o["id"]) for o in decision["tools"])
            if "preview" in decision:
                preview=decision["preview"]
                test=preview["test"]
                keys=preview["candidates"] if "candidates" in preview else [preview["candidate"]]
                require(keys and len(keys)==len(set(keys)) and set(keys)<=set(board["alternatives"])
                        and not set(keys).intersection(board["provisional"]),
                        "Unknown or duplicate conditional candidate")
                for key in keys:
                    effects.append(Effect("preview",self.changes[key][0],(key,test,experiment_id(key,test))))
            requests=sum(o["briefing"].get("continuation")!="invoke" for o in decision["agents"])
            require(len(effects)<=board["tools"] and requests<=board["agents"],
                    "Dispatch exceeded capacity")
            effects.extend(self.queue.pop(o["id"]) for o in decision["agents"])
            if not effects:
                require(self.local or self.remote, "No runnable effects for open goals")
                return
            offers = {o["id"]:o for o in decision["agents"]}
            for offer in offers.values():
                if "limit-ms" in offer.get("watch",{}):
                    self.last_wait_ms=board["now-ms"]-offer["watch"]["since-ms"]
                    self.timeouts+=int(offer["signal"]["state"]=="expired")
            for effect in effects:
                self.launch(effect,offers.get(effect.key))
            self.library=[]
            # Lain assigned all available capacity from this observation.
            return

    def reserve_if_due(self):
        if not self.reserve_ms:
            return
        now=time.monotonic()
        for key,e in self.remote.items():
            if e.kind=="model" and (now-e.started)*1000>=self.reserve_ms:
                self.reserve_ms=0
                self.reserved=self.send("reserve")["reserved"]
                self.event("sandbox_reserve",target=e.role,request=key,success=self.reserved)
                return

    def poll(self):
        while True:
            changes = False
            # Another completed reply may arrive while Lain processes a
            # batch. Gather it before the next dispatch, without waiting.
            while self.remote:
                ready=self.send("poll")["ready"]
                if not ready:
                    break
                polled=time.monotonic()-self.journal.start
                for response in ready:
                    effect = self.remote.pop(response["id"],None)
                    if effect is None:
                        continue  # cancelled by an earlier result from this poll
                    actor,result = effect.actor,response["result"]
                    if effect.kind in ("revise","compile"):
                        require(actor.planning==response["id"],"Stale planner response")
                        if response.get("reserved"):
                            require(response["sandbox-use"]==1,"Invalid reserved worker use")
                            self.event("sandbox_claimed",target=actor.role)
                        actor.planning=""
                        receive=self.revised if effect.kind=="revise" else self.split
                        extra=dict(reused=response["reused"]) if "reused" in response else {}
                        if "phases-ns" in response:
                            extra["planner"]=dict(polled=polled,phases_ns=response["phases-ns"],
                                                  prepared_ns=response["prepared-ns"],queue_ns=response["queue-ns"])
                            if response.get("precompiled"):
                                extra["planner"]["precompiled"]=True
                        receive(actor,*effect.args,effect.background,result,response.get("sandbox-use"),**extra)
                    else:
                        require(effect.kind=="model","Unknown remote effect")
                        actor.reply_ms=reply_ms(self.journal.request_times[response["id"]],polled)
                        clock={"polled":polled}
                        if "queue-ns" in response:
                            clock["queue_ns"]=response["queue-ns"]
                        self.model(actor,dict(result,delivery=clock),*effect.args)
                    changes = True
            # Drain every completion already available, including ones received
            # while previous verdicts were being processed. Never wait for a sibling.
            timeout = 0 if changes else self.poll_interval()
            while self.local:
                try:
                    job = self.completed.get(timeout=timeout)
                except Empty:
                    break
                timeout = 0
                e = self.local.pop(job)
                if e.kind=="stopping":
                    self.release_event(e,"check_released")
                    changes |= self.wake_release or not (self.local or self.remote)
                    continue
                if e.kind=="preview":
                    self.held[e.args[2]]=e,job
                    fields={}
                    if job.exception() is None:
                        ok,_,ms=job.result()
                        fields=dict(value=ok,ms=ms)
                    self.preview_event(e,"held",**fields)
                    changes |= self.wake_preview
                    continue
                if e.kind=="discarded":
                    changes=True
                    continue
                if e.role in self.retired and e.kind not in ("base","verify"):
                    changes = True
                    continue
                self.consume(e,job.result())
                if self.candidate is not None:
                    return
                # A prepared request moving to the transport keeps its slot.
                changes |= e.kind not in ("continue","delegate")
            if changes or self.poll_interval()==0:
                return
            self.reserve_if_due()
            if not self.local:
                time.sleep(self.poll_interval())

    def poll_interval(self):
        if not self.alarm_ms:
            return .05
        remaining=self.alarm_ms/1000-(time.monotonic()-self.journal.start)
        return min(.05,max(0,remaining))

    def run(self):
        statement=self.task.get("problem_statement","")
        self.journal.event("architect","search_start",deadline=int(time.time()*1000)+SEARCH_MS,
                           base_commit=self.task["base_commit"],problem=source_context.digest(statement))
        self.state = self.send("seek",capacity=self.capacity,reserve=self.reserve)
        self.limits = self.state["limits"]
        self.reserve_ms=self.limits["reserve-after-ms"]
        require(type(self.reserve_ms) is int and self.reserve_ms>=0 and
                (not self.reserve_ms or self.reserve and self.limits["planner-idle"]>0),
                "Invalid reservation instruction")
        self.owners = self.state["owners"]
        require(self.capacity is None or self.limits["agents"]<=self.capacity,
                "Requested capacity exceeded")
        self.pool = ThreadPoolExecutor(max_workers=self.limits["agents"]+self.limits["tools"])
        self.frontier = self.state["policy"]
        self.event("opened",state=self.state)
        self.contract = {x["role"]:x for x in self.state["contract"]}
        jobs = []
        require(set(self.contract)=={t["role"] for t in self.state["pending"]},
                "Proof contract does not match open goals")
        for rule in self.state["members"]:
            role,needs = rule["role"],rule.get("needs",[])
            require(role not in self.actors and all(n in self.actors for n in needs),
                    "Invalid initial team dependencies")
            jobs.append(dict(id=role,needs=needs,owns=[rule["port"]]))
            self.actor(role,rule["brief"],needs,priority=rule.get("priority"))
        require(set(self.owners.values())<=self.actors.keys() and len(jobs)<=self.limits["actors"],
                "Invalid recovery assignment or team size")
        self.event("plan",target="architect",state=dict(waves=[jobs],program=self.state["program"]))
        self.stages["architect"]="done"
        try:
            if statement and self.state.get("reading"):
                start=time.monotonic()
                base=self.task["base_commit"]
                cfg=self.state["reading"]
                data=source_context.observe(self.worker_type.repository(self.task),base,statement,cfg)
                self.library=data["entries"]
                self.event("reading",target="architect",data=data,elapsed=time.monotonic()-start,
                    receipt=source_context.receipt(base,source_context.digest(statement),cfg,data))
            while self.candidate is None:
                self.schedule()
                self.progress()
                if self.candidate is None:
                    self.poll()
        finally:
            try:
                self.send("cancel")
                for a in self.actors.values():
                    if a.planning:
                        self.event("plan_cancelled",target=a.role)
                        a.planning=""
            finally:
                for job,e in self.local.items():
                    if e.stop is not None:
                        e.stop.set()
                    job.cancel()
                try:
                    self.tools.close()
                finally:
                    self.pool.shutdown(wait=True,cancel_futures=True)
                for e in self.local.values():
                    if e.kind=="stopping":
                        self.release_event(e,"check_released")
            for role,status in self.stages.items():
                if role not in ("architect","grade") and status not in ("done","stopped"):
                    self.stages[role] = "done" if role==self.winner else "stopped"
                    self.event("observed" if role==self.winner else "retired",target=role)
