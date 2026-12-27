"""Audit scripted response controls and optionally classify archived replies offline."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path

from alongside_control import BAD
from alongside_replay import recording, document
from audit_direct import TEAM, verify_product
from audit_finished import journal, matches_evidence
from audit_incremental import continuations
from audit_open import journal_leases
from check_grader import require
from dialogue import action_body, parse
from observe_pilot import project
from pilot import client, settings
from pilot_metrics import read
from response_control import CASES, BROKEN, MALFORMED, GOAL, observed, script


def historical(task):
    """Read counts and transport shapes only. No shell dispatch or raw output."""
    def traces(suffix):
        result = {}
        for file in (task/"model-traces").glob("*/*."+suffix+".json.gz"):
            with gzip.open(file) as data:
                row = json.load(data)
            require(row["requestId"] not in result, "Duplicate request")
            result[row["requestId"]] = row
        return result

    requests, responses = traces("request"), traces("response")
    rows = journal(task/"events.jsonl")
    failures = []
    calls = {}
    last = {}
    for i, row in enumerate(rows):
        role = row["role"]
        if row["kind"]=="model_request":
            calls[row["id"]] = len(calls)+1
        if row["kind"]=="model_reply":
            last[role] = row
        if row["kind"]!="intent" or row["action"]!="invalid":
            continue
        key = last[role]["request"]
        source, target = requests[key], responses[key]
        reply = target["response"]
        require(source["call"]==target["call"] and reply["usage"]==last[role]["usage"],
                "Different response")
        instruction = next(e["instruction"] for e in reversed(rows[:i]) if e["role"]==role
                           and e["kind"]=="effect" and e["instruction"]["op"]=="intent")
        body, wrapped = action_body(reply,True)
        choices = instruction["choices"]
        require(parse(reply,choices)["action"]=="invalid" and reply["finish-reason"]=="stop"
                and reply["truncated?"] is False, "Unexpected original action")
        old_note = rows[i-1]
        follow = next(e for e in rows[i+1:] if e["role"]==role and e["kind"]=="context")
        require(old_note["category"]=="diagnostic" and old_note["readers"]==[role]
                and old_note["ref"] in follow["projection"]["ids"],"Missing feedback")
        messages = requests[follow["request"]]["request"]["messages"]
        require(any("Invalid action or incomplete JSON." in m["content"] for m in messages[3:]),
                "Different diagnostic")
        raw = reply["text"].strip()
        shape = "complete" if wrapped else "missing-close" if raw.startswith("<tool_call>") else "invalid-json"
        if shape=="missing-close":
            require(not raw.endswith("</tool_call>"),"Expected missing close tag")
        if shape=="invalid-json":
            try:
                json.loads(raw)
            except json.JSONDecodeError as error:
                require("Unterminated" in error.msg,"Different failure")
            else:
                raise ValueError("Expected malformed JSON")
        failures.append(dict(call=calls[key],shape=shape,ms=target["atMs"]-source["atMs"],
                             completion=reply["usage"]["completion_tokens"],
                             would_parse=parse(body,choices)["action"]))
    require(len(calls)==len(requests)==36 and len(responses)==35 and
            [r["call"] for r in failures]==[1,23,24,27] and
            [r["would_parse"] for r in failures]==["inspect","invalid","invalid","invalid"],
            "Unexpected interrupted trace")
    return failures


def verify(folder,case,package):
    result = read(folder/"result.json")
    rows = journal(folder/"events.jsonl")
    continuations(rows)
    def events(kind):
        return [r for r in rows if r["kind"]==kind]
    replies = script(case)
    require(read(folder/"replies.json")==replies,"Different scripted responses")
    direct = case in ("plain","wrapped")
    stay = case in ("stay","syntax")
    winner = "left" if direct or stay else "right"
    category = {"cut":"cut-action","revise":"rejected-plan"}.get(case,"invalid-action")
    callers = ["architect"]+([] if direct else ["left",winner])+[winner]
    requests = events("model_request")
    require(result["calls"]==len(callers) and result["revisions"]==int(not direct)
            and [r["role"] for r in requests]==callers
            and [r["request"] for r in events("model_reply") if r["status"]=="accepted"]==
                [r["id"] for r in requests]==[r["request"] for r in events("context")],
            "Unexpected worker, call count or reply")
    acts = events("intent")
    expected = ([] if direct else ["revise" if case=="revise" else "invalid","inspect"])+["submit"]
    require([r["action"] for r in acts]==expected and not events("signal")
            and [r["role"] for r in events("direct")]==["architect"]*direct
            and [r.get("wrapped",False) for r in events("direct")+acts]==
                ([case=="wrapped"]*2 if direct else [False,stay,False]),"Changed action shape")
    orders = events("order")
    sources = [("goal",package.initial)]
    if not direct:
        sources.append(("architect",replies["architect"][0]["text"]))
    if case=="revise":
        sources.append(("left",BAD))
    require([(r["role"],r["source"]) for r in orders if r["source"] is not None]==sources,
            "Unexpected source history")
    timeline = [dict(id=1,ms=0,source="session",kind="open")]
    notes, active, grant = {},None,None
    remaining = 24
    seen = set()
    prior = {}
    for row in rows:
        role,kind = row["role"],row["kind"]
        require(row["id"] not in seen and row["after"]==prior.get(role),"Broken event history")
        prior[role]=row["id"]
        seen.add(row["id"])
        if kind=="evidence":
            ref = row["ref"]
            require(row["readers"]==[role] and ref=="turn-"+str(1+len(notes)), "Changed readership")
            if row["category"]=="diagnostic":
                require(not direct and not notes and role=="left" and row["fault"]==category
                        and row["observation"]==2, "Unexpected diagnostic")
                timeline.append(dict(source=role,kind=category,id=2))
                error = MALFORMED if case=="syntax" else BROKEN
                notes[ref] = (role, dict(worker=role,error=error))
            else:
                require(role==winner and row["category"]=="shell" and "fault" not in row,
                        "Unexpected evidence")
                notes[ref] = (role, observed(winner,"commit-product","committed=42"))
        if kind=="order":
            decision = row["decision"]
            obs = decision["observations"]
            for actual,entry in zip(obs["timeline"],timeline,strict=True):
                entry.setdefault("ms",actual["ms"])
            require(obs["timeline"]==row["observations"]["timeline"]==timeline
                    and obs["capacity"]==4 and obs["remaining"]==remaining and obs["refutations"]==0
                    and row.get("library_sha256")== (sha256(package.library.encode()).hexdigest()
                                                    if row["source"] else None),"Changed observations")
            if decision["status"]=="invalid":
                require(case=="revise" and role=="left" and decision["error"]=="Invalid allocation offer"
                        and not decision.get("issued"),"Incorrect rejection")
                continue
            active = row["source"] or active
            require(grant is None and decision["status"]=="scheduled" and decision["idle"]==3
                    and decision["remaining"]==remaining-1,"Unexpected decision")
            grant, = decision["issued"]
            remaining -= 1
        if kind=="model_request":
            require(grant and grant["request"]==row["lease"] and grant["role"]==role,"Wrong lease")
            grant = None
            packets = read(folder/(row["id"]+".json"))
            data = json.loads(packets[2]["content"])
            header = data.get("board",data)
            require(packets[1]["content"]==GOAL and header["experiment"]["events"]==timeline
                    and data.get("active",data.get("policy"))==active and
                    header["allocation"]["issued"]==[role] and "invalid-action" in header["guide"],
                    "Changed worker input")
            allowed = {k:v for k,(reader,v) in notes.items() if role==reader}
            require(matches_evidence(packets[3:],allowed),
                    "Incorrect diagnostic or unauthorized disclosure")
        if kind=="context":
            p = row["projection"]
            require(p["ids"]==list(allowed) and p["limit"]==131072 and p["reserve"]==12288,
                    "Unexpected projected evidence")
    require(grant is None and len(notes)==1+int(not direct) and len(timeline)==len(notes)
            and [r["receipt"]["id"] for r in events("archive")]==list(notes),"Missing receipt")
    require([r["role"] for r in events("launched")]==[winner]==[r["role"] for r in events("arrived")]
            and sorted(r["role"] for r in events("released"))==sorted(TEAM)
            and [r["passed"] for r in events("checked")]==[True]
            and not events("backjump") and not events("pruned"),"Changed public verification")
    proof = verify_product(folder,events,result,winner,remaining,[])
    return dict(calls=result["calls"],leases=len(journal_leases(folder)),orders=len(orders),
                receipts=len(events("receipt")),policy=sum(r["elapsed"] for r in orders),
                proof=proof["seconds"],wall=result["wall"],winner=winner)


def compare(root):
    package = client("ddb")
    require(settings(package)==read(root/"open.json")["settings"],"Different endpoint")
    data,arms,patches = {},[],set()
    for case,label in CASES.items():
        stats = verify(root/case,case,package)
        data[case] = stats
        patches.add(read(root/case/"result.json")["patch"])
        arm = recording(root,case,stats,label=label)
        view = arm["events"]
        if case not in ("plain","wrapped"):
            i, = [j for j,e in enumerate(view) if "fault" in e]
            require([r["diagnostics"] for r in view if "diagnostics" in r]==[[i],[i]]
                    and [r["r"] for r in view if r["k"]=="context" and i in r["evidence"]]
                    ==["left"]*(2 if case in ("stay","syntax") else 0),"False feedback link")
        arms.append(dict(pair=len(arms)+1,**arm))
    html = document(arms)
    require(len(patches)==1 and "commit-product" not in html and BROKEN not in html
            and MALFORMED not in html,"Patch mismatch or leaked private evidence")
    return data,html


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--interrupted",type=Path)
    args = parser.parse_args()
    if args.interrupted:
        failures = historical(args.interrupted)
        (args.folder/"history.json").write_text(json.dumps(failures,indent=2))
    stats,html = compare(args.folder)
    (args.folder/"results.json").write_text(json.dumps(stats,indent=2))
    (args.folder/"replay.html").write_text(html)
    print(json.dumps(stats,indent=2))
