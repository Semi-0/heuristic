"""Private record integrity, lineage, reader isolation and live context pins."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dialogue import Dialogue, parse, worker_turn
from journal_tree import History, Memory
from swe.bridge_session import Journal


class TestHistory(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.log = Journal(self.root)
        self.memory = Memory(self.root)

    def store(self, key, readers, needs=(), text="data"):
        digest = self.memory.save(dict(id=key, text=text, readers=readers,
                                      kind="shell", needs=needs, subject="candidate"))
        self.log.event("goal","archive",receipt=dict(id=key),memory=digest)
        self.log.event(readers[0],"evidence",ref=key,readers=readers,category="shell")
        return digest

    def grant(self, author, role, n, job):
        return self.log.event(author,"order",decision=dict(status="scheduled",
            brief={"jobs":[job],"owners":[role]},issued=[dict(role=role,request=[n,role])]))

    def test_recursive_grants_old_lease_and_reuse(self):
        first = self.grant("goal","a",1,"scan")
        request = self.log.event("a","model_request",lease=[1,"a"])
        self.store("turn-1",["a","b"])
        second = self.grant("a","b",2,"test")
        third = self.grant("b","c",3,"report")
        self.store("turn-2",["c"],text="private")
        fourth = self.grant("c","a",4,"fix")
        late = self.log.event("a","retired",request=request,lease=[1,"a"])
        history = History(self.root)
        path = list(history.walk())
        self.assertEqual(["goal","a","b","c","a"], [n.role for _,n in path])
        self.assertEqual([None,first,second,third,fourth], [n.dispatch for _,n in path])
        for (parent,_),(_,child) in zip(path,path[1:]):
            self.assertEqual(parent,child.parent)
        self.assertIn(late,path[1][1].events)
        self.assertNotIn(late,path[-1][1].events)
        self.assertEqual(history.recall(path[-1][0],"turn-1"),"data")
        for key, node in path:
            if node.role!="c":
                with self.assertRaises(KeyError):
                    history.recall(key,"turn-2")

    def test_scoped_support_and_retraction(self):
        self.store("turn-1",["a"])
        self.store("turn-2",["a","b"],["turn-1"])
        self.store("turn-3",["a","b"],["turn-2"])
        self.store("turn-4",["b"])
        self.assertEqual(["turn-4"],list(self.memory.visible("b")))
        self.assertEqual("data",self.memory.recall("a","turn-3"))
        self.log.event("goal","retraction",receipt=dict(withdrawn=["turn-1"]))
        reopened = History(self.root)
        self.assertFalse(reopened.memory.visible("a"))
        self.assertEqual("data", reopened.memory.recall("b","turn-4"))
        self.assertEqual(len(reopened.memory.entries),4)

    def test_tampering_and_missing_bytes(self):
        digest = self.store("turn-1",["a"])
        file = self.root/"memory"/digest
        self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        file.write_text("changed")
        with self.assertRaises(ValueError):
            History(self.root)
        file.unlink()
        with self.assertRaises(FileNotFoundError):
            History(self.root)

    def test_old_log_has_no_fabricated_memory(self):
        self.log.event("architect","direct",workers=["left","right"])
        self.log.event("left","evidence",ref="turn-1",readers=["left"],category="shell")
        history = History(self.root)
        with self.assertRaises(KeyError):
            history.recall(history.current["left"],"turn-1")
        with (self.root/"events.jsonl").open("a") as out:
            out.write(json.dumps(dict(role="left",kind="output",id="new",after="wrong"))+"\n")
        with self.assertRaises(ValueError):
            History(self.root)

    def test_read_before_after_compaction(self):
        self.store("turn-1",["a"],text="hidden")
        for i in range(2,14):
            self.store("turn-"+str(i),["b"],text="large"*500)
        solve = Mock(memory=self.memory, remaining=5, revisions=1, incumbent="source")
        board = {"roster":{"authors":["a","b"]}, "tokens-free":100, "tokens-held":0,
                 "experiment":{"brief":{"recall":["turn-1","turn-2","turn-2",False]}}}
        worker_turn(solve,"b","request",123,goal="report",board=board,purpose="work",limit=1000)
        call = solve.start_turn.call_args.kwargs
        self.assertEqual(call["pins"],["turn-2"])
        recent = json.loads(call["updates"][0]["content"])["history"]
        self.assertEqual(recent["count"],12)
        self.assertEqual(recent["recent"][0]["id"],"turn-6")
        port = Dialogue(solve,Mock(),Mock(),Mock(),base=None,initialize=None,start=None,
                        check=None,feedback=None,authorize=None)
        port.roles = ["a","b"]
        port.note = Mock(return_value="turn-14")
        def read(ref,offset=0):
            action = dict(action="inspect",output=ref,stream="memory",offset=offset)
            self.assertEqual(parse({"truncated?":False,"text":json.dumps(action)},["inspect"]),action)
            return port.read_output("b",action)
        self.assertEqual(read("history"),0)
        self.assertNotIn("hidden", str(port.note.call_args))
        self.assertEqual(read("turn-2",512),0)
        self.assertEqual(port.note.call_args.kwargs["needs"], ["turn-2"])
        self.assertEqual(read("turn-1"),1)
        denied = port.note.call_args
        self.assertEqual(read("turn-99"),1)
        self.assertEqual(port.note.call_args,denied)

    def test_oversize_preparation_keeps_required_pins_and_grant(self):
        self.store("turn-1",["a"])
        self.store("turn-2",["a"])
        solve = Mock(memory=self.memory, remaining=5, revisions=1, incumbent="source",
                     pending={"a":[4,"a"]})
        solve.start_turn.side_effect = [{"status":"overflow"},{"status":"ready"}]
        board = {"roster":{"authors":["a"]}, "tokens-free":100, "tokens-held":0,
                 "experiment":{"brief":{"recall":["turn-2"]}}}
        result = worker_turn(solve,"a","request",123,goal="report",board=board,
                             purpose="work",limit=1000,pins=["turn-1"])
        self.assertEqual(result["status"],"ready")
        self.assertEqual([call.kwargs["pins"] for call in solve.start_turn.call_args_list],
                         [["turn-1","turn-2"],["turn-1"]])
        self.assertEqual(solve.start_turn.call_args_list[0].args,solve.start_turn.call_args_list[1].args)
