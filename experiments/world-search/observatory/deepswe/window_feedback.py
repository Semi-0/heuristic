"""Offline precedence check with a recorded review. Cannot contact a provider."""
import argparse
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import time

from audit_meter import read
from dialogue import action_body, unique
from pending_feedback import CASE, DELAY, LIMIT, goal, options, q, require, save, script, worker

ARM = "window"
SOURCE = Path(__file__).with_suffix(".lain").read_text()
DIGEST = "270635716793d7b3d4777c823e1d0a99d01e679d2ebc6bb1abd56b2181ff3ef0"
TIMES = {"early":0, "late":24000}


def response(archive):
    path = archive/"recovery"
    raw, = [read(p) for p in path.glob("traces/*/*.response.json.gz")]
    response = raw["response"]
    reply = json.loads(action_body(response,True)[0]["text"],object_pairs_hook=unique)
    with (path/"events.jsonl").open() as f:
        event, = [e for e in map(json.loads,f) if e["kind"] == "retired" and e["role"] == "architect"]
    require(event["request"] == raw["requestId"] and not response["truncated?"] and
            set(reply) == {"action","source"} and reply["action"] == "revise" and
            sha256(reply["source"].encode()).hexdigest() == DIGEST, "Expected the archived reply")
    return reply


def participants(i,arm,answer,*,ms):
    result = script(i,arm,dict(q.action(answer["action"],source=answer["source"]),delay_ms=ms))
    result["architect"][0] = q.action("start",workers={"left":"rest","right":options(i)["right"]},
                                      source=SOURCE)
    return result


def replay(root, archive):
    worker.check()
    answer = response(archive)
    agent = q.control.client("ddb",assembly=ARM)
    require(len(agent.library.encode("utf-16-le")) <= 65536,"Library exceeds evaluator capacity")
    root.mkdir(mode=0o700)
    for name,ms in TIMES.items():
        path = root/name
        path.mkdir(mode=0o700)
        record = q.solve(path,q.dry_meter(LIMIT),time.time()+180,CASE,ARM,delay=DELAY,
                         goal=goal,answer=answer,choice=worker.choice,agent=agent,
                         participants=partial(participants,ms=ms))
        save(path/"result.json",record)
        print(name,record,flush=True)
        require(record["verified"],"Expected verified patch")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    replay(args.out.resolve(),args.archive.resolve())
