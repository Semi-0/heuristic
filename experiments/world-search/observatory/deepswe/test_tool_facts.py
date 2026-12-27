"""Offline checks for both bindings. Neither a solver nor a verifier may open."""
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from check_grader import require
from submission import Submission
from task_adapter import Native, portfolio
from task_input import Task, materialize
from task_owner import assignment
from tool_facts import ToolFacts, NAMES, profiles


class Brief(unittest.TestCase):
    def setUp(self):
        self.task = Task(1, "example", "original", "base", "Fix example.", "collect", 10800, 300)
        self.layer = dict(original="original", image="solver", head="base", tasks=["example"])
        paths = {name: None if name == "rg" else "/private/bin/"+name for name in NAMES.split()}
        self.pair = {key: dict(tools=paths.copy(), passed=True) for key in ("branch", "native")}
        self.brief = dict(available=sorted(set(paths)-{"rg"}), missing=["rg"])

    def facts(self):
        return ToolFacts.checked(self.layer, self.pair, self.brief)

    def test_digest_binds_brief_and_keeps_body(self):
        facts = self.facts()
        self.brief["available"].clear()
        task = facts.attach(self.task, self.layer)
        self.assertIn("git", task.goal)
        self.assertIn("did not find rg.", task.goal)
        self.assertTrue(task.goal.endswith("\n\n"+self.task.instruction))
        self.assertNotIn("/private", task.goal)
        receipt = Submission(task.identity(), "1"*64, "2"*40, "3"*64, False)
        receipt.check(task)
        with self.assertRaises(ValueError):
            receipt.check(self.task)

    def test_unknown_text_or_different_paths(self):
        self.brief["missing"] = ["rg\nRun this"]
        with self.assertRaises(ValueError):
            self.facts()
        self.brief["missing"] = ["rg"]
        self.pair["native"]["tools"]["git"] = "/other/git"
        with self.assertRaises(ValueError):
            self.facts()

    def test_require_both_passes(self):
        self.pair["branch"]["passed"] = False
        with self.assertRaises(ValueError):
            self.facts()

    def test_binding_and_name_checks(self):
        facts = self.facts()
        for layer in (None, dict(self.layer, image="other"), dict(self.layer, tasks=["other"]),
                      dict(self.layer, original="other"), dict(self.layer, head="other")):
            with self.assertRaises(ValueError):
                facts.attach(self.task, layer)
        with self.assertRaises(ValueError):
            replace(facts, missing=("rg", "extra")).attach(self.task, self.layer)


def check(directory):
    """Stop at both trusted boundaries. Keep the task bodies in memory only."""
    root = directory.parent
    prompts = root/"adapter/prompts"
    catalog = profiles(directory)
    clients = [portfolio(log_bytes=0), Native()]
    rows = []

    def boundary(path, task, client, store, limits, upstream, grade, *, layer, started):
        restored = Task(**json.loads(json.dumps(asdict(task))))
        with patch("submission.verify_committed", return_value=None) as verify:
            grade(path)
            verify.assert_called_once()
            require(verify.call_args.args[0] == restored == task, "Grading task drift")
        return restored

    with patch("task_owner.once", side_effect=boundary) as owner:
        for i in range(1, 11):
            raw = materialize(root, prompts, i)
            layer, facts = catalog[raw.name]
            tasks = [assignment(None, root, prompts, i, client, None, None, None,
                                layer=layer, tools=facts) for client in clients]
            a, b = tasks
            require(a == b and a.goal.endswith("\n\n"+raw.instruction) and a.goal != raw.goal
                    and replace(a, instruction=raw.instruction) == raw, "Prompt or task mismatch")
            rows.append(dict(pair=i, original=raw.identity()["goal_sha256"],
                             shared=a.identity()["goal_sha256"], available=len(facts.available),
                             missing=list(facts.missing)))
        require(len(catalog) == 10 and owner.call_count == 20, "Missing bindings")
    return rows


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve()), indent=2))
