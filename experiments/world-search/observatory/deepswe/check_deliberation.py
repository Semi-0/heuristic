"""Check owner-authorized bounds and export the previous direct watch for replay."""
from dataclasses import asdict
import json
from pathlib import Path
import sys
import unittest

from meter import Limits, Meter, ReasoningLimits, TurnLimits, decode_limits, packet
from test_meter import request
from question_flash import LIMIT, pilot, require, save

BUDGET = ReasoningLimits(**asdict(LIMIT),minimum_output=256)
PROFILE = "deliberation"


class Grants(unittest.TestCase):
    def test_owner_boundaries(self):
        for lim in (LIMIT, TurnLimits(**asdict(LIMIT)), BUDGET):
            self.assertEqual(decode_limits(asdict(lim)),lim)
            state = type("Reader",(),dict(limits=lim,status=lambda _:dict(
                active=0,held=0,used=0,free=lim.tokens,calls=0,closed=False)))()
            board = Meter.observe(state,{"thinking-min":31})
            self.assertEqual(board.get("thinking-min"),1 if lim==BUDGET else None)
            self.assertNotIn("thinking_token_budget",packet(request(),lim))
            for invalid in [True,None,0,1.1,12288,12289,"8"]:
                with self.assertRaises(ValueError):
                    packet(dict(request(),thinking_token_budget=invalid),lim)
            body = dict(request(),thinking_token_budget=1024)
            if lim==BUDGET:
                self.assertEqual(packet(body,lim)["thinking_token_budget"],1024)
                with self.assertRaises(ValueError):
                    packet(dict(body,max_tokens=1024),lim)
            else:
                with self.assertRaises(ValueError):
                    packet(body,lim)


def export(prior, target):
    agent = pilot.client("ddb",assembly=PROFILE)
    old = pilot.client("ddb",assembly="resampled")
    require(agent.initial==old.initial and agent.assembly["program"]==old.assembly["program"],
            "Unexpected change to the starting policy or agents")
    cases = []
    for row in map(json.loads,(prior/"events.jsonl").read_text().splitlines()):
        if row["kind"]!="order":
            continue
        d = row["decision"]
        b = d["observations"]
        require(d["status"]=="scheduled" and b.pop("output-fixed")==BUDGET.output,
                "Unexpected recorded schedule")
        b.update({"output-min":BUDGET.minimum_output,"output-max":BUDGET.output,
                  "thinking-min":BUDGET.minimum_thinking})
        expected={k:d[k] for k in ("offer","brief","alarm","from-sample","await-idle",
                                   "resample","agenda","outputs","restart","rescue") if k in d}
        if d.get("brief",{}).get("question"):
            require(d["offer"]["credits"]==["architect"],"Unexpected review")
            expected["outputs"]=[dict(role="architect",tokens=1536,thinking=1024)]
        cases.append(dict(board=b,source=agent.initial if not cases else None,expect=expected))
    require(len(cases)==5 and sum("outputs" in c["expect"] for c in cases)==1,
            "Expected one previous question")
    save(target,dict(library=agent.library,offer=agent.assembly["offer"],cases=cases))


if __name__=="__main__":
    export(Path(sys.argv[1]),Path(sys.argv[2]))
