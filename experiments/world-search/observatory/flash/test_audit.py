"""Audit fault injection uses copies of the loopback fixtures, never live files."""
import copy
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import audit_session as audit
import solve_timing


class Timeline(unittest.TestCase):
    def setUp(self):
        def event(at, kind, role="goal", **fields):
            return dict(seconds=at, kind=kind, role=role, **fields)

        def trace(start, end):
            return dict(request=dict(atMs=1000*(100+start)), response=dict(atMs=1000*(100+end)))

        self.traces = {"a":trace(2,7), "b":trace(3,6), "c":trace(4,8)}
        self.events = [
            event(0,"assignment",start=100),
            event(1,"model_request","construct",id="a"),
            event(2,"model_request","examples",id="b"),
            event(4,"model_request","architect",id="c"),
            event(6,"order",elapsed=1),
            event(6.25,"model_response","examples",request="b"),
            event(6.25,"command","examples"),
            event(7.5,"model_response","construct",request="a"),
            event(8.5,"observation","examples",candidate="p"),
            event(9.5,"order",elapsed=1),
            event(10,"selection"), event(10.5,"closed")]
        self.result = dict(seconds=11, includingGrading=12, ready=False)

    def measure(self):
        return solve_timing.measure(self.events, self.traces, self.result)

    def test_partition_and_intersections(self):
        stats = self.measure()
        self.assertEqual(stats["wall"], dict(setup=1, solverOnly=2, authorOnly=1, authorAndSolver=3,
                         toolsWithoutModel=.5, policyAlone=1, other=1.5, shutdown=.5, finalPublic=.5,
                         afterFreeze=1))
        self.assertEqual(stats["overlap"]["parallelSolvers"],3)
        self.assertEqual(stats["overlap"]["policyWithModel"],1)
        self.assertEqual(stats["overlap"]["toolsWithModel"],1.75)
        self.assertEqual(stats["transportToDriver"]["maximum"],.5)

    def test_censor_only_at_selection(self):
        del self.traces["c"]["response"]
        stats = self.measure()
        self.assertEqual(stats["openTraces"],1)
        self.assertEqual(stats["wall"]["authorOnly"],3)
        self.assertEqual(stats["overlap"]["policyWithModel"],2)
        self.traces["c"]["failure"] = dict(atMs=110700)
        self.assertEqual(self.measure()["wall"],stats["wall"])
        del self.traces["c"]
        self.assertEqual(self.measure()["missingRequests"],1)

    def test_reject_inconsistent_completion(self):
        self.traces["b"]["response"]["atMs"] = 109000
        with self.assertRaisesRegex(ValueError, "before its transport"):
            self.measure()

    def test_handoff_with_one_extra_turn(self):
        passed = "All four public groups passed. Reply with the single word ready to submit."
        def event(t,kind,**k):
            return dict(seconds=t,kind=kind,role="construct",**k)
        history = [event(0,"observation",candidate="p"),event(1,"policy",decision={"effect":"verified"}),
                   event(1,"feedback",text=passed),event(2,"model_request",id="a"),
                   event(7,"model_response",request="a"),event(7,"command"),
                   event(8,"observation",candidate="p",changed=False),event(9,"model_request",id="b"),
                   event(10,"model_response",request="b"),event(10,"ready",candidate="p")]
        self.traces["a"]["request"]["request"] = dict(messages=[dict(role="user",content=passed)])
        self.traces["b"] = dict(request=dict(atMs=109000,request=dict(messages=[])),
                                response=dict(atMs=110000))
        result = dict(ready=True,seconds=11,winner="construct",candidate="p")
        h = solve_timing.handoff(history,self.traces,result)
        self.assertTrue(h["passFeedbackInNextPrompt"])
        self.assertEqual((h["extraCalls"],h["extraCommands"],h["extraEdits"]),(1,1,0))
        self.assertEqual((h["firstDispatch"],h["extraTransport"],h["submitTransport"],
                          h["outsideTransport"],h["submitToFreeze"],h["total"]), (1,5,1,2,1,10))
        peer = [dict(event(0,"observation",candidate="other"),role="peer"),
                dict(event(.5,"policy",decision={"effect":"verified"}),role="peer")]
        h = solve_timing.handoff([history[0],*peer,*history[1:]],self.traces,result)
        self.assertFalse(h["firstBytesWon"])
        self.assertFalse(h["firstRoleWon"])
        self.assertTrue(h["winnerFirstBytesWon"])
        self.assertEqual(h["firstToSelected"],.5)


class Context(unittest.TestCase):
    def test_exact_delivery_after_removal(self):
        prefix = [dict(role="system", content="system"), dict(role="user", content="task")]
        chat = audit.Conversation()
        chat.sent(prefix, "system")
        chat.append("assistant", "a" * 55000)
        chat.append("user", "b" * 55000)
        chat.append("assistant", "inspect")
        chat.append("user", "new evidence")
        chat.trim()
        with self.assertRaisesRegex(ValueError, "Context differs"):
            chat.sent(prefix, "system")
        chat.sent(prefix + [dict(role="assistant",content="inspect"),
                            dict(role="user",content="new evidence")], "system")
        self.assertEqual((chat.feedback, chat.seen, chat.trimmed), (2,1,1))

    def test_match_deliveries_only(self):
        rows = [dict(block="one", delivered=True, seconds=4), dict(block="two", delivered=True, seconds=5)]
        old = [dict(block="two", delivered=False, seconds=1), dict(block="one", delivered=True, seconds=8)]
        comparison = audit.compare(rows, old)
        self.assertEqual(comparison["ratios"], {"one":2})
        self.assertEqual((comparison["delivered"], comparison["baselineDelivered"]), (2,1))
        with self.assertRaises(ValueError):
            audit.compare(rows, old[:1])
        with self.assertRaises(ValueError):
            audit.compare(rows, [old[0], old[0]])


@unittest.skipUnless(os.environ.get("FLASH_FIXTURE"), "Set FLASH_FIXTURE to test_port's interchange directory")
class Interchange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["FLASH_FIXTURE"])
        cls.path = cls.root/"1-aplenty-authored"
        cls.traces = audit.read_traces(cls.root)
        cls.events = audit.rows(cls.path/"events.jsonl")
        cls.ledger = audit.rows(cls.path/"leases.jsonl")
        cls.program = (audit.a.HERE/"authored.lain").read_text()

    def attempt(self, *, ev=None, ledger=None, traces=None):
        def read(path):
            if path.name == "events.jsonl":
                return self.events if ev is None else ev
            return self.ledger if ledger is None else ledger
        with patch.object(audit, "rows", read):
            return audit.audit_assignment(self.path, self.events[0]["task"], traces or self.traces,
                                           set(), self.program, 24, fixture=True)

    def test_three_policies(self):
        arms = audit.audit_fixture(self.root)["reports"]
        self.assertTrue(all(r["delivered"] for r in arms.values()))
        self.assertGreater(arms["authored"]["counts"]["authoredGrants"], 0)
        self.assertEqual(arms["authored"]["counts"]["solverTeamChanges"], 1)
        self.assertEqual(arms["authored"]["counts"]["newSolverGrants"], 2)
        self.assertEqual([arms[k]["counts"]["authoredGrants"] for k in ("pair","expand")], [0,0])

    def test_dropped_feedback(self):
        traces = copy.deepcopy(self.traces)
        mid = next(e["id"] for e in self.events if e["kind"]=="model_request" and e["role"]=="architect")
        traces[mid]["request"]["request"]["messages"].pop()
        with self.assertRaisesRegex(ValueError, "Context differs"):
            self.attempt(traces=traces)

    def test_changed_author(self):
        ev = copy.deepcopy(self.events)
        order = next(e for e in ev if e["kind"]=="order" and e["role"]=="architect")
        order["source"] = self.program
        with self.assertRaisesRegex(ValueError, "Revision differs"):
            self.attempt(ev=ev)

    def test_repeated_grant(self):
        ev = copy.deepcopy(self.events)
        a,b = [e for e in ev if e["kind"]=="model_request" and e["role"]=="construct"][:2]
        b["lease"] = a["lease"]
        with self.assertRaisesRegex(ValueError, "Unlicensed"):
            self.attempt(ev=ev)

    def test_forged_receipt(self):
        ledger = copy.deepcopy(self.ledger)
        row = next(e for e in ledger if e["action"]=="accepted")
        row["action"] = "retired"
        with self.assertRaisesRegex(ValueError, "Receipt does not match"):
            self.attempt(ledger=ledger)

    def test_altered_check(self):
        ev = copy.deepcopy(self.events)
        row = next(e for e in ev if e["kind"]=="receipt" and e["outcome"]["ok"])
        row["outcome"]["ok"] = False
        with self.assertRaisesRegex(ValueError, "Inadequate"):
            self.attempt(ev=ev)

    def test_receipt_replayed_without_new_check(self):
        ev = copy.deepcopy(self.events)
        i = next(i for i,e in enumerate(ev) if e["kind"]=="receipt")
        ev.insert(i+1, dict(ev[i], id="duplicate", after=ev[i]["id"]))
        with self.assertRaisesRegex(ValueError, "Unrequested check"):
            self.attempt(ev=ev)

    def test_public_totals_reconciled_with_frozen_files(self):
        ev = copy.deepcopy(self.events)
        for e in ev:
            if e["kind"]=="receipt" and e["outcome"]["ok"]:
                e["outcome"].update(passed=2, total=2)
        with self.assertRaisesRegex(ValueError, "Selected receipts differ"):
            self.attempt(ev=ev)


if __name__ == "__main__":
    unittest.main()
