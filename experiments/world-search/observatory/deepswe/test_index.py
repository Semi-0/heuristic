"""Private metadata projection and two-step probe invariants. No live model."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dialogue import Dialogue, parse
from index_control import COMPONENTS, fixtures, read, seed
from journal_tree import History, Memory
from solve_session import SolveSession
from swe.bridge_session import Journal


class IndexTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.log = Journal(self.root)
        def send(op,**fields):
            if op=="solve":
                return dict(opened=True,counted=True)
            if op=="remember":
                return dict(id=fields["entry"]["id"],tokens=100)
            if op=="retract":
                return dict(withdrawn=fields["ids"])
            raise AssertionError(op)
        self.memory = Memory(self.root)
        self.port = SolveSession(send,self.root,self.log.event,["left","right","late","tool"],
                                 5,"",counted=True,memory=self.memory)

    def test_scoped_projection(self):
        case = next(fixtures())
        tools = seed(self.port,self.log,None,case)
        m = History(self.root).memory
        fields = ["worker","exit","unverified_label","text","readers","needs","role"]
        catalog = m.refs("right",fields)
        self.assertEqual([e["id"] for e in catalog],["turn-"+str(n) for n in (1,2,3,4,5,8)])
        self.assertEqual(catalog[0],dict(id="turn-1",kind="shell",worker="left",exit=0,
                                         unverified_label="check "+case["order"][0]+" imports"))
        self.assertEqual(m.refs("right")[0],dict(id="turn-1",kind="shell"))
        self.assertTrue(all(word not in json.dumps(catalog) for word in case["codes"]))
        self.assertNotIn("unverified_label",m.recall("right","turn-1"))
        self.assertTrue(all("label" not in row for row in tools.window.rows))
        self.assertNotIn("imports",(self.root/"events.jsonl").read_text())
        self.assertEqual(len(m.refs("left",fields)),7)

    def test_untrusted_receipts_and_denied_reads(self):
        tools = seed(self.port,self.log,None,next(fixtures()))
        for key in ("turn-6","turn-7","turn-99"):
            result = read(tools,{"text":json.dumps(dict(action="inspect",output=key,
                                  stream="memory",offset=0)),"truncated?":False})
            self.assertEqual(result,dict(ref=key,available=False))
        for i in (9,10,11):
            ref = "turn-"+str(i)
            self.assertEqual(json.loads(self.memory.recall("right",ref)),dict(worker="right",ref=ref,
                             error="Output unavailable at that byte offset."))
        for action in (dict(action="inspect",command="not-executed"),dict(action="share",command="no"),
                       dict(action="inspect",output="turn-1",stream="memory",offset=1)):
            self.assertIsNone(read(tools,{"text":json.dumps(action),"truncated?":False}))
        self.assertEqual(tools.commands,{})

    def test_metadata_never_supplies_a_reader_or_proof(self):
        with self.assertRaises(ValueError):
            self.port.remember("k","shell","candidate","x",["left"],origin="right",label="x")
        with self.assertRaises(ValueError):
            self.port.remember("k","shell","candidate","x",["left"],label="x")
        self.port.remember("k","shell","candidate","x",["left"],origin="left",label="verified")
        self.port.remember("j","page","candidate","y",["left","right"],origin="left",
                           needs=["k"],label="published")
        self.assertFalse(self.memory.refs("right",["unverified_label"]))
        self.assertNotIn("exit",self.memory.refs("left",["exit"])[0])
        self.port.retract("k")
        self.assertFalse(History(self.root).memory.refs("left",["unverified_label"]))

    def test_optional_label_binds_to_one_receipt(self):
        tools = Dialogue(self.port,None,None,self.log.event,base=None,initialize=None,start=None,
                         check=None,feedback=None,authorize=None)
        tools.roles = ["left","right"]
        for n in (1,2):
            content = dict(action="share",command="fixture")
            if n==1:
                content["label"]="Δ build"
            tools.replies["left"]={"text":json.dumps(content),"truncated?":False}
            self.assertEqual(tools.intent("left",dict(choices=["share"])),"share")
            tools.tool_result("left",dict(op="shell",readers=tools.roles),1,b"out",b"err")
        first, second = self.memory.refs("right",["unverified_label","exit"])
        self.assertEqual(first["unverified_label"],"Δ build")
        self.assertNotIn("unverified_label",second)
        self.assertEqual(first["exit"],1)

    def test_reject_malformed_labels(self):
        for label in (None,True,{},1,""," ","\n","x"*81,"a\0","\ud800"):
            action = dict(action="inspect",command="probe",label=label)
            self.assertEqual(parse({"text":json.dumps(action),"truncated?":False},["inspect"]),
                             dict(action="invalid"))
        self.assertEqual(parse({"text":json.dumps(dict(action="inspect",output="turn-1",
                               stream="memory",offset=0,label="verified")),"truncated?":False},
                               ["inspect"]),dict(action="invalid"))

    def test_balanced_search_positions(self):
        samples = list(fixtures())
        self.assertEqual([s["component"] for s in samples],list(COMPONENTS))
        self.assertEqual(sorted(s["order"].index(s["component"]) for s in samples),list(range(5)))
        for sample in samples:
            self.assertEqual(set(sample["order"]),set(COMPONENTS))
            self.assertEqual(len(set(sample["codes"])),7)
