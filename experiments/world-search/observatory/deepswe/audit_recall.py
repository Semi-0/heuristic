"""Audit all ten decisions, including abstentions. No live model or evaluator."""
import argparse
import json
from pathlib import Path
from statistics import mean, median
from audit_meter import packet, read, rows
from audit_provider import check_supply, leg, load, require
from dialogue import parse
from journal_tree import History
from recall_control import BUDGET, GOAL, SOURCE


def check(path, messages, result, recall, expected):
    history = History(path)
    events = list(history.events.values())
    def one(kind):
        row, = [e for e in events if e["kind"]==kind]
        return row
    sent, = (path/"model-traces").glob("*/*.request.json.gz")
    got = read(sent.with_name(sent.name.replace(".request.",".response.")))
    sent = read(sent)
    item, = messages
    request, context, reply = one("model_request"),one("context"),one("model_reply")
    require(request["id"]==context["request"]==reply["request"]==result["request"]
            ==sent["requestId"]==got["requestId"] and packet(sent["request"], BUDGET)==item["body"]
            and got["response"]["text"]==item["text"]==reply["text"]
            and got["response"]["usage"]==item["usage"]==reply["usage"]==result["usage"]
            and reply["finish"]==item["finish"] and not item["tool"], "Trace mismatch")
    leases = rows(path, "leases.jsonl")
    require([e["action"] for e in leases]==["open","observed","scheduled","accepted"]
            and leases[2]["issued"]==[leases[3]["receipt"]]
            and leases[3]["idle"]==4 and not leases[3]["draining"], "Unsettled grant")
    order = one("order")
    decision = order["decision"]
    program = SOURCE.replace("REFS", '"turn-1"' if recall else "")
    require(order["source"]==program and decision["alarm"] and decision["wake-ms"]==120000
            and decision["issued"]==[dict(role="right",request=request["lease"])],
            "Unexpected plan or assignment")
    projection = context["projection"]
    ids = projection["ids"]
    require(projection["status"]=="ready" and projection["available"]==2
            and projection["tokens"]==item["usage"]["prompt_tokens"]
            and projection["reserve"]==BUDGET.output and projection["limit"]==BUDGET.output+4300,
            "Inconsistent context")
    _, task, update, *seen = item["body"]["messages"]
    header = json.loads(update["content"])
    require(header["worker"]=="right" and header["policy"]==program and task["content"]==GOAL
            and header["experiment"]["brief"]==decision["brief"], "Wrong task")
    node = history.current["right"]
    require([m["content"] for m in seen]==[history.recall(node,key) for key in ids]
            and expected in history.recall(node,"turn-1") and expected not in history.recall(node,"turn-2")
            and expected not in json.dumps(header), "Wrong handoff or answer exposed")
    decision = parse({"text":item["text"], "truncated?":item["finish"]=="length"}, ["signal"])
    correct = decision==dict(action="signal",name=expected)
    require(result["correct"]==correct and result["ids"]==ids and result["decision"]==decision
            and result["visible"]==("turn-1" in ids) and result["recall"]==recall, "Wrong verdict")
    return dict(correct=correct, ids=ids, action=decision["action"], seconds=reply["seconds"],
                allocation=order["elapsed"], context=context["elapsed"],
                setup=request["seconds"], runtime=one("runtime")["elapsed"])


def audit(root):
    pairs = load(root/"pairs.json")
    require(len(pairs)==len(set(pairs))==5,"Incomplete pairs")
    charges, records, terminal = {}, [], []
    for index, expected in enumerate(pairs):
        for recall in ([False,True] if index%2==0 else [True,False]):
            name = "recall" if recall else "recent"
            folder = root / f"{index+1}-{name}"
            record = leg(folder,"ddb",charges,False,limits=BUDGET,
                         review=lambda *args:check(*args,recall,expected))
            terminal.append(dict(load(folder/"ddb"/"result.json"),pair=index+1))
            records.append(dict(record,pair=index+1,arm=name))
    check_supply(root,charges,owners=10,limits=BUDGET)
    require(load(root/"terminal.json")==terminal,"Changed terminal")
    by_arm = {}
    for name in ("recent","recall"):
        arm = [r for r in records if r["arm"]==name]
        wall = [r["wall"] for r in arm]
        by_arm[name] = dict(correct=sum(r["outcome"]["correct"] for r in arm),
                            visible=sum("turn-1" in r["outcome"]["ids"] for r in arm),
                            mean=mean(wall),median=median(wall),low=min(wall),high=max(wall),
                            outside=mean(r["outsideReservations"] for r in arm),
                            reservations=mean(r["calls"][0]["reservedSeconds"] for r in arm),
                            tokens=sum(r["tokens"] for r in arm))
    return dict(arms=by_arm,records=records)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder),indent=2))
