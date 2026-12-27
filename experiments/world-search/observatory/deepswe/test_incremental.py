"""Lightweight tests for the incremental portfolio and its receipt checker."""
import json
import unittest

from audit_incremental import continuations
from incremental_control import OPEN, RACE, REUSE, responses
from pilot import client, settings
from task_adapter import DDB


class IncrementalTest(unittest.TestCase):
    def test_isolated_profile(self):
        agent=client("ddb",assembly="incremental")
        self.assertEqual(vars(agent),vars(DDB(**json.loads(json.dumps(vars(agent))))))
        base=settings(assembly="experiment")
        changed=settings(agent)
        self.assertEqual({k for k in base if base[k]!=changed[k]},{"assembly","policy"})
        self.assertEqual(base["assembly"]["program"],changed["assembly"]["program"])
        self.assertEqual(vars(client("autolith",assembly="incremental")),vars(client("autolith")))
        self.assertNotIn("plan:race",client("ddb",assembly="experiment").library)
        self.assertIn("only when listed",agent.author)
        self.assertIn(OPEN.splitlines()[0],agent.author)
        self.assertIn("(define plan:race",agent.library)

    def test_fixed_responses(self):
        script=responses()
        self.assertEqual(script["architect"],[dict(text=OPEN)])
        self.assertEqual(script["tool"],script["late"])
        self.assertEqual(json.loads(script["left"][1]["text"]),dict(action="revise",source=RACE))
        self.assertEqual(json.loads(script["late"][1]["text"]),dict(action="revise",source=REUSE))
        self.assertEqual(responses(hold=True),dict(script,tool=[dict(script["tool"][0],wait="verified")]))

    def test_no_withdrawal_without_a_pass(self):
        prefix=[dict(kind="opening",role="goal",pending=[["west","w"],["east","e"]]),
                dict(kind="effect",role="west",ticket="w",instruction=dict(op="shell")),
                dict(kind="effect",role="east",ticket="e",instruction=dict(op="check"))]
        check=dict(kind="receipt",role="east",ticket="e",op="check",value=True,
                   pending=[],steps=[dict(step=8)])
        stop=dict(kind="withdraw",role="west",op="shell",ticket="w")
        continuations(prefix+[check,stop])
        for tail in ([check],[dict(check,value=False),stop],[check,dict(stop,op="arrival")]):
            with self.assertRaises(ValueError):
                continuations(prefix+tail)
