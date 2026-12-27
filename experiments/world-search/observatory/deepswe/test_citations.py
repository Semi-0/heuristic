"""Private support, retraction, attachments and optional citation preferences."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dialogue import Dialogue, parse, worker_turn
from audit_finished import matches_evidence
from effect_port import ObservationWindow
from journal_tree import History, Memory
from solve_session import SolveSession
from swe.bridge_session import Journal


class CitationTest(unittest.TestCase):
    def test_audit_checks_reference_and_content_across_versions(self):
        body = dict(worker="left",stdout="first")
        allowed = {"turn-1":body}
        def packet(**extra):
            return [dict(role="user",content=json.dumps(dict(body,**extra)))]
        self.assertTrue(matches_evidence(packet(),allowed))
        self.assertTrue(matches_evidence(packet(ref="turn-1"),allowed))
        self.assertFalse(matches_evidence(packet(ref="turn-2"),allowed))
        self.assertFalse(matches_evidence(packet(ref="turn-1",stdout="changed"),allowed))
        self.assertFalse(matches_evidence([],allowed))

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.log = Journal(self.root)
        def send(op,**fields):
            if op=="solve":
                return dict(opened=True,counted=True)
            if op=="remember":
                return dict(id=fields["entry"]["id"])
            if op=="retract":
                return dict(withdrawn=fields["ids"])
            raise AssertionError(op)
        self.roles = ["a","b","c","d"]
        self.memory = Memory(self.root)
        self.solve = SolveSession(send,self.root,self.log.event,self.roles,4,"",counted=True,
                                  memory=self.memory)
        self.tools = Dialogue(self.solve,None,None,self.log.event,base=None,initialize=None,start=None,
                              check=None,feedback=None,authorize=lambda *_:False)
        self.tools.roles = self.roles
        self.tools.window = ObservationWindow()
        self.root_ref = self.tools.note("a",self.roles,"shell",dict(stdout="original"),exit_code=1)

    def signal(self, sender, to, cites, *, attached=False):
        signal = dict(name="found",message="a claim",to=to,cite=cites)
        action = (dict(action="share",command="do not launch",signal=signal) if attached else
                  dict(action="signal",**signal))
        self.tools.replies[sender] = {"text":json.dumps(action),"truncated?":False}
        return self.tools.intent(sender,dict(choices=["signal","share","also"],reports={"share":"also"},
                                             peers=[p for p in self.roles if p!=sender]))

    def test_cross_worker_support_survives_reopen(self):
        self.assertEqual(self.signal("a",["b","c"],[self.root_ref]),"signal")
        self.assertEqual(self.signal("b",["c"],["turn-2"]),"signal")
        h = History(self.root)
        self.assertEqual(h.memory.entries["turn-3"]["needs"],["turn-2"])
        self.assertEqual(h.memory.entries["turn-2"]["needs"],["turn-1"])
        for i in range(1,4):
            ref = "turn-"+str(i)
            self.assertEqual(json.loads(h.memory.recall("c",ref))["ref"],ref)
        self.assertNotIn("turn-3",h.memory.visible("a"))
        self.assertEqual(list(h.memory.visible("d")),["turn-1"])
        self.assertNotIn("a claim",(self.root/"events.jsonl").read_text())
        self.assertNotIn("turn-1",str(self.tools.window.snapshot()))
        self.assertNotIn("exit",h.memory.entries["turn-2"])
        independent = self.tools.note("a",self.roles,"shell",dict(stdout="other"))
        self.solve.retract("turn-1")
        after = History(self.root).memory
        self.assertEqual(list(after.visible("c")),[independent])
        self.assertIn("turn-3",after.entries)
        self.assertEqual(self.signal("c",["b"],["turn-3"]),"invalid")

    def test_missing_private_and_withdrawn_reject_whole_action(self):
        private = self.tools.note("b",["b","c"],"shell",dict(stdout="secret"))
        retired = self.tools.note("a",self.roles,"shell",dict(stdout="withdrawn"))
        self.solve.retract(retired)
        for sender,to,ref in [("b",["a","c"],private),("a",["c"],private),
                              ("a",["b"],retired),("a",["b"],"turn-99")]:
            self.assertEqual(self.signal(sender,to,["turn-1",ref],attached=True),"invalid")
            self.assertFalse(self.tools.commands)
            self.assertFalse(self.tools.replies)
        self.assertEqual(len(self.tools.window.rows),1)
        self.assertEqual([x["kind"] for x in self.memory.entries.values()][3:],["diagnostic"]*4)
        self.assertNotIn("secret",json.dumps(self.memory.visible("a")))
        self.assertEqual(self.signal("b",["c"],[private],attached=True),"also")
        self.assertIn("b",self.tools.commands)
        self.assertEqual(self.memory.entries["turn-8"]["needs"],[private])

    def test_invalid_shapes_never_create_notes(self):
        for bad in [None,"turn-1",True,{},[],[2],[{}],["a","a"],["a b"],["\n"],
                    ["x"*129],list("abcdefghi")]:
            raw = dict(name="found",action="signal",to=["b"],message="claim",cite=bad)
            self.assertEqual(parse({"truncated?":False,"text":json.dumps(raw)},["signal"],
                                   peers=["b"]),{"action":"invalid"})
        self.solve.memory = None
        self.assertEqual(self.signal("a",["b"],["turn-1"]),"invalid")

    def test_preferences_do_not_supply_permissions_or_pins(self):
        self.solve.start_turn = Mock(return_value=dict(status="ready"))
        for kinds,audience in [(["citation"],["a"]),(["bad\nkind"],"b"),(["citation"],[None])]:
            brief = {"prefer-kinds":kinds,"kinds-for":audience}
            board = {"roster":{"authors":self.roles},"tokens-free":100,"tokens-held":0,
                     "experiment":{"brief":brief}}
            worker_turn(self.solve,"b","request",123,goal="report",board=board,purpose="work",limit=1000)
            turn = self.solve.start_turn.call_args.kwargs
            self.assertFalse(turn["pins"])
            self.assertEqual(turn["kinds_for"],["a"] if audience==["a"] else [])
            self.assertEqual(turn.get("prefer_kinds"),kinds if kinds==["citation"] else None)
