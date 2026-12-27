"""Join both private turns to the meter, ledger, source and authorized memory."""
import argparse
import json
from pathlib import Path
from statistics import mean, median

from audit_meter import packet, read as load_trace, rows
from audit_provider import check_supply, leg, load, require
from dialogue import parse
from index_control import BUDGET, COMPONENTS, GOAL, ROOM, program
from journal_tree import History


def review(path, messages, result, case, indexed):
    history = History(path)
    def events(kind):
        return [r for r in history.events.values() if r["kind"]==kind]
    require(not events("launched") and len(history.nodes)==2 and
            {j.role for j in history.nodes.values()}=={"goal","right"}, "Unexpected dispatch")
    first, second = events("order")
    orders = [first,second]
    grants = [e["decision"] for e in orders]
    require(first["source"]==program(indexed) and second["source"] is None
            and grants[0]["brief"]==grants[1]["brief"], "Policy or deadline changed")
    brief = grants[0]["brief"]
    require(brief["catalog"]==(["worker","exit","unverified_label"] if indexed else [])
            and "recall" not in brief and brief["jobs"]==["report"], "Unexpected view")
    leases = rows(path,"leases.jsonl")
    require([e["action"] for e in leases]==["open"]+["observed","scheduled","accepted"]*2
            and all(leases[i]["issued"]==[leases[i+1]["receipt"]] and leases[i+1]["idle"]==4
                    and not leases[i+1]["draining"] for i in [2,5]), "Missing or unsettled turn")
    groups = {}
    for file in (path/"model-traces").glob("*/*.request.json.gz"):
        sent = load_trace(file)
        got = load_trace(file.with_name(file.name.replace(".request.",".response.")))
        require(sent["requestId"]==got["requestId"] and sent["call"]==got["call"]
                and sent["requestId"] not in groups,"Mismatched or duplicate trace")
        groups[sent["requestId"]] = (sent["request"],got["response"])
    require(len(groups)==len(list((path/"model-traces").glob("*/*.response.json.gz")))==2,
            "Missing turn traces")
    inputs = []
    node = history.current["right"]
    position = case["order"].index(case["component"])
    expected = case["codes"][position]
    target = "turn-"+str(1+position)
    opening, = events("opening")
    replies = events("model_reply")
    requests = events("model_request")
    contexts = events("context")
    memory = history.memory
    require(memory.withdrawn=={"turn-7"} and
            all("turn-"+str(n) not in memory.visible("right") for n in (6,7)), "Reader scope")
    for n, component in enumerate(case["order"]):
        entry = memory.entries["turn-"+str(1+n)]
        require(entry["unverified_label"]=="check "+component+" imports" and
                entry["worker"]=="left" and entry["exit"]==0 and
                json.loads(entry["text"])["stdout"].startswith(component+": missing module "+
                                                               case["codes"][n]+" "), "Changed case")
    for i,(request,context,reply,order,wire) in enumerate(zip(
            requests, contexts, replies, grants, messages, strict=True)):
        uid = request["id"]
        body, answer = groups[uid]
        require(uid==context["request"]==reply["request"] and request["step"]==i+1
                and request["deadline"]==int(opening["deadline"]*1000)
                and request["lease"]==context["lease"]==[2+3*i,"right"] and
                order["issued"]==[dict(role="right",request=request["lease"])]
                and order["alarm"] and 0<order["wake-ms"]<=300000, "Wrong timed grant")
        require(packet(body,BUDGET)==wire["body"] and answer["http-status"]==200
                and answer["text"]==wire["text"]==reply["text"]
                and answer["usage"]==wire["usage"]==reply["usage"]
                and answer["finish-reason"]==wire["finish"]==reply["finish"]
                and answer["truncated?"]==reply["truncated"] and not wire["tool"]
                and not body.get("tools"), "Provider and worker disagree")
        p = context["projection"]
        require(p["tokens"]==wire["usage"]["prompt_tokens"] and p["status"]=="ready"
                and p["limit"]==ROOM+BUDGET.output and p["reserve"]==BUDGET.output
                and p["tokens"]<=ROOM, "Projection mismatch")
        _, task, update, *seen = body["messages"]
        header = json.loads(update["content"])
        phase = "second" if i else "first"
        require(task["content"]==GOAL.format(component=case["component"])+
                f"\nThis is the {phase} action." and header["policy"]==program(indexed)
                and header["experiment"]["brief"]==brief, "Unexpected instructions")
        catalog = header["history"]["recent"]
        # turn.clj counts reader-authorized rows before excluding withdrawals.
        # The worker index and actual packet both have to exclude them.
        recorded = [e["receipt"]["id"] for e in events("archive")
                    if e["seconds"] < context["seconds"]]
        authorized = [key for key in recorded if "right" in memory.entries[key]["readers"]]
        active = [key for key in authorized if key not in memory.withdrawn]
        require([e["id"] for e in catalog[:6]]==["turn-"+str(n) for n in (1,2,3,4,5,8)]
                and catalog==memory.refs("right",brief["catalog"])[:len(catalog)]
                and len(authorized)==p["available"] and len(catalog)==header["history"]["count"]
                and [e["id"] for e in catalog]==active and set(p["ids"])<=set(active),"Wrong index")
        require(all(code not in json.dumps(body["messages"][:3]) for code in case["codes"])
                and all(code not in json.dumps(seen) for code in case["codes"][5:])
                and [m["content"] for m in seen]==[history.recall(node,key) for key in p["ids"]],
                "Evidence drift or exposed module")
        inputs.append(p["ids"])
    require(inputs[0]==["turn-8"] and all(code not in json.dumps(messages[0]["body"])
                                           for code in case["codes"]), "First answer leak")
    actions = [parse({"text":r["text"],"truncated?":r["truncated"]},[kind])
               for r,kind in zip(replies,["inspect","signal"],strict=True)]
    query, report = actions
    actual = None
    if query.get("stream")=="memory" and query.get("offset")==0:
        page, = events("page")
        ref = query["output"]
        actual = dict(ref=ref,available=page["available"])
        if page["available"]:
            require(page["source"]==ref and page["stream"]=="memory" and page["offset"]==0
                    and page["ref"] in inputs[1], "Read not delivered")
            if ref!="history":
                require(ref in inputs[1] and memory.entries[page["ref"]]["needs"]==[ref] and
                        json.loads(history.recall(node,page["ref"]))["text"]==
                        history.recall(node,ref).encode()[:512].decode("utf-8","replace"),
                        "Missing supporting observation")
    else:
        require(not events("page"),"Unexpected read")
    lookup, = events("lookup")
    verdict, = events("verdict")
    matched = actual==dict(ref=target,available=True)
    verified = matched and target in inputs[1] and report==dict(action="signal",name=expected)
    require(lookup["selected"]==actual and verdict["matched"]==matched
            and verdict["verified"]==verified and result==dict(indexed=indexed,matched=matched,
                verified=verified,selected=actual,before=inputs[0],after=inputs[1],report=report),
            "Wrong verdict")
    return dict(target=target,selected=actual,matched=matched,verified=verified,
                report=("correct" if verified else "unknown" if report.get("name")=="unknown"
                        else "invalid" if report["action"]=="invalid" else "other"),
                ids=inputs,firstGrant=requests[0]["seconds"],lookup=lookup["seconds"],
                verdict=verdict["seconds"],allocation=sum(e["elapsed"] for e in orders),
                context=sum(e["elapsed"] for e in contexts),
                handoff=requests[1]["seconds"]-replies[0]["seconds"])


def audit(root):
    pairs = load(root/"pairs.json")
    require([case["component"] for case in pairs]==list(COMPONENTS)
            and all(sorted(case["order"])==sorted(COMPONENTS) and len(set(case["codes"]))==7
                    for case in pairs)
            and sorted(case["order"].index(case["component"]) for case in pairs)==list(range(5)),
            "Unbalanced cases")
    records, terminal, charges = [], [], {}
    for index, case in enumerate(pairs):
        for indexed in ([False,True] if index%2==0 else [True,False]):
            name = "indexed" if indexed else "plain"
            folder = root / f"{index+1}-{name}"
            record = leg(folder,"ddb",charges,False,limits=BUDGET,
                         review=lambda *args:review(*args,case,indexed))
            terminal.append(dict(load(folder/"ddb"/"result.json"),pair=index+1))
            records.append(dict(record,pair=index+1,arm=name))
    check_supply(root,charges,owners=10,limits=BUDGET)
    require(load(root/"terminal.json")==terminal,"Terminal disagreement")
    arms = {}
    for name in ("plain","indexed"):
        arm = [r for r in records if r["arm"]==name]
        wall = [r["wall"] for r in arm]
        timing = {k:mean(r["outcome"][k] for r in arm) for k in
                  ["firstGrant","lookup","verdict","handoff","allocation","context"]}
        arms[name] = dict(matched=sum(r["outcome"]["matched"] for r in arm),
                          verified=sum(r["outcome"]["verified"] for r in arm),
                          mean=mean(wall),median=median(wall),low=min(wall),high=max(wall),
                          outside=mean(r["outsideReservations"] for r in arm),
                          tokens=sum(r["tokens"] for r in arm),**timing)
    return dict(arms=arms,records=records)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder),indent=2))
