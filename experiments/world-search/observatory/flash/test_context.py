"""No provider, task execution or campaign input is required."""
import json
from types import SimpleNamespace
import unittest

from pilot_projects import Assignment
from flash import observe


class ContextTest(unittest.TestCase):
    def trim(self, *history):
        job = Assignment.__new__(Assignment)
        job.until = 0
        events = []
        job.control = lambda role, kind: events.append(dict(role=role, kind=kind, seconds=0))
        messages = [dict(role="system", content="system"), dict(role="user", content="project")]
        worker = SimpleNamespace(id="construct", messages=messages)
        for i, text in enumerate(history):
            messages.append(dict(role=("assistant", "user")[i % 2], content=text))
        job.feedback(worker, None)
        return [m["content"] for m in worker.messages], events

    def test_multiple_pairs_and_redaction(self):
        big = "x" * 55000
        texts, events = self.trim(big, "old diagnosis", big, "second diagnosis", big, "latest")
        self.assertEqual(texts, ["system", "project", big, "latest"])
        self.assertEqual(len(events), 2)
        for event in events:
            public = observe.event(dict(event, content="must remain private"), [])
            self.assertEqual(public, dict(t=0, k="compaction", a="construct"))

    def test_character_limit_is_soft(self):
        texts, events = self.trim("old", "kept", "next", "ok")
        self.assertFalse(events)
        self.assertIn("kept", texts)
        texts, events = self.trim("x" * 109000, "latest")
        self.assertGreater(len(json.dumps(texts)), 108000)
        self.assertFalse(events)

    def test_author_does_not_assume_alternating_messages(self):
        # The author can get a user board before its first reply. Compaction
        # removes two entries by position regardless of the speakers.
        job = Assignment.__new__(Assignment)
        job.until = 0
        kinds = []
        job.control = lambda role, kind, **_: kinds.append(kind)
        worker = SimpleNamespace(id="architect", messages=[
            dict(role="system", content="system"), dict(role="user", content="task"),
            dict(role="user", content="x"*109000), dict(role="assistant", content="previous source")])
        job.feedback(worker, "new board")
        self.assertEqual(kinds, ["feedback", "compaction"])
        self.assertEqual(len(worker.messages), 3)
        self.assertTrue(worker.messages[-1]["content"].startswith("new board"))


if __name__ == "__main__":
    unittest.main()
