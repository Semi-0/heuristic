"""No Docker, network, reference material or provider required."""
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from audit_grader import grade, verdict
from check_grader import TEST_FILES, payload, reports


class GraderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/"reports").mkdir()
        self.config = dict(grade=dict(format="ctrf", node_id="suite.name",
                                      reports=["/logs/verifier/native.json"]),
                           p2p_node_ids=["s.a"], f2p_node_ids=["s.b"])
        self.native = [
            dict(name="a", suite="s", status="passed"),
            dict(name="b", suite=["s"], status="passed"),
            dict(name="b", suite="s", status="failed")]
        self.normalized = [dict(name="[p2p] s.a", status="passed"),
                           dict(name="[f2p] s.b", status="failed")]
        self.reward = dict(reward=0, p2p=1, f2p=0, p2p_passed=1, p2p_total=1,
                           f2p_passed=0, f2p_total=1, partial=0.5)
        self.summary = dict(tests=2, passed=1, failed=1, skipped=0, pending=0, other=0)

    def evaluate(self):
        data = {"reward.json":self.reward,
                "reports/native.json":dict(results=dict(tests=self.native)),
                "ctrf.json":dict(results=dict(tests=self.normalized, summary=self.summary))}
        for name, value in data.items():
            (self.root/name).write_text(json.dumps(value))
        return grade(self.config, self.root)

    def test_duplicates_use_worst_outcome(self):
        self.assertEqual(self.evaluate()["missing"], dict(f2p=0, p2p=0))
        self.native.reverse()
        self.assertEqual(self.evaluate()["reward"], 0)

    def test_missing_is_distinct_from_observed_failure(self):
        self.native = self.native[:1]
        base = self.evaluate()
        self.assertEqual(base["missing"], dict(f2p=1, p2p=0))
        self.assertEqual(verdict(base, dict(base, reward=1)), "incomplete-report")

    def test_aggregate_cannot_override_reports(self):
        self.reward["reward"] = 1
        with self.assertRaisesRegex(ValueError, "aggregate"):
            self.evaluate()
        self.reward.update(reward=0, partial=0)
        with self.assertRaisesRegex(ValueError, "aggregate"):
            self.evaluate()

    def test_renamed_dropped_duplicate_or_changed_test(self):
        for row in [dict(name="unknown", status="failed"), self.normalized[0],
                    dict(name="[f2p] s.b", status="passed"), None]:
            self.normalized = [self.normalized[0]] + ([row] if row else [])
            with self.assertRaisesRegex(ValueError, "CTRF cases"):
                self.evaluate()

    def test_native_contradiction(self):
        self.native.pop()
        with self.assertRaisesRegex(ValueError, "CTRF cases"):
            self.evaluate()

    def test_nonapplying_patch_rejected(self):
        self.reward.update(apply_failed=1)
        with self.assertRaisesRegex(ValueError, "applied"):
            self.evaluate()

    def test_junit(self):
        self.config["grade"].update(format="junit", reports=["/logs/verifier/actual.xml"])
        (self.root/"reports/actual.xml").write_text(
            '<testsuite><testcase classname="s" name="a"/><testcase classname="s" name="b">'
            '<error/></testcase></testsuite>')
        self.assertEqual(self.evaluate()["missing"]["f2p"], 0)

    def test_only_verifier_files_and_committed_bytes(self):
        data = payload({k:b"file" for k in TEST_FILES + ("other",)}, b"patch")
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            self.assertEqual(archive.getnames(), ["tests/"+k for k in TEST_FILES]+["logs/artifacts/model.patch"])
            self.assertEqual(archive.extractfile("logs/artifacts/model.patch").read(), b"patch")

    def test_no_path_traversal_or_links(self):
        response = io.BytesIO()
        with tarfile.open(fileobj=response, mode="w") as archive:
            for name in ("./reports/a.json", "../escape", "./reports/../escape", "/escape"):
                archive.addfile(tarfile.TarInfo(name))
            link = tarfile.TarInfo("link")
            link.type, link.linkname = tarfile.SYMTYPE, "../escape"
            archive.addfile(link)
        reports(self.root/"reports", response.getvalue())
        self.assertTrue((self.root/"reports/reports/a.json").is_file())
        self.assertFalse(any(self.root.rglob("escape")))
        self.assertFalse(any(self.root.rglob("link")))
