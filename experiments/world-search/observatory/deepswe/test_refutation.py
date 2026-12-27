"""A failed candidate can support a citation or a duplicate warning."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dialogue import Dialogue
from journal_replay import trace
from journal_tree import History, Memory
from observe_pilot import project
from solve_session import SolveSession
from swe.bridge_session import Journal


class RefutationTest(unittest.TestCase):
    key = "a"*64

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.event = Journal(self.root).event
        def send(op,**fields):
            if op=="solve":
                return dict(opened=True,counted=True)
            if op=="remember":
                return dict(id=fields["entry"]["id"])
            if op=="retract":
                return dict(withdrawn=fields["ids"])
            raise AssertionError(op)
        roles = ["left","right","tool"]
        self.solve = SolveSession(send,self.root,self.event,roles,4,"",counted=True,
                                  memory=Memory(self.root))
        self.tools = Dialogue(self.solve,None,None,self.event,base=None,initialize=None,start=None,
                              check=None,feedback=None,authorize=lambda *_:False)
        self.tools.roles = roles
        self.tools.snapshot = Mock(return_value=SimpleNamespace(digest=self.key))

    def fail_check(self):
        self.event("right","checked",digest=self.key,passed=False)
        self.event("right","backjump",digest=self.key,supports=1)

    def publish(self):
        self.solve.refute(self.key,"candidate","right","private failure",["right","tool"])

    def context(self,reader,ids):
        request = self.event(reader,"model_request")
        self.event(reader,"context",request=request,projection=dict(tokens=55,version=1,ids=ids))

    def view(self):
        return trace(self.root,scripts=(),scripted=True)["events"]

    def test_receipt_is_citable_with_original_audience(self):
        self.fail_check()
        self.publish()
        self.tools.note("tool",["tool","right"],"citation",dict(cite=[self.key]),needs=[self.key])
        self.context("right",[self.key,"turn-1"])
        h = History(self.root)
        body = json.loads(h.memory.recall("tool",self.key))
        self.assertEqual((body["ref"],body["worker"],body["refuted"]),(self.key,"right","candidate"))
        self.assertFalse(h.memory.visible("left"))
        live = project(h.events.values(),0)
        self.assertEqual(live,self.view())
        self.assertEqual(live[2]["refutedBy"],1)
        self.assertEqual(live[1]["rejected"],0)
        self.assertEqual(live[3]["supports"],[2])
        self.assertEqual(live[-1]["evidence"],[2,3])
        self.assertNotIn(self.key,json.dumps(live))
        self.assertNotIn("private failure",json.dumps(live))
        self.context("left",[self.key])
        with self.assertRaises(ValueError):
            self.view()

    def test_duplicate_warning_loses_support_on_retraction(self):
        self.fail_check()
        self.publish()
        for role in ["tool","left"]:
            self.tools.skip(role,dict(digest=self.key))
        view = self.view()
        self.assertEqual(view[4]["duplicateOf"],3)
        self.assertEqual(view[4]["supports"],[2])
        self.assertNotIn("duplicateOf",view[6])
        self.solve.retract(self.key)
        h = History(self.root)
        self.assertFalse(h.memory.visible("tool"))
        self.assertEqual(list(h.memory.visible("left")),["turn-2"])

    def test_duplicate_requires_same_prune_and_ordered_context(self):
        self.fail_check()
        self.publish()
        self.tools.skip("tool",dict(digest=self.key))
        rows = list(History(self.root).events.values())
        for row in rows:
            if row["kind"]=="pruned":
                row["digest"] = "b"*64
        with self.assertRaises(ValueError):
            project(rows,0)
        self.context("tool",["turn-1",self.key])
        with self.assertRaises(ValueError):
            self.view()

    def test_archived_event_needs_the_same_check_worker_and_readers(self):
        self.fail_check()
        self.publish()
        rows = list(History(self.root).events.values())
        invalid = [rows[1:], [dict(rows[0],passed=True),*rows[1:]],
                   [rows[0],dict(rows[1],role="left"),rows[2]]]
        for worker,readers in [("tool",["right","tool"]),("right",["right","right"]),
                               ("right",["right",{}])]:
            invalid.append(rows[:2]+[dict(rows[2],refutation=dict(worker=worker,readers=readers))])
        for batch in invalid:
            with self.assertRaises(ValueError):
                project(batch,0)
        rows[2]["refutation"]["readers"].append("left")
        (self.root/"events.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
        with self.assertRaisesRegex(ValueError,"failed check"):
            History(self.root)

    def test_model_message_must_match_journal(self):
        self.fail_check()
        text = json.dumps(dict(ref=self.key,worker="tool",refuted="candidate"))
        self.solve.remember(self.key,"refutation","candidate",text,["right","tool"],
                            origin="right",scoped=True)
        with self.assertRaisesRegex(ValueError,"scope"):
            History(self.root)

    def test_old_digest_remains_unchanged_across_reassignment(self):
        owner = self.event("goal","direct",workers=["right"])
        self.fail_check()
        next_owner = self.event("goal","direct",workers=["right"])
        original = "Regression failed for "+self.key
        self.solve.remember(self.key,"refutation","candidate",original,["right","tool"],origin="right")
        h = History(self.root)
        self.assertEqual(h.nodes[owner+"/right"].evidence,[self.key])
        self.assertFalse(h.nodes[next_owner+"/right"].evidence)
        self.assertEqual(h.memory.recall("tool",self.key),original)
        self.assertTrue(list(h.observations())[-1]["legacy"])
        self.assertNotIn("refutation",list(h.events.values())[-1])

    def test_scoped_record_cannot_invent_a_jump(self):
        self.publish()
        with self.assertRaisesRegex(ValueError,"backjump"):
            History(self.root)
