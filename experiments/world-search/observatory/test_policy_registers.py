"""Check public observation forwarding without a JVM or inference."""
import unittest
from unittest.mock import Mock

from policy_registers import register_channel


class Registers(unittest.TestCase):
    def setUp(self):
        self.send = Mock()
        self.order = register_channel(self.send)

    def sample(self, status="scheduled", *, source=None, brief=None, resample=True):
        self.send.return_value = dict(status=status, brief=brief or {}, resample=resample)
        board = {}
        self.order("order", observations=board, source=source)
        self.assertEqual(self.send.call_args.kwargs["observations"], board)
        self.assertEqual(board.pop("registers"), 1)
        return board

    def test_only_accepted_samples_advance(self):
        original = {"save-clock": [12, 3], "save-id": [1], "note": "private"}
        self.assertEqual(self.sample(source="initial", brief=original, resample=False), {})
        original["save-id"][0] = 2
        expected = {"measurements": {"save-clock": [12, 3], "save-id": [1, 0]}}
        self.assertEqual(self.sample("invalid", source="rejected"), {})
        self.assertEqual(self.sample("consume", brief={"save-id": [3]}), expected)
        self.assertEqual(self.sample(brief={"save-id": [4]}), expected)
        self.assertEqual(self.sample(source="replacement", resample=False), {})
        self.assertEqual(self.sample(), {})

    def test_reject_collisions_and_drop_non_numeric_fields(self):
        for name in ("measurements", "registers"):
            with self.assertRaises(ValueError):
                self.order("order", observations={name: {}})
        self.send.assert_not_called()
        for bad in ([True], [-1], [2**53], ["text"], [], 1):
            self.sample(brief={"save-cell": bad, "save-other": [1]})
            self.assertEqual(self.sample(), {})

    def test_channel_is_solve_local(self):
        self.sample(brief={"save-cell": [3]})
        other = register_channel(self.send)
        board = {}
        other("order", observations=board)
        self.assertEqual(board, {"registers": 1})
        self.order("brief", board={})
        self.send.assert_called_with("brief", board={})
        self.assertEqual(self.sample(), {"measurements": {"save-cell": [3]}})


if __name__ == "__main__":
    unittest.main()
