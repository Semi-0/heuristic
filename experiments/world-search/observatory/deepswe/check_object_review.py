"""Bridge recorded OpenSession orders and verify the resulting wire bodies offline."""
from dataclasses import asdict
import json
from pathlib import Path
import sys

from budget_flash import LIMIT, prior
from dialogue import parse
from meter import ObjectLimits, decode_limits, packet, require


def export(path, destination):
    agent = prior.pilot.client("ddb",assembly="structured")
    rows = [r for r in map(json.loads,(path/"events.jsonl").read_text().splitlines()) if r["kind"]=="order"]
    require(len(rows)==5 and [r["decision"]["offer"]["credits"] for r in rows[:4]]==
            [["architect"],[],["architect"],["late"]],"Wrong recording")
    for r in rows[:4]:
        b=r["observations"]
        require(b.pop("output-fixed")==12288,"Wrong original cap")
        b.update({"output-min":256,"output-max":12288,"thinking-min":1,"object-version":1})
    prior.save(destination,dict(library=agent.library,offer=agent.assembly["offer"],
                                initial=agent.initial,orders=rows[:4]))


def verify(path):
    limits=ObjectLimits(**asdict(LIMIT))
    require(decode_limits(asdict(limits))==limits, "Lost format capability")
    requests = json.loads(path.read_text())
    require(set(requests)=={"2","7","9"},"Unexpected model transport")
    for key,body in requests.items():
        require(packet(body,limits)==body,"Wire fields changed")
        if key=="7":
            require(body["response_format"]==dict(type="json_object") and
                    body["thinking_token_budget"]==1024 and body["max_tokens"]==1536,"Wrong review")
        else:
            require("response_format" not in body and "thinking_token_budget" not in body and
                    body["max_tokens"]==12288, "Budget leaked to another grant")
    for owner,body in [(LIMIT,requests["7"]),(limits,dict(requests["7"],response_format={"type":"text"}))]:
        try:
            packet(body,owner)
        except ValueError:
            continue
        raise AssertionError("Unexpected capabilities admitted")
    names = ("yield","signal","revise")
    for item in [{"action":"yield"},{"action":"signal","name":"any-label"},
                 {"action":"revise","source":'(define plan (plan:team (data:vector "left")))'},
                 {"action":"inspect","command":"example"}]:
        for cut in (False,True):
            result=parse({"text":json.dumps(item),"truncated?":cut},names)
            expected=item if not cut and item["action"] in names else {"action":"invalid"}
            require(result==expected,"Format must not replace the review ticket")
    print("PASS JSON only on review, same model and worker limits, owner and receiver checks")


if __name__=="__main__":
    args = list(map(Path,sys.argv[1:]))
    if len(args)==2:
        export(*args)
    else:
        verify(*args)
