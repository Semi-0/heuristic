"""Effect boundary tests for a batch settled before a new Lain order."""
import unittest
from unittest.mock import Mock

from pending_deliveries import delivery_channel


def arrival(ticket):
    return dict(pending=[dict(ticket=ticket, instruction=dict(op="arrival"))])


def accepted(role):
    return dict(id=role+"-id", lease=[10, role], status="accepted", result={"text": role})


class PendingDeliveries(unittest.TestCase):
    def setUp(self):
        self.raw = Mock()
        self.send = delivery_channel(self.raw)
        self.raw.return_value = arrival(1)
        self.send("seek")
        self.batch = [accepted("architect"), accepted("tool"), accepted("peer")]
        self.raw.return_value = {"ready": self.batch}
        self.ready = self.send("poll")["ready"]
        self.raw.return_value = arrival(2)
        self.send("resume", ticket=1, value="architect")

    def order(self, scope, status="scheduled"):
        self.raw.return_value = dict(status=status, offer=dict(team=scope))
        board = dict(roster={})
        response = self.send("order", observations=board)
        return board["roster"].get("retained", []), response

    def test_selective_stop(self):
        queued, result = self.order(["peer"])
        self.assertEqual(queued, ["tool", "peer"])
        self.assertEqual(result["discarded"], [dict(id="tool-id", lease=[10,"tool"])])
        self.assertEqual(self.batch, [accepted("architect"), accepted("tool"), accepted("peer")])
        self.assertEqual(self.ready[0], self.batch[0])
        self.assertEqual(self.ready[1], dict(status="retired", id="tool-id", lease=[10,"tool"]))
        self.assertEqual(self.ready[2], self.batch[2])
        # A later resume cannot retroactively admit the old reply.
        self.assertEqual(self.order(["tool","peer"])[0], ["peer"])
        self.raw.return_value = arrival(3)
        self.send("resume", ticket=2, value="withdrawn")
        self.raw.return_value = dict(pending=[])
        self.send("resume", ticket=3, value="peer")
        self.assertFalse(self.order([])[0])

    def test_only_accepted_order_retracts(self):
        for status in ("invalid", "consume", "exhausted"):
            self.assertNotIn("discarded", self.order([], status)[1])
        self.assertEqual(self.ready, self.batch)
        self.assertNotIn("discarded", self.order(["peer", "tool"])[1])
        self.assertEqual(self.ready, self.batch)

    def test_another_effect_is_not_an_arrival(self):
        self.raw.return_value = arrival(2)
        self.send("resume", ticket="shell", value=0)
        self.assertEqual(self.order(["tool","peer"])[0], ["tool", "peer"])
        self.raw.return_value = arrival(3)
        with self.assertRaises(ValueError):
            self.send("resume", ticket=2, value="peer")


if __name__ == "__main__":
    unittest.main()
