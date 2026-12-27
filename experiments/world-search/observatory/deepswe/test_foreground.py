"""Arithmetic fixture and timing invariants without processes or sockets."""
from hashlib import sha256
import unittest

from audit_foreground import outside
from foreground_control import Numbers


class Charges(unittest.TestCase):
    def test_union(self):
        self.assertEqual(outside([],12),12)
        self.assertEqual(outside([(2,5),(5,7)],12),7)
        self.assertEqual(outside([(6,9),(2,8),(3,4)],12),5)
        self.assertEqual(outside([(2,6),(2,6)],12),8)
        self.assertEqual(outside([(7,9),(0,5)],12),5)

    def test_elapsed_range(self):
        for interval in [(-1,3),(4,3),(0,13)]:
            with self.assertRaises(ValueError):
                outside([interval],12)


class Candidates(unittest.TestCase):
    def setUp(self):
        self.work = Numbers()
        self.work.split(dict(roles=["a","b"]),None)

    def test_disjoint_candidates(self):
        self.work.launch("a","6")
        self.work.launch("b","007")
        self.work.receive(1)
        self.work.receive(1)
        bad = self.work.snapshot("a")
        good = self.work.snapshot("b")
        self.assertFalse(self.work.test("a",bad))
        self.assertTrue(self.work.test("b",good))
        self.assertEqual(good.digest,sha256(b"7").hexdigest())
        with self.assertRaises(ValueError):
            self.work.retain(dict(id="b",release=["a"]),bad)
        self.assertIsNone(self.work.winner)
        self.work.retain(dict(id="b",release=["a"]),good)
        with self.assertRaises(ValueError):
            self.work.publish("a",bad)
        self.assertIs(self.work.publish("b",good),good)

    def test_no_arbitrary_actions(self):
        for role,reply in [("a","07;exit"),("a",""),("a","99999"),("x","7")]:
            with self.assertRaises(ValueError):
                self.work.launch(role,reply)
        self.assertFalse(self.work.jobs)
