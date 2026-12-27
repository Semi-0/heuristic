"""Check the read-only SWE adapter independently of the live archive."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from compare_archive import audit
from request_timing import difference, settings, verified_scores
from score import digest


class Comparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.terminal = self.root / "terminal.json"
        self.terminal.write_text(json.dumps({"a": "complete", "b": "complete"}))
        self.stop = dict(interrupted=False, terminalFile=True)
        self.issues = [
            dict(id=task, eligible=True, repo=task,
                 lain=dict(status="graded", seconds=10, resolved=True, gradeSeconds=7),
                 heuristic=dict(status="complete", seconds=20, resolved=task == "a", gradeSeconds=5))
            for task in ("a", "b")]
        project = patch("score.project", return_value=dict(completion=self.stop, issues=self.issues))
        project.start()
        self.addCleanup(project.stop)

    def test_matched_grades(self):
        summary = audit(self.root)["comparison"]
        self.assertEqual(summary["passed"], {"ddb": 2, "heuristic": 1})
        self.assertEqual(summary["matched"], [dict(pair=1, submitted=2, including_grade=25/17)])
        self.assertIsNone(summary["leave_one_repository_out"][0]["heuristic_over_ddb"])

    def test_interruption_and_terminal_mismatch(self):
        self.stop["interrupted"] = True
        with self.assertRaisesRegex(ValueError, "Incomplete archive"):
            audit(self.root)
        self.stop["interrupted"] = False
        self.terminal.write_text("{}")
        with self.assertRaisesRegex(ValueError, "Terminal"):
            audit(self.root)

    def test_missing_grade(self):
        self.issues[0]["lain"]["resolved"] = None
        with self.assertRaisesRegex(ValueError, "Missing official grade"):
            audit(self.root)

    def test_expired_watchdog_requires_prior_evidence_and_never_implies_success(self):
        source = self.root / "prior.json"
        source.write_text(json.dumps(audit(self.root)))
        token = "b"*32
        (self.root/"wake-task.json").write_text(json.dumps(dict(
            evidence=str(self.root), unit="lain-test-"+token+".service")))
        with patch("score.project",return_value=dict(completion=None,issues=self.issues)), \
                patch("score.reconcile") as reconcile, patch.object(Path,"home",return_value=self.root):
            with self.assertRaisesRegex(ValueError,"Incomplete archive"):
                audit(self.root)
            with self.assertRaisesRegex(ValueError,"Missing watchdog"):
                verified_scores(self.root)
            with self.assertRaisesRegex(ValueError,"Invalid reference"):
                verified_scores(self.root,source,"0"*64)
            scores,watch = verified_scores(self.root,source,digest(source))
            self.assertIsNone(watch)
            self.assertEqual(scores["pairs"][0]["ddb"]["reward"],1)
            self.assertEqual(reconcile.call_count,2)
            self.issues[0]["lain"]["seconds"]+=1
            with self.assertRaisesRegex(ValueError,"differ from reference"):
                verified_scores(self.root,source,digest(source))
            receipt=self.root/".local/state/lain-watchdog/receipts"/(token+".json")
            receipt.parent.mkdir(parents=True)
            receipt.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Outstanding"):
                verified_scores(self.root,source,digest(source))

    def test_disjoint_wall_accounting(self):
        h=dict(submission=20,request_seconds=18,overlap=0,outside=2,over_cap=[dict(seconds=12)])
        d=dict(submission=11,request_seconds=13,overlap=5,outside=3)
        self.assertEqual(difference(h,d),dict(historical_long_calls=12,other_request_difference=-7,
                                              overlap_difference=5,outside_difference=-1))
        with self.assertRaisesRegex(ValueError,"issue clock"):
            difference(h,dict(d,submission=12))

    def test_visible_generation_cap(self):
        body=dict(model="local",temperature=1.0,
                  chat_template_kwargs=dict(enable_thinking=True,reasoning_effort="xhigh"))
        self.assertEqual(settings(body,None),"local")
        self.assertEqual(settings(dict(body,max_tokens=12288),12288),"local")
        for changed in (body,dict(body,max_tokens=4096),
                        dict(body,max_tokens=12288,max_completion_tokens=12000)):
            with self.assertRaisesRegex(ValueError,"settings"):
                settings(changed,12288)
