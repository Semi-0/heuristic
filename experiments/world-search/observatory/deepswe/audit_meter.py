"""Independently reconcile the scripted final-hop requests, balances and receipts."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from meter import MODEL, TEMPLATE, Limits, packet, require
from inference import encode

LIMITS = Limits(66560, calls=6)
PROFILE = dict(model=MODEL, stream=True, temperature=1.0, max_tokens=12288,
               chat_template_kwargs=TEMPLATE, stream_options={"include_usage":True})


def rows(root, file):
    return [json.loads(s) for s in (root/file).read_text().splitlines()]


def read(path):
    with gzip.open(path) as f:
        return json.load(f)


def trace_packets(root, wire, journal):
    """Bind each context and raw client trace to exactly one final-hop request."""
    requests = [e for e in journal if e["kind"]=="model_request"]
    contexts = {e["request"]:e["projection"] for e in journal if e["kind"]=="context"}
    files = list((root/"model-traces").glob("*/*.request.json.gz"))
    require(len(files)==len(requests)==len(contexts)==len(wire)==sum(e["kind"]=="context"
            for e in journal), "Missing DDB traces")
    packets, seen = {}, set()
    for path in files:
        sent = read(path)
        got = read(path.with_name(path.name.replace(".request.",".response.")))
        key = sent["requestId"]
        body = packet(sent["request"],LIMITS)
        digest = sha256(encode(body)).hexdigest()
        actual, = [e for e in wire.values() if e["digest"]==digest]
        n = actual["prompt"]
        require(key==got["requestId"] and key in contexts and key not in seen and
                contexts[key]["tokens"]==n and contexts[key]["reserve"]==LIMITS.output and
                contexts[key]["status"]=="ready" and n+LIMITS.output<=contexts[key]["limit"] and
                got["response"]["usage"]==dict(prompt_tokens=n,completion_tokens=40,total_tokens=n+40)
                and got["response"]["finish-reason"]=="stop", "Trace or context drift")
        packets[key] = (body["messages"],got["response"]["text"])
        seen.add(key)
    require(set(packets)=={e["id"] for e in requests}, "Missing request link")
    return packets, contexts, requests


def ddb(root, wire, report):
    leases = rows(root, "leases.jsonl")
    journal = rows(root, "events.jsonl")
    orders = [e for e in journal if e["kind"]=="order"]
    packets, contexts, requests = trace_packets(root, wire, journal)
    require([e["role"] for e in requests]==["architect","scout","hedge","confirm"] and
            len(contexts)==len(wire)==4 and len(orders)==3, "Missing DDB requests")
    author, scout, hedge, confirm = [packets[e["id"]] for e in requests]
    require(author[1]==orders[1]["source"]==(HERE/"metered.lain").read_text()
            and orders[2]["source"] is None and orders[2]["decision"]["reused"]
            and json.loads(author[0][-1]["content"])["board"]["tokens-free"]==LIMITS.tokens
            and scout[1]==confirm[1]=="east" and hedge[1]=="obsolete" and
            confirm[0][-1]==dict(role="user",content="Scout observed east."), "Revision or feedback drift")
    require([r["seq"] for r in leases]==list(range(12)) and
            [r["action"] for r in leases]==["open","observed","scheduled","accepted",
             "observed","scheduled","accepted","observed","scheduled","accepted","verified","retired"]
            and all(r["capacity"]==4 for r in leases), "Wrong ledger")
    plans = [e for e in leases if e["action"]=="scheduled"]
    require([e["issued"] for e in plans]==[[[2,"W1"]],[[5,"W2"],[5,"W3"]],[[8,"W4"]]]
            and plans[-1]["cancel"]==[[5,"W3"]] and leases[-2]["busy"]==[[5,"W3"]]
            and leases[-1]["receipt"]==[5,"W3"] and not leases[-1]["busy"]
            and all(r["sealed"] for r in leases[-2:]) and leases[-2]["premise-count"]==2
            and journal[-1]["proof"]["status"]=="verified" and report["result"]==
                dict(revisions=1,withdrawals=1,verified=True,remaining=2,retired="retired"),
            "Incorrect proof or late receipt")
    def cost(i):
        return contexts[requests[i]["id"]]["tokens"]
    for i,(e,spent,held,calls) in enumerate(zip(plans,[0,cost(0)+40,cost(0)+cost(1)+80],
                                                  [0,0,cost(2)+12288],[6,5,3],strict=True)):
        expected = {"tokens-free":66560-spent-held,"tokens-held":held,
                    "tokens-spent":spent,"calls-free":calls}
        require(e["signals"]==expected and all(orders[i]["observations"][k]==v
                for k,v in expected.items()), "Wrong allocation signal")
    require(journal[-2]["balance"]["held"]==cost(2)+12288 and
            journal[-2]["balance"]["used"]==report["balance"]["used"]-cost(2)-40,
            "Peer released early")
    return dict(orders=sum(e["elapsed"] for e in orders),
                context=sum(e["elapsed"] for e in journal if e["kind"]=="context"),
                first_request=requests[0]["seconds"], feedback=journal[-2]["seconds"],
                proof=journal[-1]["seconds"], held=plans[-1]["signals"]["tokens-held"])


def reconcile_meter(root, case, n, wall, *, tokens=LIMITS.tokens, calls=LIMITS.calls):
    events = rows(root,"meter.jsonl")
    wire = rows(root,"wire.jsonl")
    aborted = case in ("timeout","disconnect")
    require(events[0]["event"]=="open" and
            events[0]["limits"]==dict(vars(LIMITS),tokens=tokens,calls=calls) and len(wire)==n, "Wrong attempt")
    require(all(e["profile"]==PROFILE and e["tools"]==(0 if case=="ddb" else 73)
                for e in wire), "Provider profile drift")
    by_id = {w["id"]:w for w in wire}
    require(len(by_id)==n and sum(e["event"]=="close" for e in events)==1,
            "Duplicate request or missing close")
    totals, counts, held = 0, 0, {}
    states = {}
    closed, previous, elapsed, peak = False, 0, 0, 0
    for i,e in enumerate(events):
        uid, kind = e["id"],e["event"]
        require(i==e["seq"] and previous<=e["seconds"]<=wall, "Journal clock")
        previous = e["seconds"]
        if kind=="close":
            closed = True
        elif kind=="open":
            require(i==0, "Duplicate open")
        else:
            w = by_id[uid]
            states.setdefault(uid,[]).append(kind)
            if kind=="request":
                require(not closed, "Request after close")
                counts += 1
            if kind=="count":
                require(all(w[k]==e[k] for k in ("digest","messages","tools")) and
                        0<=e["cost"]<=e["seconds"], "Wire receipt")
                elapsed += e["cost"]
            if kind=="reserve":
                require(e["prompt"]==w["prompt"] and not closed, "Wrong count")
                held[uid] = w["prompt"]+12288
                peak = max(peak,sum(held.values()))
            if kind=="cancel":
                require(aborted and uid in held, "Wrong cancellation")
                closed = True
            if kind=="settle":
                require(e["prompt"]==w["prompt"] and e["completion"]==40 and
                        e["cancelled"]==aborted and e["finish"]==("tool_calls" if
                        case=="acp" and uid!=wire[-1]["id"] else "stop"), "Wrong usage")
                held.pop(uid)
                totals += w["prompt"]+40
        require(e["calls"]==counts<=calls and e["active"]==len(held)<=4 and not e["unresolved"]
                and e["held"]==sum(held.values()) and e["used"]==totals and
                e["free"]==tokens-totals-sum(held.values())>=0 and e["closed"]==closed
                and e["preparing"]==sum(seq[-1] in ("request","count") for seq in states.values()),
                "Balance drift")
    lifecycle = ["request","count","reserve"]+(["cancel"] if aborted else [])+["settle"]
    require(closed and counts==n and all(v==lifecycle for v in states.values()) and
            set(states)==set(by_id) and not held, "Incomplete receipts")
    balance = dict(calls=n,used=totals,held=0,free=tokens-totals,
                   active=0,preparing=0,unresolved=0,closed=True)
    row = dict(calls=n, prompt=totals-40*n, simulated=40*n, peak_held=peak,
               tokenizer=elapsed, wall=wall)
    return row, balance, by_id


def audit(root, case):
    report = json.loads((root/"result.json").read_bytes())
    n = {"ddb":4,"acp":2,"timeout":1,"disconnect":1}[case]
    aborted = case in ("timeout","disconnect")
    row, balance, by_id = reconcile_meter(root, case, n, report["wall"])
    require(report["case"]==case and report["balance"]==balance, "Wrong attempt or balance")
    if case=="ddb":
        row.update(ddb(root,by_id,report))
    else:
        wire = by_id.values()
        events = rows(root,"meter.jsonl")
        peak = row["peak_held"]
        acp = report["result"]
        require(acp["limits"]==dict(cpu=200000,period=100000,memory=8<<30,swap=0,pids=256)
                and acp["stop"]==(case if aborted else "end_turn")
                and acp["messages"]==[r["messages"] for r in wire], "ACP result")
        if aborted:
            require(acp["at_stop"]["held"]==peak and acp["at_stop"]["active"]==1 and
                    events[4]["seconds"]<=acp["retired"]<=events[-1]["seconds"],
                    "Unproven delayed release")
            row["removed_after_stop"] = acp["retired"] - events[4]["seconds"]
        else:
            require([v["status"] for k,v in acp["events"] if k=="acp-tool"]==
                    ["in_progress","completed"], "Missing tool result")
    return row


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cases = ["ddb","acp","timeout","disconnect"]
    for case in cases:
        parser.add_argument(case,type=Path)
    opt = parser.parse_args()
    print(json.dumps({c:audit(getattr(opt,c),c) for c in cases},indent=2))
