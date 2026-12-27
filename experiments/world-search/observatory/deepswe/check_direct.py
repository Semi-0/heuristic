"""Hold a direct command receipt until the planner signals. No HTTP transport."""
from dataclasses import asdict
import json
import os
from pathlib import Path
import queue
import sys
import time
from unittest.mock import patch

from audit_concurrent_feedback import clients
from check_overlap import bridge
from choose_opening import ARM, CASE, LIMIT, choice, goal, pilot, q, require, save, worker


PROFILE = "watched"


def recorded(root):
    row, = clients(root/"live"/ARM, "response").values()
    reply = row["response"]
    require(reply["finish-reason"] == "stop" and not reply["truncated?"] and
            json.loads(reply["text"]) == dict(action="start", workers={"late":"coral"}),
            "Expected the original direct opening")
    return dict(text=reply["text"])


def scripts(i, arm, answer):
    return dict(architect=[answer, q.action("signal", name="hint-late")],
                late=[q.action("submit")])


def settings(agent):
    return dict(pilot.settings(agent, output=LIMIT.output), limits=asdict(LIMIT))


def run(prior, target):
    worker.check()
    answer = recorded(prior)
    agent = pilot.client("ddb", assembly=PROFILE)
    target.mkdir(mode=0o700)
    save(target/"settings.json", settings(agent))
    hold = {}

    class Log(q.control.Record):
        def event(self, role, kind, **fields):
            key = super().event(role, kind, **fields)
            if role == "late" and kind == "launched":
                hold["until"] = time.monotonic()+120
            if role == "architect" and kind == "signal" and fields["name"] == "hint-late":
                hold.clear()
            return key

    class Delivery(q.Deferred):
        # The command already committed in its private fixture checkout.
        # Withhold only the result. The ordinary poll and clock stay live.
        def receive(self, timeout):
            if hold and set(self.jobs) == {"late"} and time.monotonic() < hold["until"]:
                time.sleep(timeout)
                raise queue.Empty
            return super().receive(timeout)

    with patch.object(q.control, "fixture_bridge", bridge), patch.object(q, "Deferred", Delivery):
        result = q.solve(target, q.dry_meter(LIMIT), time.time()+300, CASE, PROFILE,
                         answer=answer, delay=0, participants=scripts, goal=goal, choice=choice,
                         record=Log, reporter=None, transport="agenda_transport.clj", agent=agent)
    save(target/"result.json", result)
    print(result, flush=True)
    require(result["verified"] and result["grants"] == 3 and not hold,
            "Expected planner intervention before receipt")


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:]))
