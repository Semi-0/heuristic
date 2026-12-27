"""Cross-check a pair of scripted races and an ACP handoff. No effects or model calls."""
import argparse
from datetime import datetime
import gzip
import json
from pathlib import Path
import re
from audit_controls import audit, read_log, require, seconds
from fixture import PROMPT
from race_control import TOOLS

HERE = Path(__file__).parent
ROLES = ["left","middle","right"]


def budget(event):
    grants, ids = event["grants"], event["containers"]
    require(grants.keys()==ids.keys() and "collector" in grants and
            len(set(ids.values()))==len(ids) and all(re.fullmatch("[a-f0-9]{64}",c)
            for c in ids.values()),"Invalid container set")
    shares = {}
    for role, record in grants.items():
        n = record["units"]
        require(type(n) is int and n>0 and record["cpu"]*4 == record["period"]*n and
                record["period"]>0 and record["memory"]==n*2**30 and
                record["swap"]==0 and record["pids"]==n*32,"Kernel limits differ")
        shares[role] = n
    require(sum(shares.values())<=8,"Exceeded shared budget")
    return shares


def check_trace(root, events, winner):
    log = read_log(root/"leases.jsonl")
    requests = [r for r in events if r["kind"]=="model_request"]
    order, = [e for e in events if e["kind"]=="order"]
    require(order["source"]==(HERE/"grants.lain").read_text() and
            order["decision"]["idle"]==1 and order["decision"]["remaining"]==0 and
            [q["request"] for q in order["decision"]["issued"]]==[q["lease"] for q in requests],
            "Model grant mismatch")
    require(len(requests)==3 and [r["role"] for r in requests]==ROLES and
            [r["seq"] for r in log]==list(range(len(log))) and
            log[-1]["action"]=="verified" and log[-1]["idle"]==4 and log[-1]["remaining"]==0
            and log[-1]["premise-count"]==2 and log[-1]["sealed"] is True,
            "Incomplete session")
    granted = [[r["lease"][0],"W"+str(ROLES.index(r["role"])+1)] for r in requests]
    require([w for e in log for w in e["issued"]]==granted and
            sorted(e["receipt"] for e in log if e["action"]=="accepted")==sorted(granted),
            "Wrong grant or receipt")
    files = list((root/"model-traces").glob("*/*.gz"))
    require(len(files)==6,"Unexpected request count")
    traces = {}
    for file in files:
        kind = file.name.split(".")[1]
        with gzip.open(file) as f:
            record = json.load(f)
        traces[record["requestId"],kind] = record[kind]
    for event in requests:
        request,reply = (traces[event["id"],k] for k in ("request","response"))
        mapped = {"right":"left","left":"right"} if winner=="left" else {}
        tool = TOOLS[mapped.get(event["role"],event["role"])]
        require(request["messages"]==[dict(role="user",content=s) for s in (PROMPT,event["role"])]
                and request["max_tokens"]==8192 and request["temperature"]==1 and
                request["chat_template_kwargs"]==dict(enable_thinking=True,reasoning_effort="xhigh")
                and reply["http-status"]==200 and reply["finish-reason"]=="stop"
                and not reply["truncated?"] and json.loads(reply["text"])=={"command":tool},
                "Missing transport evidence")


def inspect_race(root, report):
    trace = root/"branch-trace"
    events = read_log(trace/"events.jsonl")
    check_trace(trace,events,report["selection"])
    require([r["seconds"] for r in events]==sorted(r["seconds"] for r in events),"Out-of-order events")
    select = lambda k:[r for r in events if r["kind"]==k]
    def event(k,role):
        row, = [e for e in select(k) if e["role"]==role]
        return row
    winner = report["selection"]
    slow, = set(ROLES)-{"middle",winner}
    rows = [r for r in events if "grants" in r]
    expected = [{"collector":8},{"collector":2}]
    for role in ROLES:
        expected.append(dict(expected[-1], **{role:2}))
    active = dict(expected[-1])
    for role in ROLES:
        if role!=winner:
            active.pop(role)
            expected.append(dict(active))
    expected.extend([{"collector":2,winner:6},{"collector":2},{"collector":8}])
    require([budget(r) for r in rows]==expected,"Allocation history")
    ids = rows[4]["containers"]
    require(ids["collector"][:12]==report["container"] and
            all(ids[r]==v for e in rows for r,v in e["containers"].items()),"Changed environment")
    require([e["role"] for e in select("opened")]==ROLES and
            sorted(e["role"] for e in select("released"))==ROLES and
            sorted(e["role"] for e in select("launched"))==ROLES and
            sorted(e["role"] for e in select("arrived"))==ROLES,"Tool lifecycle")
    for role in ROLES:
        requested = event("release-requested",role)
        require(requested["container"]==ids[role] and requested["busy"]==(role==slow) and
                requested["seconds"]<=event("released",role)["seconds"],"Withdrawal receipt")
    fail, good = select("checked")
    jump, = select("backjump")
    publication, = select("promoted")
    require(fail["role"]=="middle" and not fail["passed"] and good["role"]==winner and good["passed"]
            and jump["previous"]!=jump["ticket"] and jump["role"]==fail["role"]
            and report["refused"]==[fail["digest"]] and good["digest"]!=fail["digest"]
            and publication["role"]==winner and publication["head"]==good["head"]
            and publication["digest"]==report["digest"]==good["digest"]
            and publication["submitted"]==report["receipt"]["head"] and
            events[-1]["kind"]=="verified" and
            events[-1].get("proof")=={"status":"verified","premise-count":2,"cancel":[]},
            "Selection or proof mismatch")
    proposals = select("proposal")
    require(len(proposals)==4 and proposals[0]["source"]==(HERE.parent/"workspaces.lain").read_text()+(HERE/"race.lain").read_text()
            and all(e["source"] is None for e in proposals[1:])
            and [e["decision"]["plan"] for e in proposals]==[
                dict(effect="split",primary=2,roles=ROLES,units=2),dict(effect="await"),
                dict(effect="retain",id=winner,units=6,release=[r for r in ROLES if r!=winner]),
                dict(effect="promote",id=winner)], "Effect decisions")
    starts = [r["seconds"] for r in select("launched")]
    first, second, last = select("arrived")
    cancel = event("release-requested",slow)["seconds"]
    retired = event("released",slow)["seconds"]
    require(max(starts)<first["seconds"]<=fail["seconds"]<=jump["seconds"]<=proposals[1]["seconds"]
            <second["seconds"]<=good["seconds"]<=proposals[2]["seconds"]<=cancel
            <=last["seconds"]<=retired<=rows[-3]["seconds"]<=proposals[-1]["seconds"]
            <=rows[-1]["seconds"]<=publication["seconds"] and
            [e["role"] for e in (first,second,last)]==["middle",winner,slow] and
            [e["exit"] for e in (first,second,last)]==[0,0,137],"No verified overlap or release")
    return dict(selection=winner, cancelled=slow, tool_start=min(starts),
                backjump=jump["seconds"], accepted=good["seconds"], release=retired,
                cancel_seconds=retired-cancel, promoted=publication["seconds"],
                handoff=events[-1]["seconds"], policy_seconds=sum(p["elapsed"] for p in proposals),
                resumed=[e["decision"]["reused"] for e in proposals[1:]])


def summarize(right,left,acp):
    checksums, patches, cases = set(),set(),{}
    for label, root in (("right",right),("left",left),("acp",acp)):
        name = "autolith" if label=="acp" else "race"
        trial = root/(root.name+"-"+name)
        info = audit(trial)
        stored = json.loads((root/(name+".json")).read_bytes())
        result = json.loads((trial/"result.json").read_bytes())
        require(info==dict(stored,wall=None) and info["case"]==name and info["passed"], "Grade drift")
        checksums.add(result["task_checksum"])
        patches.add(info["digest"])
        begin = datetime.fromisoformat(result["agent_execution"]["finished_at"])
        verify = datetime.fromisoformat(result["verifier"]["started_at"])
        row = dict(wall=stored["wall"],agent=seconds(result["agent_execution"]),
                   verifier=seconds(result["verifier"]),handoff_gap=(verify-begin).total_seconds(),
                   setup=sum(seconds(result[k]) for k in ["environment_setup","agent_setup"]))
        require(row["wall"]>=seconds(result)>0,"Invalid wall clock")
        if name=="race":
            require(info["selection"]==label,"Unexpected branch")
            row.update(inspect_race(root,info))
        else:
            require([budget(e) for e in info["resources"]]==[{"collector":8}]*2 and
                    all(e["containers"]["collector"][:12]==info["container"] for e in info["resources"])
                    and [v["status"] for k,v in info["acp"] if k=="acp-tool"]==["in_progress","completed"]
                    and any(k=="acp-end" and v["method"]=="session/prompt" and v["stop"]=="end_turn"
                            for k,v in info["acp"]),"Missing ACP receipt")
        cases[label] = row
    require(len(checksums)==len(patches)==1,"Mismatched tasks or committed diffs")
    return dict(task=checksums.pop(),patch=patches.pop(),cases=cases)


def publish(root, label, clock, output):
    """Only for this audited public fixture. Never serialize the raw log."""
    events = read_log(root/"branch-trace/events.jsonl")
    with output.open("x") as sink:
        for i,e in enumerate(events):
            role, action = e["role"], e["kind"]
            require(role in ROLES+["goal","architect","collector"] and action in {
                "runtime","resize","proposal","opened","order","model_request","launched","arrived",
                "checked","backjump","release-requested","released","promoted","verified"}, "Private event")
            item = dict(seq=i,ms=round(e["seconds"]*1000),type="workspace",role=role,action=action)
            if not i:
                item.update(title=label, mode="Scripted", roles=ROLES)
            if "grants" in e:
                item["units"] = budget(e)
                require(set(item["units"]) <= set(ROLES+["collector"]), "Unexpected grant")
            if action=="proposal":
                plan = e["decision"]["plan"]
                item.update(effect=plan["effect"], cost=round(e["elapsed"]*1000))
                if "id" in plan:
                    item["selected"] = plan["id"]
                if plan["effect"]=="split":
                    item["source"] = (HERE/"race.lain").read_text()
            if action=="arrived":
                item["exit"] = int(e["exit"])
            if action=="checked":
                item["pass"] = bool(e["passed"])
            if action=="release-requested":
                item["busy"] = bool(e["busy"])
            if action=="verified":
                item.update(grade=1,wall=round(clock["wall"]*1000),verifier=round(clock["verifier"]*1000))
            sink.write(json.dumps(item)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay",type=Path)
    for name in ("right","left","acp"):
        parser.add_argument(name,type=Path)
    opt = parser.parse_args()
    result = summarize(opt.right,opt.left,opt.acp)
    if opt.replay:
        opt.replay.mkdir(mode=0o700)
        publish(opt.right,"Original",result["cases"]["right"],opt.replay/"2-workspace.jsonl")
        publish(opt.left,"Swapped",result["cases"]["left"],opt.replay/"1-workspace.jsonl")
    print(json.dumps(result,indent=2))
