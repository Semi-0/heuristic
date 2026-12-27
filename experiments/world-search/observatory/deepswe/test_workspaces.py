"""Budget, cancellation and handoff fault checks without Docker."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workspaces as w
from solve_session import EffectPolicy


class ResourceTests(unittest.TestCase):
    def test_partition(self):
        plan = dict(roles=["one","two"], primary=2, units=3)
        allowed = {"one","two"}
        self.assertEqual(w.partition(plan, allowed), dict(collector=2, one=3, two=3))
        self.assertEqual(sum(w.partition(dict(plan,units=2),allowed).values()), 6)
        for override in [dict(primary=0),dict(units=True),dict(units=3.0),
                         dict(primary=3),dict(roles=["one","one"]),dict(roles=["one","other"]),
                         dict(roles=[]),dict(roles=["collector"])]:
            with self.assertRaises(ValueError):
                w.partition(dict(plan,**override),allowed)

    def setUp(self):
        self.work = object.__new__(w.Workspaces)
        self.work.units = {w.HOME:2,"a":3,"b":3}
        self.work.ids = {r:str(i)*64 for i,r in enumerate(self.work.units)}
        self.work.closed = False
        self.work.published = None
        self.work.emit = Mock()
        self.work.jobs = {}
        self.candidate = w.Snapshot("b",self.work.ids["b"],"head","digest",b"commit")
        self.plan = dict(id="b",units=6,release=["a"])

    def test_unconfirmed_capacity_cannot_be_spent(self):
        with patch.object(w,"docker") as docker:
            with self.assertRaisesRegex(ValueError,"ceiling"):
                self.work.resize("b",6)
            docker.assert_not_called()
            docker.return_value = b"container still running"
            with self.assertRaisesRegex(ValueError,"unconfirmed"):
                self.work.release("a")
            self.assertEqual(self.work.units["a"],3)
            with self.assertRaisesRegex(ValueError,"ceiling"):
                self.work.resize("b",6)

    def test_invalid_or_stale_never_withdraws_peers(self):
        self.work.release = Mock()
        self.work.snapshot = Mock(return_value=w.Snapshot("b",self.work.ids["b"],"new","digest",b"commit"))
        for plan in [self.plan,dict(self.plan,units=7),dict(self.plan,release=[]),
                     dict(self.plan,release=["a","b"]),dict(self.plan,release=["a","a"])]:
            with self.assertRaises(ValueError):
                self.work.retain(plan,self.candidate)
        self.work.release.assert_not_called()

    def test_wrong_role_and_changed_commit(self):
        self.work.release = Mock()
        with self.assertRaises(ValueError):
            self.work.publish("b",self.candidate)
        self.work.ids.pop("a")
        self.work.snapshot = Mock(return_value=w.Snapshot("b",self.work.ids["b"],"new","digest",b"commit"))
        with self.assertRaises(ValueError):
            self.work.publish("b",self.candidate)
        self.work.release.assert_not_called()

    def test_continuation_history_and_sealing(self):
        port = Mock(closed=False)
        port.send.side_effect = [dict(plan=dict(a=1),continuation=True),
                                 dict(plan=dict(a=2),continuation=True,resample=True),
                                 dict(plan=dict(a=3))]
        cursor = EffectPolicy(port, "test")
        obs = {"ready":[1]}
        cursor.sample(obs)
        obs["ready"].append(2)
        cursor.sample(obs)
        self.assertEqual(cursor.history,[{"ready":[1]}])
        self.assertEqual(cursor.sample(obs),dict(a=3))
        with self.assertRaises(ValueError):
            cursor.sample(obs)
        self.assertEqual(port.send.call_count,3)
