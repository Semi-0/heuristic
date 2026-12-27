"""Offline contracts for a temporary verifier grant, independent of the selected checker."""
from copy import deepcopy
import unittest

from check_promotion import observations
from workspace_probe import grant
from workspaces import Snapshot


class Work:
    def __init__(self):
        self.ids = dict(collector="home",left="a",right="b",late="c",tool="d")
        self.units = dict(collector=4,left=1,right=1,late=1,tool=1)
        self.jobs = {"late":object()}
        self.closed = False
        self.transitions = []
        self.version = Snapshot("right","b","commit","digest",b"fixture")

    def snapshot(self,role):
        return self.version

    def resize(self,role,units):
        self.units[role] = units
        self.transitions.append((role,units,sum(self.units.values())))


class Grants(unittest.TestCase):
    def setUp(self):
        self.work = Work()
        self.plan = dict(effect="check",id="right",primary=1,units=4)
        self.prior = deepcopy(self.work.units)

    def test_return_and_preserve_peer(self):
        job = self.work.jobs["late"]
        with grant(self.work,self.plan,self.work.version):
            self.assertEqual(self.work.units,dict(self.prior,collector=1,right=4))
        self.assertEqual(self.prior,self.work.units)
        self.assertEqual(self.work.transitions,[("collector",1,5),("right",4,8),
                                               ("right",1,5),("collector",4,8)])
        self.assertIs(job,self.work.jobs["late"])

    def test_changed_during_check(self):
        with self.assertRaisesRegex(ValueError,"changed during"):
            with grant(self.work,self.plan,self.work.version):
                self.work.version = None
        self.assertEqual(self.prior,self.work.units)

    def test_denied_before_effect(self):
        for change in (dict(id="left"),dict(id="collector"),dict(units=5),dict(units=True),
                       dict(primary=0),dict(effect="retain")):
            with self.assertRaises(ValueError):
                with grant(self.work,dict(self.plan,**change),self.work.version):
                    self.fail()
        version,self.work.version = self.work.version,None
        with self.assertRaisesRegex(ValueError,"Stale"):
            with grant(self.work,self.plan,version):
                self.fail()
        self.assertFalse(self.work.transitions)

    def test_failure_after_shrink(self):
        resize = self.work.resize
        def fail(role,n):
            if role=="right":
                raise OSError("resize")
            resize(role,n)
        self.work.resize = fail
        with self.assertRaises(OSError):
            with grant(self.work,self.plan,self.work.version):
                self.fail()
        self.assertEqual(self.work.units,self.prior)

    def test_busy_work_keeps_resources_until_retired(self):
        with self.assertRaises(TimeoutError):
            with grant(self.work,self.plan,self.work.version):
                self.work.jobs["right"] = object()
                raise TimeoutError
        self.assertEqual(self.work.units,dict(self.prior,collector=1,right=4))

    def test_observations_keep_unrelated_actors_out_of_checks(self):
        facts = observations(["left","right"],["left"],[],False)
        self.assertEqual(facts["roster"]["done"],["left"])
        self.assertEqual(facts["passed"],0)
        with self.assertRaises(ValueError):
            observations(["left"],["left"],[],1)
