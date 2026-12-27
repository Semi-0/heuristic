"""Use python -m unittest check_interrupt_permissions in the staged portfolio."""
import json
import unittest
from unittest.mock import Mock

import test_dialogue


class ReviewAudience(unittest.TestCase):
    def setUp(self):
        fixture = test_dialogue.DialogueTest()
        fixture.setUp()
        self.port = fixture.port
        self.port.split({"roles":["a","b"],"timeline":True,"reconsider":True,
                         "review-peers":["a"]}, None)
        self.port.solve.revisions = 3

    def send(self, *, asked=True, version=3, cut=False, **extra):
        actor = "architect"
        self.port.review_basis[actor] = version,asked
        content = dict(action="signal",name="interrupt-a",to=["a"],message="check progress")
        content.update(extra)
        self.port.replies[actor] = {"text":json.dumps(content),"truncated?":cut}
        return self.port.intent(actor,dict(choices=["yield","signal","revise","invalid"]))

    def test_only_current_granted_message_creates_a_note(self):
        self.port.solve.memory = Mock()
        self.port.solve.memory.supports.return_value = False
        for fields in [dict(asked=False),dict(version=2),dict(cut=True),dict(to=["b"]),
                       dict(to=["a","b"]),dict(to=["a","a"]),dict(cite=["private"]),
                       dict(command="pwd"),dict(message="é"*513)]:
            with self.subTest(fields=fields):
                self.assertEqual(self.send(**fields),"invalid")
        self.assertFalse(self.port.commands)
        def peers():
            return [c.args for c in self.port.solve.remember.call_args_list
                    if c.args[1] in ("peer","citation")]
        self.assertFalse(peers())
        self.assertEqual(self.send(),"signal")
        note, = peers()
        self.assertEqual(note[4],["architect","a"])
        self.assertEqual(json.loads(note[3])["unverified_message"],"check progress")

    def test_unknown_recipient_fails_at_split(self):
        fixture = test_dialogue.DialogueTest()
        fixture.setUp()
        with self.assertRaisesRegex(ValueError,"recipient"):
            fixture.port.split({"roles":["a","b"],"reconsider":True,
                                "review-peers":["elsewhere"]},None)
