"""Audit the immutable prompt, allocation and replay evidence without starting a session."""
import argparse
import gzip
import json
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def read(path):
    with gzip.open(path) as src:
        return json.load(src)


def verify(path, parallel):
    adaptive = path.name == "adaptive"
    events = rows(path/"events.jsonl")
    ledger = rows(path/"leases.jsonl")
    file, = path.glob("replay/*/*-context.jsonl")
    replay = rows(file)
    raw = file.read_text()
    html = (file.parent/"replay.html").read_text()
    exports = json.loads(html.split('id="data">', 1)[1].split("</script>", 1)[0])
    require(exports == [dict(name=file.name, events=replay)], "Replay drift")
    require(not any(t in raw for t in ("signed", "writer", "private", "rule1", "release",
            "Signature", "Decision", "audit reference", "prioritize", "confirmed", "suspend")),
            "Private information published")
    for record in [ledger, replay]:
        require([e["seq"] for e in record] == list(range(len(record))) and
                record[-1]["action"] == "verified" and record[-1]["premise-count"] == 2,
                "Invalid or incomplete trace")
    require(events[-1]["kind"] == "verified" and events[-1]["proof"]["premise-count"] == 2
            and ledger[-1]["sealed"] and ledger[-1]["idle"] == 4 and ledger[-1]["remaining"] == 0
            and not ledger[-1]["busy"] and not ledger[-1]["draining"], "Missing final proof")
    require(all(a["seconds"] <= b["seconds"] for a,b in zip(events,events[1:])), "Reversed clock")
    def select(kind):
        return [e for e in events if e["kind"] == kind]
    failure, = select("backjump")
    require(failure["previous"] != failure["ticket"], "No repair ticket")
    issued = [r for e in ledger for r in e["issued"]]
    require(len(issued) == 6 and sorted(issued) == sorted(e["receipt"] for e in ledger
            if e["action"] == "accepted"), "Unsettled grants")
    labels = {"writer":"W1", "peer":"W2"}
    requests = select("model_request")
    require(len({e["id"] for e in requests}) == 6 and
            all(e["role"] == e["lease"][1] for e in requests) and
            sorted([[e["lease"][0],labels[e["role"]]] for e in requests]) == sorted(issued),
            "Wrong grant owner")
    choices = select("context")
    public = [e for e in replay if e["action"] == "compose"]
    names = {e["receipt"]["id"]:f"E{i+1}" for i,e in enumerate(select("archive"))}
    responses = {e["request"]:e for e in select("receipt")}
    wires = {e["requestId"]:e for e in map(read,(path/"model-traces").glob("*/*.request.json.gz"))}
    answers = {e["requestId"]:e for e in map(read,(path/"model-traces").glob("*/*.response.json.gz"))}
    require(len(list((path/"model-traces").glob("*/*.gz"))) == 12 and
            len(wires) == len(answers) == len(responses) == len(select("receipt")) == 6,
            "Missing provider records")
    prompts, calls = [], []
    for req, choice, disclosed in zip(requests, choices, public, strict=True):
        uid = req["id"]
        private, packet = choice["projection"], disclosed["packet"]
        body, answer = wires[uid]["request"], answers[uid]["response"]
        require(uid == choice["request"] and wires[uid]["call"] == answers[uid]["call"]
                and wires[uid]["atMs"] <= answers[uid]["atMs"]
                and body["temperature"] == 1 and body["model"] == "qwen3.8-flash-next"
                and body["max_tokens"] == packet["reserve"] == 8192
                and body["chat_template_kwargs"] == dict(enable_thinking=True, reasoning_effort="xhigh")
                and answer["usage"]["completion_tokens"] == 1 and answer["finish-reason"] == "stop"
                and answer["text"] == responses[uid]["text"], "Unmatched request or settings")
        require(private["status"] == packet["status"] == "ready" and packet["limit"] == 9000
                and private["tokens"] == packet["tokens"] <= 808
                and packet["ids"] == [names[x] for x in private["ids"]]
                and disclosed["version"] == private["version"]
                and disclosed["author"] == responses[uid]["author"], "Projection drift")
        text = str(body["messages"])
        require(("Peer-only" in text) == (req["role"] == "peer") and "Late independent" not in text
                and ("Revise your evidence ranking" in text) == disclosed["author"], "Audience drift")
        prompts.append(packet["tokens"])
        calls.append((body,answer["text"]))
    trials = [e for e in replay if e["action"] == "trial"]
    require([e["status"] for e in trials] == (["validate","retain","restore"] if adaptive else []),
            "Wrong progression")
    require([p["author"] for p in public] == [False,adaptive,False,False,False,False],
            "Unexpected revision cost")
    if adaptive:
        require([e["version"] for e in public] == [0,0,0,1,1,2] and
                [e["phase"] for e in trials] == ["train","test","inspect"] and
                trials[-1]["ancestor"] == 0 and trials[-1]["parent"] == 1, "Missing source history")
        for t, target in zip(trials, ("rule1","rule2","failed"), strict=True):
            token = names[target]
            require(t["targets"] == [token] and token not in t["incumbent"]["ids"]
                    and t["candidate"]["ids"] == [names["signed"],names["index"],token]
                    and all(t[k]["status"] == "ready" and t[k]["tokens"] <= 808
                            for k in ("incumbent","candidate")), "Unproven improvement")
        require(all("Decision "+word in str(calls[i][0]["messages"]) and calls[i][1] == word
                    for i,word in [(3,"inspect"),(4,"rebuild"),(5,"suspend")]),
                "Missed evidence in delivered packet")
    else:
        require([x[1] for x in calls] == ["publish","publish","confirmed","publish","publish","suspend"],
                "Unexpected fixed replies")
    peer = responses[requests[2]["id"]]
    require(peer["role"] == "peer" and peer["text"] == "confirmed", "Missing independent result")
    prepared = select("preparing")
    if parallel:
        mark, = prepared
        require(mark["request"] == requests[3]["id"] and
                mark["seconds"] < peer["seconds"] < choices[3]["seconds"] and
                public[3]["background"] and "late" in names, "Peer waited for projection")
    else:
        require(not prepared and peer["seconds"] >= choices[3]["seconds"], "Unexpected interleave")
    total = lambda kind: sum(e["elapsed"] for e in select(kind))
    return dict(verified=events[-1]["seconds"], runtime=select("runtime")[0]["elapsed"],
                orders=total("order"), dispatch=total("context"), prompt=sum(prompts),
                calls=len(calls), author=sum(e["author"] for e in public),
                trials=[t["elapsed-ns"]/1e9 for t in trials], last_grant=choices[-1]["elapsed"],
                peer_queue=peer["queue_ns"]/1e9,
                peer_lead=choices[3]["seconds"]-peer["seconds"]), calls


def audit(paths):
    require(len({p.resolve() for p in paths}) == 3, "Repeat study directory")
    evidence, reference = {}, {}
    for mode, directory in zip(["serial","parallel","reuse"], paths, strict=True):
        arms = {}
        for role in ["adaptive","fixed"]:
            stats, packets = verify(directory/role, mode != "serial")
            if role == "adaptive":
                logs = rows(next((directory/role).glob("replay/*/*-context.jsonl")))
                recovery, = [e for e in logs if e.get("status") == "restore"]
                require((recovery["worker-ns"] == 0) == (mode == "reuse") and
                        ("worker-ns" in recovery["incumbent"]) == (mode == "reuse"),
                        "Unexpected restoration path")
            require(reference.setdefault(role, packets) == packets, "Model input or answer changed")
            arms[role] = stats
        evidence[mode] = arms
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs=3)
    print(json.dumps(audit(parser.parse_args().paths), indent=2))
