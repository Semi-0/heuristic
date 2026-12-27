"""Read-only reconciliation of synthetic controls. Never start a container or a client."""
import argparse
from datetime import datetime
import gzip
import json
from pathlib import Path

from controls import audit
from fixture import PROMPT, SHELL

HERE = Path(__file__).parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def seconds(clock):
    return (datetime.fromisoformat(clock["finished_at"]) -
            datetime.fromisoformat(clock["started_at"])).total_seconds()


def read_log(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def check_ddb(root):
    private = root/"private-ddb"
    events = read_log(private/"events.jsonl")
    ledger = read_log(private/"leases.jsonl")
    require([e["seq"] for e in ledger] == list(range(len(ledger))) and
            ledger[-1]["action"] == "verified" and ledger[-1]["idle"] == 4, "Missing final lease")
    orders = [e for e in events if e["kind"] == "order"]
    requests = [e for e in events if e["kind"] == "model_request"]
    require([e["decision"]["status"] for e in orders] ==
            ["scheduled", "invalid", "scheduled", "scheduled", "scheduled"], "Revision sequence")
    require([e["decision"]["remaining"] for e in orders] == [3, 3, 2, 1, 0], "Call accounting")
    roles = ["architect", "architect", "writer", "writer"]
    require([e["role"] for e in requests] == roles and
            [e["lease"] for e in requests] == [v["request"] for o in orders
                                               for v in o["decision"].get("issued", [])], "Grants")
    leases = [[e["lease"][0], {"architect":"W1", "writer":"W2"}[e["role"]]] for e in requests]
    require([r for e in ledger for r in e["issued"]] == leases and
            [e["receipt"] for e in ledger if e["action"] == "accepted"] == leases, "Lease receipts")
    require(events[-1]["proof"]["premise-count"] == 2, "Public handoff witness")
    calls = {}
    files = list((private/"model-traces").glob("*/*.gz"))
    require(len(files) == 8, "Unexpected number of trace records")
    for path in files:
        with gzip.open(path) as stream:
            trace = json.load(stream)
        kind = path.name.split(".")[1]
        entry = calls.setdefault(trace["requestId"], {})
        require(kind in ("request", "response") and kind not in entry, "Malformed trace")
        entry[kind] = trace[kind]
    require(len(calls) == 4 and set(calls) == {e["id"] for e in requests}, "Trace join")
    traces = [calls[e["id"]] for e in requests]
    for trace in traces:
        req, resp = trace["request"], trace["response"]
        require(req["max_tokens"] == 8192 and req["temperature"] == 1 and
                req["chat_template_kwargs"] == dict(enable_thinking=True, reasoning_effort="xhigh")
                and resp["finish-reason"] == "stop" and resp["http-status"] == 200 and
                not resp["truncated?"], "Transport receipt")
    source = (HERE/"author.lain").read_text()
    for i, trace in enumerate(traces[:2]):
        messages = trace["request"]["messages"]
        brief = json.loads(messages[-1]["content"])
        require(brief["active"] == source and messages[1]["content"] == PROMPT and
                "replaces the active policy" in messages[0]["content"] and
                brief["board"]["remaining"] == 3-i and brief["board"]["rejected"] == i and
                brief["board"]["revisions"] == 0, "Author feedback")
        require(orders[1+2*i]["source"] == trace["response"]["text"], "Wrong revision source")
    require(brief["validation-error"] == orders[1]["decision"]["error"] and
            "unchanged" in brief["diagnostic"], "Rejection lost")
    require(orders[3]["source"] == (HERE/"writer.lain").read_text(), "Unexpected policy")
    require(json.loads(traces[2]["response"]["text"]) == dict(command=SHELL) and
            "PATCH_RECORDED" in traces[3]["request"]["messages"][-1]["content"] and
            traces[3]["response"]["text"] == "submitted", "Worker feedback")
    return dict(roles=roles, first_request=requests[0]["seconds"],
                order_seconds=sum(r["elapsed"] for r in orders), verified=events[-1]["seconds"])


def check(patches, autolith, ddb):
    rows = {}
    checksums = set()
    for case, root in (("good", patches), ("bad", patches), ("dirty", patches),
                       ("autolith", autolith), ("ddb", ddb)):
        folder = root/(root.name+"-"+case)
        report = audit(folder)
        stored = json.loads((root/(case+".json")).read_text())
        result = json.loads((folder/"result.json").read_text())
        require(report["case"] == case and dict(stored,wall=None) == report, "Changed report")
        checksums.add(result["task_checksum"])
        wall = stored["wall"]
        rows[case] = dict(passed=report["passed"], bytes=report["bytes"], digest=report["digest"],
                          wall=wall, harbor=seconds(result), agent=seconds(result["agent_execution"]),
                          setup=seconds(result["environment_setup"])+seconds(result["agent_setup"]),
                          verifier=seconds(result["verifier"]))
        if case == "autolith":
            require(any(k == "acp-tool" and v["status"] == "completed" for k,v in report["acp"]) and
                    any(k == "acp-end" and v["method"] == "session/prompt" and v["stop"] == "end_turn"
                        for k,v in report["acp"]), "Missing ACP handoff")
    require(len(checksums) == 1 and
            len({rows[k]["digest"] for k in ("good","autolith","ddb")}) == 1, "Unmatched controls")
    return dict(task=checksums.pop(), cases=rows, revision=check_ddb(ddb))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for case in ("patches", "autolith", "ddb"):
        parser.add_argument(case, type=Path)
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
