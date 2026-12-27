"""Synthetic tool streams. Never start a container or a solver."""
import json
import subprocess
from types import SimpleNamespace
import unittest

from audit_tools import outcome
from tool_matrix import PROBES, script


class ToolResults(unittest.TestCase):
    def test_project_compiler_only_changes_the_local_override(self):
        task = SimpleNamespace(name="ytt-fixture",base="0"*40)
        default = script(task)
        project = script(task,project_go=True)
        self.assertIn("GOPROXY=off",project)
        self.assertNotIn("GOTOOLCHAIN=",project)
        self.assertEqual(default.replace("GOTOOLCHAIN=local ",""),project)
        with self.assertRaises(ValueError):
            script(SimpleNamespace(name="anko-other",base=task.base),project_go=True)

    def setUp(self):
        names = "git bash sh python python3 pip pytest rg grep sed awk find diff patch go gofmt node npm pnpm cargo rustc"
        self.header = json.dumps({k:"/bin/"+k for k in names.split()}).encode()+b"\n"

    def test_record_failure_without_erasing_other_observations(self):
        result = outcome(self.header+b"permission denied\ngoing offline\n\nexit=127\n")
        self.assertFalse(result["passed"])
        self.assertEqual((result["exit"],result["tools"]["git"]),(127,"/bin/git"))
        self.assertTrue(outcome(self.header+b"toolchain-ok\n\nexit=0\n")["passed"])

    def test_partial_or_contradictory_evidence(self):
        for suffix in (b"",b"toolchain-ok\n",b"toolchain-ok\n\nexit=1\n",
                       b"partial\n\nexit=0\n",b"\nexit=-1\n"):
            with self.assertRaises(ValueError):
                outcome(self.header+suffix)
        with self.assertRaises(ValueError):
            outcome(b"{}\ntoolchain-ok\n\nexit=0\n")

    def test_offline_commands_and_clean_end(self):
        for name,probe in PROBES.items():
            body = script(SimpleNamespace(name=name+"-fixture",base="a"*40))
            subprocess.run(["bash","-n"],input=body.encode(),check=True)
            self.assertIn(probe,body)
            self.assertIn('test "$(ls /sys/class/net)" = lo',body)
            self.assertEqual(body.count('test -z "$(git status --porcelain)"'),2)
            self.assertTrue(body.rstrip().endswith("echo toolchain-ok"))
