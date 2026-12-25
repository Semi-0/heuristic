"""Public metadata by default. Local, opt-in Lain source never includes tool logs."""
from functools import cache
import json
from pathlib import Path
import re
import time
from review import (check_outcome, delivery_ms, event_sample, guide_lengths, opening_ms, plan_ms,
                    plan_watch, planner_ms, reply_ms, watch_scope)

NAME = re.compile(r"[a-z][a-z-]{0,40}(?:/[a-z][a-z-]{0,40}){0,2}")
PORT = re.compile(r"(?:draft|patch|(?:probe|guard|evidence)(?:-[a-z-]+)?)")
FACTS = {"proposal","trial","refutation","inconclusive","accepted","passed","rejected","finding"}
ACTIONS = {"start":"started","model_request":"requested","model_response":"answered",
           "work_start":"working","work_finish":"worked","plan_cancelled":"plan-cancelled","check_pair":"check-pair",
           "tool_request":"command","tool_response":"result","submitted":"submitted",
           "rejected":"rejected","dispatch":"delegated","compaction":"compacted",
           "planning":"planning","plan":"planned","join":"joined","frozen":"grading","graded":"graded",
           "stopped":"stopped","opened":"opened","shared":"shared","observed":"observed","trial_start":"launched",
           "candidate":"candidate","pruned":"pruned","retired":"retired","yielded":"yielded","retained":"retained",
           "sandbox_claimed":"sandbox-claimed","preview":"conditional","check_superseded":"check-superseded",
           "check_interrupt":"check-interrupt","check_released":"check-released","reading":"source-read"}


def outcome_filter(watch):
    if "match" not in watch:
        return {}
    pattern=watch["match"]
    if (watch.get("on")!=["trial"] or not isinstance(pattern,dict) or set(pattern)!={"exit"}
            or type(pattern["exit"]) is not int or abs(pattern["exit"])>255):
        raise ValueError("Invalid trial condition")
    return {"exit":pattern["exit"]}


def condition(offer,nodes,watches,now,retired=()):
    watch=offer["watch"]
    roles,on=watch["roles"],watch["on"]
    pattern=outcome_filter(watch)
    if offer["kind"]=="delegate":
        edge=nodes[offer["role"]].get("upon")
        if not edge:
            raise ValueError("Missing job condition")
        providers=edge["from"] if isinstance(edge["from"],list) else [edge["from"]]
        active=[p for p in providers if p not in retired]
        if (not active or watch.get("since")!=edge["since"] or roles!=active or on!=edge["on"]
                or pattern.get("exit")!=edge.get("exit") or set(watch)-{"roles","on","since","match"}):
            raise ValueError("Invalid job condition")
        return dict(roles=roles,on=on,initial=True,**pattern)
    if (not isinstance(roles,list) or not roles or len(set(roles))!=len(roles)
            or any(r not in nodes or nodes[r].get("parent")!=offer["role"] for r in roles)
            or not isinstance(on,list) or not set(on)<=FACTS or len(set(on))!=len(on)):
        raise ValueError("Invalid delegation condition")
    if json.dumps(watches.get(offer["role"]),sort_keys=True)!=json.dumps(watch,sort_keys=True):
        raise ValueError("Changed delegation condition")
    result=dict(roles=roles,on=on,**pattern)
    if "carried" in watch:
        result["carried"]=watch["carried"]
    if "limit-ms" in watch:
        start,limit,target=watch["since-ms"],watch["limit-ms"],watch["target"]
        if (any(type(x) is not int for x in (start,limit,now)) or not 1<=limit<=7200000
                or not 0<=start<=now or target not in roles):
            raise ValueError("Invalid delegation deadline")
        result.update(limitMs=limit,target=target)
    return result


def delegation(offer,nodes,shared,observations,watches,now,action,retired=()):
    """Expose only the condition and an earlier public event, never an inbox."""
    watch,signal=offer["watch"],offer["signal"]
    roles,on,state=watch["roles"],watch["on"],signal["state"]
    result=condition(offer,nodes,watches,now,retired)
    if (state not in ("waiting","settled","evidence","expired")
            or len(signal["facts"])!=int(state=="evidence")
            or state=="waiting" and action!="deferred"
            or state=="expired" and "limitMs" not in result):
        raise ValueError("Invalid delegation signal")
    if "limitMs" in result and state in ("waiting","expired"):
        end=watch["since-ms"]+result["limitMs"]
        if (now<end)!=(state=="waiting") or signal.get("alarm-ms" if now<end else "until-ms")!=end:
            raise ValueError("Invalid delegation clock")
    result["state"]=state
    if state=="evidence":
        fact,=signal["facts"]
        index=fact["id"]
        source=fact["source"]
        if (type(index) is not int or observations.get(index)!=fact or index<=watch["since"]
                or fact["kind"] not in on or ("exit" in result and fact.get("exit")!=result["exit"]) or
                (source not in roles and nodes[source].get("parent") not in roles)):
            raise ValueError("Invalid delegation evidence")
        result["origin"]=shared[index]
    return result


def prerequisite(offer,board,nodes,action):
    """Keep only the known provider and the original time limit."""
    delay=offer["delay"]
    provider=delay["provider"]
    start,end,now=offer["since-ms"],delay["until-ms"],board["now-ms"]
    if (provider not in nodes or provider==offer["role"] or provider not in board["calls"]
            or not offer.get("subject") or any(type(x) is not int for x in (start,end,now))
            or not 0<=start<=now or end<=start or (now<end)!=(action=="deferred")
            or delay["state"]!=("waiting" if now<end else "expired")):
        raise ValueError("Invalid prerequisite delay")
    return dict(provider=provider,state=delay["state"],limitMs=end-start)


def repair_pause(pause,board,outcome,facts,arrivals,slots,awaiting):
    """Resolve the failed subject and the other candidate's live checks."""
    offered=[o for o in board["offers"] if o["id"]==pause["id"] and o["kind"]=="continue"]
    if len(offered)!=1 or any(o["id"]==pause["id"] for o in outcome["agents"]+outcome["deferred"]):
        raise ValueError("Invalid repair offer")
    offer=offered[0]
    key,rival,index=offer["subject"],pause["rival"],pause["fact"]
    reason=next((i for i,f in facts.items() if f["kind"]=="refutation" and f.get("subject")==key),None)
    now,end=board["now-ms"],pause["until-ms"]
    if (not key or key==rival or rival not in board["alternatives"] or offer["role"]!=pause["role"]
            or "watch" in offer or type(index) is not int or index!=reason or type(end) is not int
            or not arrivals[index]<=now<end or not now<outcome["alarm-ms"]<=end
            or board["fact-ms"]!=list(arrivals.values())):
        raise ValueError("Invalid repair deadline")
    rows=[r for r in board["observations"] if r["candidate"]==rival]
    active=[r["test"] for r in rows if r["kind"]=="pending"]
    if (not active or len(rows)!=len(slots) or {r["test"] for r in rows}!=set(slots)
            or any(r["kind"] not in ("passed","pending") for r in rows)
            or any((rival,test) not in awaiting for test in active)):
        raise ValueError("Invalid competing verification")
    return key,[slots[test] for test in active],end-arrivals[index]


def tool_gates(board,outcome,rules,retired,facts,shared,arrivals):
    """Check selected sources and clock provenance before exposing a conditional tool."""
    if not rules and "gates" not in outcome and not any("gate" in o for o in board.get("offers",[])):
        return
    launched={o["role"] for o in outcome.get("tools",[])}
    waiting={}
    for offer in board.get("offers",[]):
        actor=offer.get("role")
        if actor not in rules:
            if "gate" in offer:
                raise ValueError("Unexpected tool gate")
            continue
        rule=rules[actor]
        providers=[r for r in rule["roles"] if r not in retired]
        expected=dict(rule,roles=providers)
        if (not providers or offer["kind"]!="trial" or
                json.dumps(offer.get("gate"),sort_keys=True)!=json.dumps(expected,sort_keys=True)):
            raise ValueError("Changed tool gate")
        if set(offer["needs"])<=board["done"].keys():
            waiting[actor]=expected
    for note in outcome.get("gates",[]):
        actor=note["role"]
        rule=waiting.pop(actor,None)
        if rule is None:
            raise ValueError("Unknown tool gate")
        roles=rule["roles"]
        ids=[]
        seen=set()
        for i,row in facts.items():
            source=row["source"]
            if (i>rule["since"] and source in roles and source not in seen and row["kind"] in rule["on"]
                    and all(row.get(k)==v for k,v in rule.get("match",{}).items())):
                seen.add(source)
                ids.append(i)
        sample=0
        grace=rule["grace-ms"]
        now=board["now-ms"]
        if ids:
            first=ids[0]
            sample=next((i for i,f in facts.items() if rule["since"]<i<first
                         and f["source"]==facts[first]["source"] and f["kind"]==rule.get("sample")),0)
            if sample:
                grace=min(grace,arrivals[first]-arrivals[sample])
        state=note["state"]
        selected=actor in launched
        if state=="settled":
            # A completed tool can still have outstanding verification.
            active={r["candidate"] for r in board["observations"] if r["kind"]=="pending"}
            active.update(r["candidate"] for r in outcome.get("checks",[]))
            active.difference_update(r["candidate"] for r in board["observations"] if r["kind"]=="failed")
            if any(r["kind"]=="trial" and r["source"] in roles and r.get("subject") in active
                   for r in facts.values()):
                raise ValueError("Unfinished tool verification")
        if (not all(type(n) is int for n in [now,note["sample"],note["grace-ms"],*note["facts"]])
                or note["facts"]!=ids or note["sample"]!=sample or note["grace-ms"]!=grace
                or state not in ("waiting","settled","matched","expired")
                or (state=="matched")!=(len(ids)==len(roles))
                or state=="expired" and (not ids or now<arrivals[ids[0]]+grace)
                or state=="settled" and (not set(roles)<=board["done"].keys()
                    or ids and now>=arrivals[ids[0]]+grace)
                or state=="waiting" and (selected or ids and
                    not now<outcome["alarm-ms"]<=arrivals[ids[0]]+grace)):
            raise ValueError("Invalid tool activation")
        public=dict(state=state,sources=[shared[i] for i in ids],graceMs=grace,roles=roles)
        if sample:
            public["sample"]=shared[sample]
        yield actor,("selected" if selected else "deferred"),public
    if waiting and "withdraw" not in outcome:
        raise ValueError("Missing tool gate decision")


def hypothesis_trace(rows,window,shared):
    """Project predictions onto cited observations. No child labels or code."""
    if not window or not isinstance(rows,list) or not 1<=len(rows)<=8:
        raise ValueError("Invalid hypothesis comparison")
    available={e["id"] for e in window}
    public=[]
    width=None
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","results"}:
            raise ValueError("Invalid hypothesis row")
        index,results=row["id"],row["results"]
        if (type(index) is not int or index not in available or not isinstance(results,list)
                or not 1<=len(results)<=12 or width is not None and len(results)!=width
                or not all(type(v) is int and v in (-1,0,1) for v in results)):
            raise ValueError("Invalid hypothesis results")
        available.remove(index)
        public.append(dict(origin=shared[index],results=results))
        width=len(results)-results.count(-1)
    return public


@cache
def instruction_sources():
    """Derive exact redactions from the local catalog, never from a journal."""
    catalog=json.loads(Path(__file__).with_name("controllers.json").read_text())
    root=Path(__file__).parent.parent
    files={name:(root/(name+".lain")).read_text() for name in {n for edition in catalog for n in edition}}
    sections=set()
    for edition in catalog:
        previous=""
        for name in edition:
            text=files[name]
            if "(guide:section " in text:
                # Edition 29 exposed one placeholder for the comparison
                # and plan book. Later editions split that file in two.
                if "(define swe:compare" in previous and text.startswith("(define swe:plan-book"):
                    sections.add(previous+text)
                sections.add(text)
            previous=text
    return sorted(sections,key=len,reverse=True)


def controller_source(program,private_source):
    """Keep the trusted guide composition visible without its prompt library."""
    if private_source or "(guide:section " not in program:
        return program
    public=program
    for library in instruction_sources():
        public=public.replace(library,";; SWE instruction text omitted from the public graph.\n")
    if "(guide:section " in public:
        raise ValueError("Unrecognized instruction library")
    return public


def project_graph(path, *, private_source=False):
    nodes = {"architect":dict(id="architect", port="decompose", needs=[], wave=0, at=0)}
    events,flows,details=[],[],[]
    aliases={}
    deferred={}
    watches={}
    outcomes=False
    shared={}
    arrivals,windows,experiments={},{},{}
    handoffs={}
    observations={}
    slots={}
    previews={}
    awaiting={}
    joined=last_pass=conclusion=None
    retiring,stopping,pruned={},{},{}
    diagnostics,available={},{}
    reading=None
    requested=set()
    guides={}
    request_clocks={}
    replies,costs={},{}
    last_failure=None
    predecessors={}
    ports=set()
    scheduler=None
    def alias(group,identity):
        if not identity:
            return ""
        table=aliases.setdefault(group,{})
        return table.setdefault(identity,f"{group} {len(table)+1}")
    origin=None
    failed_role=None
    reservation=None
    reserve_ms=0
    configured=None
    claimed=None
    runtime=None
    started=False
    planned=set()
    submissions={}
    preparing=False
    approved,tool_jobs,launched={},{},set()
    gated,permitted={},set()
    armed,invocations,resuming={},{},{}
    learned={}
    awaiting_retention=None
    triggers={}
    retired=set()
    with path.open() as stream:
        for line in stream:
            if not line.endswith("\n"):
                break
            row=json.loads(line)
            t=round(float(row["seconds"]),3)
            role=row.get("target",row["role"])
            kind=row["kind"]
            if awaiting_retention and row["role"]=="owner":
                if (kind!="retained" or row.get("revision") or type(row.get("actions")) is not int
                        or (role,row["actions"])!=awaiting_retention):
                    raise ValueError("Missing or changed learned strategy receipt")
                awaiting_retention=None
            if "opening" in row and (not started or kind!="policy"):
                raise ValueError("Unexpected opening clock")
            if "planner" in row and (kind not in ("plan","rejected") or "sandbox_use" not in row):
                raise ValueError("Unexpected planner timing")
            if kind=="trial_start" and (role in tool_jobs or "tool" in row):
                if (role not in tool_jobs or row.get("tool")!=tool_jobs[role] or role in launched
                        or role in retired or not re.fullmatch("[a-f0-9]{64}",row.get("experiment",""))):
                    raise ValueError("Invalid direct tool launch")
                if role in gated and role not in permitted:
                    raise ValueError("Missing conditional tool selection")
                launched.add(role)
            if role in tool_jobs and kind in ("model_request","dispatch"):
                raise ValueError("Direct tool job requested inference")
            if kind=="retired":
                retired.add(role)
                armed.pop(role,None)
                costs.pop(role,None)
            if kind in ("plan_cancelled","rejected"):
                resuming.pop(role,None)
            if kind in ("start","search_start") and role=="architect":
                origin=row["deadline"]/1000-7200-t
            if kind=="search_start":
                nodes["architect"]["port"]="search"
                started=True
            if kind=="plan":
                state=row["state"]
                if "carry" in state and (role not in resuming or "wake" not in state
                                         or "source" not in row or not row.get("sandbox_use")):
                    raise ValueError("Unexpected continued watch")
                if ("basis" in state or "screen" in state) and ("source" not in row or not row.get("sandbox_use")
                        or role not in resuming):
                    raise ValueError("Unexpected learning outside a wake")
                prefix="" if role=="architect" else role+"/"
                bindings=[dict(id=j["id"],tool=j["tool"]) for wave in state["waves"] for j in wave if "tool" in j]
                if bindings!=approved.pop(role,[]):
                    raise ValueError("Invalid tool job assignment")
                for index,wave in enumerate(state["waves"],1):
                    for job in wave:
                        key=prefix+job["id"]
                        port,=job["owns"]
                        needs=[prefix+dep for dep in job["needs"]]
                        edge=job.get("upon")
                        if edge is not None:
                            optional={"match","grace-ms","sample"} if "tool" in job else {"match"}
                            if (not isinstance(edge,dict) or set(edge)-optional!={"roles","on"}
                                    or not isinstance(edge["roles"],list) or not 1<=len(edge["roles"])<=2
                                    or not all(isinstance(s,str) for s in edge["roles"])
                                    or len(set(edge["roles"]))!=len(edge["roles"])
                                    or not isinstance(edge["on"],list) or not edge["on"]
                                    or not all(isinstance(k,str) and k in FACTS for k in edge["on"])
                                    or len(set(edge["on"]))!=len(edge["on"])):
                                raise ValueError("Invalid job condition")
                            sources=[prefix+s for s in edge["roles"]]
                            if any(source in needs or nodes.get(source,{}).get("parent")!=role
                                   or nodes[source]["visibleAfter"]!=len(events)+1 for source in sources):
                                raise ValueError("Invalid job prerequisite")
                            needs.extend(sources)
                        if (not NAME.fullmatch(key) or not PORT.fullmatch(port)
                            or key in nodes or any(n not in nodes for n in needs)):
                            raise ValueError("Invalid trace graph")
                        nodes[key]=dict(id=key,port=port,needs=needs or [role],wave=index,at=t,parent=role,
                                        visibleAfter=len(events)+1)
                        if "tool" in job:
                            if not re.fullmatch("patch|draft|evidence(?:-[a-z-]+)?",port):
                                raise ValueError("Invalid direct tool job")
                            tool_jobs[key]=job["tool"]
                            nodes[key]["execution"]="tool"
                        if edge is not None:
                            nodes[key]["upon"]={"from":sources[0] if len(sources)==1 else sources,
                                                "on":edge["on"],"since":len(shared),**outcome_filter(edge)}
                            if "tool" in job:
                                cap=edge.get("grace-ms")
                                if (type(cap) is not int or not 0<=cap<=7200000 or "sample" in edge
                                        and (not isinstance(edge["sample"],str) or edge["sample"] not in FACTS)):
                                    raise ValueError("Invalid tool wait limit")
                                gated[key]=dict(edge,roles=sources,since=len(shared))
                                nodes[key]["upon"]["graceMs"]=cap
                                if "sample" in edge:
                                    nodes[key]["upon"]["sample"]=edge["sample"]
                if "wake" in state:
                    scope=resuming[role][1] if role in resuming else None
                    watch=plan_watch(role,state,len(shared),int(row["seconds"]*1000),scope)
                    watches[role]=watch
                    outcome_filter(watch)
                # The trusted controller only interpolates identifiers validated in tasks/jobs.
                flow=dict(owner=role,at=t,controller=controller_source(state["program"],private_source),
                          visibleAfter=len(events)+1)
                if role=="architect" and scheduler:
                    flow["scheduler"]=controller_source(scheduler,private_source)
                if private_source and "source" in row:
                    flow["authored"]=row["source"]
                    flow["measurements"]=state.get("trials",[])
                    flow["lineage"]=state.get("retained",[])
                    flow["prior"]=row.get("prior",[])
                flows.append(flow)
            if kind in ("frozen","graded"):
                role="grade"
            elif role=="owner":
                role=failed_role if kind=="stopped" and failed_role else "architect"
            if role not in nodes and role!="grade":
                raise ValueError("Unknown trace node")
            action=ACTIONS.get(kind)
            if kind=="reading":
                if role!="architect" or reading or requested or not 0<=row["elapsed"]<=t+.001:
                    raise ValueError("Invalid source reading")
            if kind=="runtime":
                if (not started or runtime is not None or role!="architect" or type(row["fresh"]) is not bool
                        or type(row["elapsed"]) not in (int,float) or not 0<=row["elapsed"]<=row["seconds"]):
                    raise ValueError("Invalid interpreter startup")
                runtime=row
                action="runtime-ready"
            if kind=="sandbox_reserve":
                pending=request_clocks.get(role)
                if (reservation is not None or planned or type(row["success"]) is not bool
                        or not pending or pending[0]!=row.get("request") or role in retired
                        or reserve_ms<=0 or (row["seconds"]-pending[1])*1000<reserve_ms):
                    raise ValueError("Invalid sandbox reservation")
                reservation=row["success"]
                action="sandbox-reserved" if reservation else "sandbox-unavailable"
            if kind=="planning":
                planned.add(role)
                submissions[role]=row["seconds"]
            if kind=="plan_cancelled":
                submissions.pop(role,None)
            if kind=="sandbox_claimed":
                if not reservation or claimed is not None or role not in planned:
                    raise ValueError("Invalid sandbox claim")
                claimed=role
            if kind=="model_response" and row.get("finish")=="length":
                action="truncated"
            if kind=="model_response" and row.get("finish")=="tool_calls":
                action="unsupported-tools"
                failed_role=role
            if kind=="receipt":
                action="verified" if row["value"] else "backjump"
            if kind=="check":
                action=("check-inconclusive" if row["value"] is None else
                        "check-passed" if row["value"] else "check-failed")
            if action:
                event=[t,role,action]
                if kind=="trial_start" and role in tool_jobs:
                    event.append("tool")
                if kind=="runtime":
                    event.append("fresh" if row["fresh"] else "reused")
                if kind=="preview":
                    event.append(row["phase"])
                if kind=="check_pair":
                    if row["operation"] not in ("probe","guard") or row["alongside"] not in ("command","use","try","split"):
                        raise ValueError("Invalid check pair")
                    event.append(row["operation"]+" + "+row["alongside"])
                if kind=="planning" and row.get("alongside"):
                    if row["alongside"] not in ("try","command","use","probe","guard"):
                        raise ValueError("Invalid concurrent operation")
                    event.append(row["alongside"])
                if kind=="plan" and role!="architect" and "source" not in row:
                    event.append("trials")
                if kind in ("work_start","work_finish"):
                    if row["operation"] not in ("command","use","probe","guard"):
                        raise ValueError("Invalid work event")
                    event.append(row["operation"])
                if kind=="retained":
                    event.append(int(row["actions"]))
                if kind=="join":
                    event.append(int(row["support"]))
                elif kind=="tool_response":
                    match=re.match(r"exit (-?\d+)\n",row["output"])
                    if match:
                        event.append(int(match[1]))
                elif kind=="check" and row["probe"] in nodes:
                    event.append(row["probe"])
                events.append(event)
                action_index=len(events)
                if kind=="plan" and state.get("trials"):
                    events.append([t,role,"strategy",len(state["trials"])])
                if kind=="join" and row.get("winner") in nodes:
                    events.append([t,row["winner"],"winner"])
            info = dict(at=t,owner=role,visibleAfter=len(events))
            if kind=="reading":
                data=row["data"]
                library=data["entries"]
                if (any(type(data[k]) is not int or data[k]<0 for k in ("bytes","files"))
                        or any(e["facts"]["id"]!=i for i,e in enumerate(library,1))
                        or type(data["limited"]) is not bool or type(data.get("unavailable",False)) is not bool):
                    raise ValueError("Invalid source index")
                info["reading"]=dict(files=data["files"],bytes=data["bytes"],matches=len(library),
                    limited=data["limited"],unavailable=data.get("unavailable",False),
                    elapsedMs=round(row["elapsed"]*1000,2))
                reading=(action_index,library)
            elif kind=="runtime":
                info["runtimeMs"]=round(1000*row["elapsed"],2)
            elif kind=="sandbox_reserve":
                info["reservationOrigin"]=pending[2]
            elif kind=="work_finish" and "diagnostic" in row:
                observation=row["diagnostic"]
                index,code=observation["id"],observation["exit"]
                if (row["operation"]!="command" or type(index) is not int or index!=len(diagnostics)+1
                        or not (type(code) is int or code=="unknown")):
                    raise ValueError("Invalid private command")
                diagnostics[index]=(role,action_index,code)
                if code==1:
                    info["evidence"]="private"
                else:
                    info=None
            elif kind=="submitted" and "action" in row:
                body=row["submission"]
                items=body if row["action"]=="alongside" else [{row["action"]:body}]
                refs=[item["probe"] for item in items if isinstance(item.get("probe"),dict)]
                granted=available.pop(role,{})
                if refs:
                    ref,=refs
                    if set(ref)!={"from"} or type(ref["from"]) is not int or ref["from"] not in granted:
                        raise ValueError("Undelivered private command reference")
                    info.update(evidence="reuse",origin=granted[ref["from"]])
                else:
                    info=None
            elif kind=="check_superseded":
                key,test=row["sha256"],row["test"]
                if (not joined or joined[0]!=row["by"] or key==row["by"] or test not in slots
                        or (key,test) not in awaiting or awaiting.pop((key,test)) is not row["held"]
                        or "value" in row or "ms" in row):
                    raise ValueError("Invalid superseded check")
                info.update(evidence="superseded",origin=joined[1],candidate=alias("Patch",key),
                            slot=slots[test],held=row["held"],winner=alias("Patch",row["by"]))
            elif kind=="preview":
                phase,pair,test,key=row["phase"],row["experiment"],row["test"],row["sha256"]
                if phase=="start":
                    if (pair in previews or key not in aliases.get("Patch",{}) or test in slots
                            or any(old_test!=test or candidate==key
                                   for _,_,old_test,candidate,_ in previews.values())):
                        raise ValueError("Invalid conditional check start")
                    previews[pair]=(action_index,role,test,key,False)
                if pair not in previews:
                    raise ValueError("Missing conditional check")
                start,source,base_test,candidate,held=previews[pair]
                if (source,base_test,candidate)!=(role,test,key):
                    raise ValueError("Changed conditional check")
                info.update(preview=phase,origin=start,candidate=alias("Patch",key))
                if phase=="held" and not held and test not in slots:
                    previews[pair]=(start,role,test,key,True)
                elif phase in ("admit","discard") and row["held"] is held and (phase=="admit") == (test in slots):
                    del previews[pair]
                    if phase=="admit":
                        info["slot"]=slots[test]
                        awaiting[key,test]=held
                        predecessors.setdefault(key,last_failure)
                elif phase!="start":
                    raise ValueError("Invalid conditional check transition")
            elif kind=="opened" and "owners" in row["state"]:
                proof=row["state"]
                limits=proof["limits"]
                if configured is not None and json.dumps(limits,sort_keys=True)!=configured:
                    raise ValueError("Changed opening limits")
                preparing=limits.get("prepare-planner",False)
                reserve_ms=limits.get("reserve-after-ms",0)
                if "reserve-after-ms" in limits:
                    resources=dict(actors=limits["actors"],authors=limits.get("authors",limits["actors"]),
                                   tools=limits["tools"],delayMs=reserve_ms,preload=preparing)
                    if (not all(type(resources[k]) is int and resources[k]>0 for k in ("actors","authors","tools"))
                            or resources["authors"]>resources["actors"] or type(reserve_ms) is not int
                            or reserve_ms<0 or type(preparing) is not bool or preparing and not reserve_ms):
                        raise ValueError("Invalid opening limits")
                    info["resources"]=resources
                scheduler=proof.get("policy")
                info["slots"]=int(proof["limits"]["agents"])
                info["goals"]=[]
                for ticket in proof["pending"]:
                    goal=ticket["role"]
                    owner=proof["owners"][goal]
                    if not NAME.fullmatch(goal) or not NAME.fullmatch(owner):
                        raise ValueError("Invalid obligation owner")
                    ports.add(goal)
                    info["goals"].append(dict(id=goal,actor=owner,
                                              checkpoint=alias("World",ticket["checkpoint"])))
            elif kind=="planning":
                metrics=row["observations"]
                selected=invocations.pop(role,None)
                if selected is not None:
                    event,where,wake,items,scope,through=selected
                    if (row.get("resume")!=event or row.get("revision") or row.get("alongside")
                            or len(set(items))!=len(items) or len(items)>8 or not set(items)<=shared.keys()):
                        raise ValueError("Invalid continuation invocation")
                    window=[event_sample(observations[i],arrivals[i]) for i in sorted(items)]
                    if metrics.get("timeline",[])!=window:
                        raise ValueError("Changed continuation evidence")
                    if ("observed-through" in metrics)!=(through is not None) or (
                            through is not None and (type(metrics["observed-through"]) is not int
                                                     or metrics["observed-through"]!=through)):
                        raise ValueError("Changed continued watch cursor")
                    windows[role]=window
                    info["resume"]=dict(origin=where,wake=wake,sources=[shared[i] for i in sorted(items)])
                    resuming[role]=(action_index,scope)
                elif "resume" in row:
                    raise ValueError("Unexpected continuation invocation")
                if "timeline" in metrics:
                    window=windows.get(role)
                    if (not window or row.get("revision") or
                            json.dumps(window,sort_keys=True)!=json.dumps(metrics["timeline"],sort_keys=True)):
                        raise ValueError("Invalid trial history")
                    experiments[role]=(window,row["seconds"])
                else:
                    experiments.pop(role,None)
                info["budget"]={k:int(metrics[k]) for k in
                                ("actors-left","trials-left","refutations","elapsed-ms","inflight")}
            elif kind in ("plan","rejected") and row.get("sandbox_use") is not None:
                window,start=experiments.pop(role,(None,None))
                if kind=="plan":
                    resumed=resuming.pop(role,None)
                    if resumed:
                        if type(row.get("reused")) is not bool or row["reused"] and row["sandbox_use"]<2:
                            raise ValueError("Invalid continuation checkpoint")
                        info["resumed"]=dict(origin=resumed[0],reused=row["reused"])
                        if "carry" in state:
                            info["resumed"]["carried"]=watches[role]["carried"]
                        if "screen" in state:
                            info["hypotheses"]=hypothesis_trace(state["screen"],window,shared)
                        if "basis" in state:
                            basis=state["basis"]
                            single=type(basis) is int
                            ids=[basis] if single else basis
                            if (not window or not state.get("retained") or not isinstance(ids,list)
                                    or not (1 if single else 2)<=len(ids)<=8
                                    or not all(type(i) is int for i in ids) or len(set(ids))!=len(ids)
                                    or not set(ids)<={r["id"] for r in window}):
                                raise ValueError("Invalid learned strategy observation")
                            info["learnedFrom"]=shared[basis] if single else [shared[i] for i in ids]
                        if state["waves"]==[] and "carry" not in state:
                            if set(state)-{"screen"} not in ({"waves","program"},{"waves","program","basis","retained"}):
                                raise ValueError("Unexpected work on return to author")
                            info["resumed"]["returned"]=True
                    elif "reused" in row:
                        raise ValueError("Unrequested continuation")
                    elif role in learned and not row.get("revision"):
                        origin_index,prior=learned[role]
                        if row.get("prior")!=prior:
                            raise ValueError("Changed learned strategy inheritance")
                        info["inheritedFrom"]=origin_index
                    if state.get("retained"):
                        actions=state["retained"]
                        if (not isinstance(actions,list) or len(actions)>16 or
                                any(not isinstance(a,dict) or a.get("op") not in
                                    ("load","define","rewrite") for a in actions)):
                            raise ValueError("Invalid retained source operation")
                        info["retainedOps"]=[a["op"] for a in actions]
                    if "learnedFrom" in info:
                        learned[role]=(action_index,state["retained"])
                        awaiting_retention=(role,len(state["retained"]))
                    elif "retained" in state:
                        learned.pop(role,None)
                    if role in learned:
                        for wave in state["waves"]:
                            for job in wave:
                                learned[role+"/"+job["id"]]=learned[role]
                    if state.get("continuation"):
                        if state["continuation"] is not True or "wake" not in state or role in armed:
                            raise ValueError("Invalid continuation declaration")
                        armed[role]=(row["id"],action_index)
                        info["armed"]=True
                if kind=="plan" and "inputs" in state:
                    refs=state["inputs"]
                    if (not window or not isinstance(refs,list) or len(refs) not in (0,2)
                            or not all(type(i) is int and any(r["id"]==i for r in window) for i in refs)):
                        raise ValueError("Invalid trial input")
                    info["trialInputs"]=[dict(origin=shared[i],ms=arrivals[i]) for i in refs]
                    info["trialPlanMs"]=plan_ms(start,row["seconds"])
                use=row["sandbox_use"]
                if type(use) is not int or not 1<=use<=8:
                    raise ValueError("Invalid isolated worker use count")
                info["sandboxUse"]=use
                submitted=submissions.pop(role,None)
                if kind=="plan" and "margin-ms" in state:
                    margin=state["margin-ms"]
                    if (not info.get("armed") or not info.get("resumed") or role not in replies
                            or type(margin) is not int or not 0<=margin<=7200000 or submitted is None):
                        raise ValueError("Invalid follow-up margin")
                    costs[role]={"margin-ms":margin,"reply-ms":replies[role][1],
                                 "split-ms":plan_ms(submitted,row["seconds"])}
                    info["marginMs"]=margin
                if "planner" in row:
                    info["plannerMs"]=planner_ms(row,submitted,preparing and claimed==role)
                    if row["planner"].get("precompiled"):
                        info["precompiled"]=True
                    if row["planner"]["prepared_ns"]:
                        info["preparationMs"]=round(row["planner"]["prepared_ns"]/1e6,2)
                if claimed==role:
                    if use!=1:
                        raise ValueError("Invalid reserved worker use")
                    info["reserved"]=True
                    claimed=False
                info["visibleAfter"]=action_index
            elif kind=="policy":
                # Never export prompt context, the policy input board or raw request identifiers.
                actor = row["inputs"].get("event",{}).get("role")
                if actor in nodes:
                    info["owner"]=actor
                op=row["operation"]
                if op=="seek":
                    if "limits" in row["output"]:
                        configured=json.dumps(row["output"]["limits"],sort_keys=True)
                    outcomes=row["inputs"].get("edition",1)>=17
                    if "opening" in row:
                        info["openingMs"]=opening_ms(row,runtime)
                if op in ("dispatch","compare"):
                    inputs=row["inputs"]["board" if op=="dispatch" else "event"]
                    previous=last_failure["slot"] if last_failure else 0
                    if "prior-slot" in inputs and (type(inputs["prior-slot"]) is not int or
                                                   inputs["prior-slot"]!=previous):
                        raise ValueError("Invalid check predecessor")
                if started:
                    if runtime and (op!="seek" or runtime["seconds"]>row["seconds"] or runtime["elapsed"]>row["elapsed"]):
                        raise ValueError("Interpreter startup outside opening seek")
                    started=False
                if op not in ("seek","known","judge","resume","dispatch","react","withdraw","compare"):
                    raise ValueError("Unknown decision in trace")
                events.append([t,info["owner"],"decision",op])
                info["visibleAfter"]=len(events)
                info["ms"]=round(row["elapsed"]*1000,2)
                if op=="judge" and "winner" in row["output"]:
                    key=row["output"]["winner"]
                    if not last_pass or last_pass[:2]!=(key,row["inputs"]["event"]["experiment"]):
                        raise ValueError("Winning verdict without a passing check")
                    conclusion=last_pass
                if op=="compare":
                    result=row["output"]
                    reason=result["reason"]
                    if reason not in ("stale","insufficient","incumbent","improved","cost"):
                        raise ValueError("Invalid comparison reason")
                    compare=dict(before=int(result["before"]),after=int(result["after"]),
                                 reason=reason,cases=[alias("Patch",k) for k in result["cases"]])
                    if result.get("adaptive"):
                        if type(result.get("prior-slot")) is not int or result["prior-slot"]!=previous:
                            raise ValueError("Invalid comparison predecessor")
                        compare["priorSlot"]=previous
                    if "timing" in result:
                        timing=result["timing"]
                        if (not isinstance(timing,dict) or set(timing)!={"before","after","slots","planning"}
                                or not all(type(v) is int and 0<=v<2**53 for v in timing.values())
                                or not timing["slots"] or not timing["planning"]):
                            raise ValueError("Invalid comparison timing")
                        compare["timing"]=timing
                    for field in ("incumbent","challenger"):
                        order=result[field]
                        if (not all(type(i) is int for i in order) or
                                sorted(order)!=list(range(1,len(slots)+1))):
                            raise ValueError("Check order is not a permutation")
                        compare[field]=order
                    events.append([t,info["owner"],"promoted" if result["accepted"] else "kept"])
                    info["visibleAfter"]=len(events)
                    info["comparison"]=compare
                if op=="dispatch" and row["output"].get("winner")=="none":
                    outcome=row["output"]
                    board=row["inputs"]["board"]
                    if retiring:
                        raise ValueError("Missing check interruption")
                    for pair in outcome.get("interrupt",[]):
                        pending=[r for r in board["observations"] if r.get("experiment")==pair
                                 and r["kind"]=="pending" and r["candidate"] in outcome["pruned"]]
                        if len(pending)!=1 or pair in retiring or pair in stopping:
                            raise ValueError("Invalid interruption request")
                        retiring[pair]=(pending[0]["candidate"],pending[0]["test"])
                    if "withdraw" in outcome:
                        cut=outcome["withdraw"]
                        actor=cut["role"]
                        parent,=[o for o in board["offers"] if o["role"]==actor and "watch" in o]
                        wake=condition(parent,nodes,watches,board["now-ms"])
                        if (wake.get("target")!=cut["target"] or cut["target"] in board["retired"]
                                or cut["target"] in board["done"] or
                                not parent["watch"]["since-ms"]+wake["limitMs"]==cut["until-ms"]<=board["now-ms"]):
                            raise ValueError("Invalid deadline withdrawal")
                        events.append([t,actor,"deadline",wake["target"]])
                        details.append(dict(at=t,owner=actor,visibleAfter=len(events),
                                            scheduling="deadline",wake=dict(wake,state="expired")))
                    if slots and outcome.get("checks"):
                        info["verification"]=[]
                        for group in outcome["checks"]:
                            key=group["candidate"]
                            prior=predecessors.setdefault(key,last_failure)
                            work=dict(candidate=alias("Patch",key),slots=[slots[k] for k in group["tests"]])
                            for test in group["tests"]:
                                awaiting[key,test]=False
                            if isinstance(board.get("ranking"),dict) and len(board["ranking"]["after"])==len(slots)+1:
                                work["priorSlot"]=prior["slot"] if prior else 0
                                if prior:
                                    work["origin"]=prior["origin"]
                            info["verification"].append(work)
                    phase=outcome.get("phase")
                    for actor,action,gate in tool_gates(board,outcome,gated,retired,observations,shared,arrivals):
                        if actor in launched or actor in permitted:
                            raise ValueError("Repeated conditional tool selection")
                        if action=="selected":
                            permitted.add(actor)
                        elif deferred.get(actor)==gate:
                            continue
                        deferred[actor]=gate
                        events.append([t,actor,action,"gate"])
                        details.append(dict(at=t,owner=actor,visibleAfter=len(events),scheduling=action,gate=gate))
                    for pause in outcome.get("pauses",[]):
                        key,active,limit=repair_pause(pause,board,outcome,observations,arrivals,slots,awaiting)
                        actor=pause["role"]
                        if actor not in nodes or pause["rival"] not in aliases.get("Patch",{}):
                            raise ValueError("Unknown repair dependency")
                        wait=dict(origin=shared[pause["fact"]],rival=alias("Patch",pause["rival"]),
                                  slots=active,limitMs=limit)
                        if deferred.get(pause["id"])==wait:
                            continue
                        deferred[pause["id"]]=wait
                        events.append([t,actor,"deferred","rival"])
                        details.append(dict(at=t,owner=actor,visibleAfter=len(events),scheduling="deferred",
                                            candidate=alias("Patch",key),repair=wait))
                    if phase in ("open","verify","repair"):
                        for field,action in (("deferred","deferred"),("agents","selected")):
                            for offer in outcome[field]:
                                actor=offer.get("role")
                                if actor not in nodes or offer.get("rank") not in range(4):
                                    raise ValueError("Invalid dispatch event")
                                delay=(prerequisite(offer,row["inputs"]["board"],nodes,action)
                                       if "delay" in offer else None)
                                if (offer["kind"]=="delegate" and
                                        ("upon" in nodes[actor])!=("watch" in offer)):
                                    raise ValueError("Missing or unexpected job condition")
                                wake=(delegation(offer,nodes,shared,observations,watches,board.get("now-ms"),action,retired)
                                      if "watch" in offer else None)
                                if action=="deferred":
                                    state=(delay,wake)
                                    if deferred.get(offer["id"])==state:
                                        continue
                                    deferred[offer["id"]]=state
                                waiting=wake and wake["state"]=="waiting"
                                events.append([t,actor,action,"provider" if delay else "helpers" if waiting else phase])
                                detail=dict(at=t,owner=actor,visibleAfter=len(events),
                                            scheduling=action,rank=offer["rank"],phase=phase,
                                            candidate=alias("Patch",offer.get("subject")))
                                if wake:
                                    detail["wake"]=wake
                                    if wake.get("initial") and action=="selected" and "origin" in wake:
                                        triggers[actor]=wake["origin"]
                                if action=="selected":
                                    saved=armed.pop(actor,None)
                                    packet=offer.get("briefing",{})
                                    cost=costs.pop(actor,None)
                                    if json.dumps(offer.get("wake-cost"),sort_keys=True)!=json.dumps(cost,sort_keys=True):
                                        raise ValueError("Changed continuation costs")
                                    if cost:
                                        if not saved or offer.get("continuation")!=saved[0] or not wake:
                                            raise ValueError("Missing conditional network")
                                        detail["choice"]=dict(origin=saved[1],reply=replies[actor][0],
                                            replyMs=cost["reply-ms"],splitMs=cost["split-ms"],
                                            marginMs=cost["margin-ms"],room=packet["split"],
                                            invoke=packet.get("continuation")=="invoke")
                                    if "guide" in packet:
                                        if packet.get("continuation")=="invoke" or actor in guides:
                                            raise ValueError("Unexpected instruction guide")
                                        guides[actor]=(offer["id"],guide_lengths(packet["guide"]))
                                    if packet.get("continuation")=="invoke":
                                        if (not saved or offer.get("continuation")!=saved[0] or not wake
                                                or wake.get("initial") or wake["state"]=="waiting"
                                                or any(observations.get(f["id"])!=f for f in packet["items"])):
                                            raise ValueError("Invalid continuation selection")
                                        through=offer["watch"]["since"] if "carried" in offer["watch"] else None
                                        invocations[actor]=(*saved,len(events),[f["id"] for f in packet["items"]],
                                                            watch_scope(offer,len(shared)),through)
                                    elif saved and packet.get("split") and not cost:
                                        raise ValueError("Missing continuation selection")
                                if delay:
                                    detail["delay"]=delay
                                details.append(detail)
                if op=="react":
                    effect=row["output"]["effect"]
                    after=row["output"]["after"]
                    if "experiments" in row["output"]:
                        proposal=row["inputs"]["event"]
                        assignments=row["output"]["experiments"]
                        labels=[r["tool"] for r in assignments]
                        if (effect!="delegate" or proposal["kind"]!="compiled"
                                or assignments!=proposal.get("bindings") or actor in approved
                                or len(labels)!=len(set(labels)) or not set(labels)<=set(proposal.get("grants",[]))):
                            raise ValueError("Invalid tool assignment decision")
                        approved[actor]=assignments
                    if re.fullmatch("[a-z-]+",effect) and re.fullmatch("[a-z-]+",after):
                        info["transition"]=effect+" → "+after
                    if row["output"].get("background")=="share":
                        action=row["inputs"]["event"]["kind"]
                        if actor not in nodes or actor in handoffs or action not in ("probe","guard","command","try","use"):
                            raise ValueError("Invalid finding admission")
                        handoffs[actor]=(action,info["visibleAfter"])
                        info["publishing"]=action
            elif kind=="pair_declined":
                handoffs.pop(role,None)
                info=None
            elif kind=="shared" and "fact" in row:
                fact=row["fact"]
                index=fact["id"]
                if (type(index) is not int or index!=len(shared)+1 or fact["source"]!=role
                        or fact["kind"] not in FACTS):
                    raise ValueError("Invalid shared fact")
                shared[index]=info["visibleAfter"]
                arrivals[index]=int(row["seconds"]*1000)
                observations[index]=fact
                info["fact"]=fact["kind"]
                check_outcome(fact,row.get("finding",""),outcomes)
                if "exit" in fact:
                    info["exit"]=fact["exit"]
                info["candidate"]=alias("Patch",fact.get("subject"))
                if "alongside" in row or role in handoffs:
                    action,source=handoffs.pop(role,(None,None))
                    if fact["kind"]!="finding" or not action or row.get("alongside")!=action:
                        raise ValueError("Invalid paired finding")
                    info.update(handoff=action,origin=source)
                if fact["kind"]=="accepted":
                    slots[fact["experiment"]]=len(slots)+1
                if fact["kind"]=="refutation":
                    info["experiment"]=alias("Test",fact.get("experiment"))
            elif kind=="model_request" and "briefing" in row:
                request_clocks[role]=(row["id"],row["seconds"],action_index)
                packet=row["briefing"]
                items=packet["items"]
                if (not all(type(i) is int and i in shared for i in items)
                        or len(set(items))!=len(items) or not set(packet["goals"])<=ports):
                    raise ValueError("Invalid briefing references")
                info["context"]=dict(sources=[shared[i] for i in items],
                                     checks=len(packet["checks"]),open=packet["goals"])
                guide=guides.pop(role,None)
                if guide or "guide" in packet:
                    if (not guide or guide[0]!=packet["offer"] or
                            json.dumps(guide[1])!=json.dumps(packet.get("guide"))):
                        raise ValueError("Changed instruction guide")
                    info["context"]["guide"]=guide[1]
                windows.pop(role,None)
                if "timeline" in packet:
                    window=[event_sample(observations[i],arrivals[i]) for i in sorted(items)]
                    if (not 1<=len(window)<=8 or
                            json.dumps(window,sort_keys=True)!=json.dumps(packet["timeline"],sort_keys=True)):
                        raise ValueError("Invalid briefing history")
                    windows[role]=window
                if role in triggers and info["context"]["sources"][:1]!=[triggers.pop(role)]:
                    raise ValueError("Missing or displaced job trigger")
                if packet.get("excerpts"):
                    ids=packet["excerpts"]
                    if (not reading or role in requested or not isinstance(ids,list) or
                            any(type(i) is not int or not 1<=i<=len(reading[1]) for i in ids)
                            or len(ids)!=len(set(ids))):
                        raise ValueError("Invalid excerpt reference")
                    info["context"]["reading"]=reading[0]
                    info["context"]["excerpts"]=ids
                requested.add(role)
                offered=available[role]={}
                for index in packet.get("recall",[]):
                    if (type(index) is not int or index in offered or index not in diagnostics
                            or diagnostics[index][0]!=role or diagnostics[index][2]!=1):
                        raise ValueError("Invalid private command briefing")
                    offered[index]=diagnostics[index][1]
                if offered:
                    info["context"]["recall"]=list(offered.values())
            elif kind=="model_response":
                info["tokens"]=int((row.get("usage") or {}).get("total_tokens",0))
                request=request_clocks.pop(role,None)
                replies.pop(role,None)
                if "delivery" in row:
                    if not request or row.get("requestId")!=request[0]:
                        raise ValueError("Missing request for reply clock")
                    info["delivery"]=dict(origin=request[2],**delivery_ms(row,request[1]))
                    replies[role]=(action_index,reply_ms(request[1],row["delivery"]["polled"]))
            elif kind in ("check_interrupt","check_released"):
                pair,key,test=row["experiment"],row["sha256"],row["test"]
                if test not in slots or "value" in row or "ms" in row:
                    raise ValueError("Invalid interruption event")
                if kind=="check_interrupt":
                    if retiring.pop(pair,None)!=(key,test) or pruned.get(key,(None,))[0]!=role:
                        raise ValueError("Invalid check interruption")
                    basis=pruned[key][1]
                    stopping[pair]=(role,key,test,action_index)
                    phase="stopping"
                else:
                    record=stopping.pop(pair,None)
                    if not record or record[:3]!=(role,key,test):
                        raise ValueError("Invalid check release")
                    basis=record[3]
                    phase="released"
                info.update(release=phase,origin=basis,slot=slots[test],candidate=alias("Patch",key))
            elif kind in ("receipt","check","candidate","join","pruned"):
                info["evidence"]=kind
                info["experiment"]=alias("Test",row.get("experiment"))
                info["candidate"]=alias("Patch",row.get("sha256"))
                if kind=="join":
                    joined=(row.get("sha256"),action_index)
                    if conclusion:
                        if conclusion[0]!=joined[0]:
                            raise ValueError("Winning verdict changed at join")
                        info["conclusion"]=conclusion[2]
                if kind=="check" and "sha256" in row and "experiment" in row:
                    awaiting.pop((row["sha256"],row.get("test")),None)
                    last_pass=(row["sha256"],row["experiment"],action_index) if row["value"] is True else None
                if kind=="pruned" and "sha256" in row:
                    pruned[row["sha256"]]=(role,action_index)
                if kind in ("check","receipt"):
                    info["value"]=row["value"]
                if kind=="check" and row.get("test") in slots:
                    info["slot"]=slots[row["test"]]
                    if row["value"] is False:
                        last_failure=dict(slot=info["slot"],origin=action_index)
                if kind=="receipt":
                    request=row.get("request",{})
                    port=request.get("role")
                    info["port"]=port if port and NAME.fullmatch(port) else ""
                    info["checkpoint"]=alias("World",request.get("checkpoint"))
                    if not row["value"]:
                        retry=next((r for r in row["state"].get("pending",[]) if r["role"]==port),{})
                        info["restored"]=bool(retry and retry.get("kind")=="repair" and request.get("checkpoint")
                                              and request["checkpoint"]==retry.get("checkpoint")
                                              and request.get("ticket")!=retry.get("ticket"))
            else:
                info=None
            if info is not None:
                details.append(info)
            for step in row.get("state",{}).get("steps",[]):
                if re.fullmatch(r"[a-z-]+",step["op"]):
                    events.append([t,role,"flow",step["op"]])
    return dict(nodes=list(nodes.values()),events=events,flows=flows,details=details),origin


def candidate_fields(folder,state,*,private_source=False):
    path=folder/"events.jsonl"
    if not path.exists():
        return {}
    graph,origin=project_graph(path,private_source=private_source)
    elapsed=state.get("seconds",0)
    if origin and state.get("status")=="running":
        elapsed=max(elapsed,time.time()-origin)
    return dict(graph=graph,seconds=round(elapsed,2))
