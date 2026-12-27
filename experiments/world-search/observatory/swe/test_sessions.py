"""Interpreter lifecycle tests with in-memory transports and no provider."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import bridge_session
import graph_solve
import solve
from review import opening_ms, planner_ms


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.channels=[]
        self.closed=[]
        self.journal=mock.Mock()

        @contextlib.contextmanager
        def fake(root):
            channel=mock.Mock()
            channel.side_effect=lambda op,**kw: dict(idle=True,cancelled=True)
            self.channels.append(channel)
            try:
                yield channel
            finally:
                self.closed.append(channel)

        self.enterContext(mock.patch.object(bridge_session,"bridge",fake))
        self.sessions=self.enterContext(solve.BridgeSessions(None))

    def solve_one(self):
        with self.sessions.issue(self.journal) as send:
            send("seek")
            send("cancel")

    def test_scoped_lazy_lease(self):
        with self.sessions.issue(self.journal) as first:
            self.assertEqual(self.channels,[])
            with self.assertRaisesRegex(ValueError,"Concurrent"):
                with self.sessions.issue(self.journal):
                    self.fail("Overlapping solve")
            with self.assertRaisesRegex(ValueError,"opening"):
                first("dispatch")
            first("seek")
            with self.assertRaisesRegex(ValueError,"opening"):
                first("seek")
            with self.assertRaisesRegex(ValueError,"scope"):
                first("cancel",scope="other")
            first("cancel")
            with self.assertRaisesRegex(ValueError,"scope"):
                first("seek")
        with self.sessions.issue(self.journal) as second:
            with self.assertRaisesRegex(ValueError,"scope"):
                first("cancel")
            second("seek")
            second("cancel")
        only,=self.channels
        self.assertEqual([c.args[0] for c in only.call_args_list],["ready","seek","cancel"]*2)
        a,b,c,d=[m.kwargs["scope"] for m in only.call_args_list if m.args[0]!="ready"]
        self.assertEqual((a,c),(b,d))
        self.assertNotEqual(a,c)
        self.assertEqual([m.kwargs["fresh"] for m in self.journal.event.call_args_list],[True,False])

    def test_non_idle_or_broken_channel_never_receives_next_issue(self):
        self.solve_one()
        for response in ({"idle":False},BrokenPipeError(),ValueError("driver exited")):
            stale=self.channels[-1]
            stale.side_effect=[response]
            self.solve_one()
            self.assertIs(self.closed[-1],stale)
            self.assertEqual(stale.call_args,mock.call("ready"))
            self.assertEqual(len(self.channels),len(self.closed)+1)
            self.assertTrue(self.journal.event.call_args.kwargs["fresh"])

    def test_incomplete_or_failed_issue_is_discarded(self):
        with self.sessions.issue(self.journal) as send:
            send("seek")
        self.assertEqual(self.closed,self.channels)
        with self.assertRaisesRegex(ValueError,"not closed"):
            with self.sessions.issue(self.journal) as send:
                send("seek")
                self.channels[-1].side_effect=[{"cancelled":False}]
                send("cancel")
        self.assertEqual(self.closed,self.channels)
        self.solve_one()
        channel=self.channels[-1]
        channel.side_effect=[{"idle":True},BrokenPipeError()]
        with self.assertRaises(BrokenPipeError):
            self.solve_one()
        self.assertEqual(self.closed,self.channels)
        self.assertEqual(len(self.channels),3)

    def test_campaign_records_failure_and_continues(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(graph_solve,"initialize",return_value=root))
        stub=self.enterContext(mock.patch.object(graph_solve,"solve_graph",
                              side_effect=[RuntimeError("test failure"),"complete"]))
        tasks=[dict(instance_id=name) for name in ("left","right")]
        with contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(ValueError,"issues stopped"):
            graph_solve.campaign(tasks)
        self.assertEqual(json.loads((root/"terminal.json").read_text()),dict(left="stopped",right="complete"))
        self.assertEqual(json.loads((root/"protocol.json").read_text())["interpreter"],"reuse-when-idle")
        self.assertIs(stub.call_args_list[0].args[2],stub.call_args_list[1].args[2])
        self.assertEqual(self.channels,[])


class ProofIsolationTest(unittest.TestCase):
    def test_compiler_lifetime(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        with mock.patch.object(solve.sp,"Popen",wraps=solve.sp.Popen) as launch:
            with self.assertRaisesRegex(RuntimeError,"aborted"):
                with solve.bridge(root) as send:
                    self.assertTrue(send("ready")["idle"])
                    folder=Path(launch.call_args.kwargs["env"]["OBS_COMPILER_DIR"])
                    self.assertEqual(folder.stat().st_mode & 0o077,0)
                    self.assertTrue((folder/"propagators/compiler_2/session__init.class").is_file())
                    self.assertFalse((folder/"observatory").exists())
                    self.assertFalse((folder/"graph/lain_editor").exists())
                    self.assertTrue(all(f.suffix==".class" for f in folder.rglob("*") if f.is_file()))
                    raise RuntimeError("aborted")
            self.assertFalse(folder.exists())

    def test_compiler_clock(self):
        phases=dict(startup=0,world=10,bindings=10,source=10,result=10)
        planner=dict(phases_ns=phases,prepared_ns=0,queue_ns=0,polled=.1)
        row=dict(kind="plan",seconds=.2,sandbox_use=1,planner=planner)
        old=planner_ms(row,0,False)
        planner["precompiled"]=True
        self.assertEqual(old,planner_ms(row,0,False))
        for use,value in ((2,True),(1,False),(1,1),(1,"path")):
            with self.assertRaisesRegex(ValueError,"Invalid planner durations"):
                planner_ms(dict(row,sandbox_use=use,planner=dict(planner,precompiled=value)),0,False)

    def test_opening_clock(self):
        data=dict(reused=False,prepare=250000000,sample=150000000,configure=100000000)
        row=dict(kind="policy",operation="seek",index=1,seconds=1.2,elapsed=1,opening=data)
        runtime=dict(fresh=True,elapsed=.4)
        self.assertEqual(opening_ms(row,runtime),dict(reused=False,prepare=250,sample=150,configure=100,other=100))
        for invalid in [dict(row,operation="react"),dict(row,index=2),dict(row,elapsed=.8),
                        dict(row,opening=dict(data,sample=True)),dict(row,opening=dict(data,reused=True)),
                        dict(row,opening=dict(data,configure=-1))]:
            with self.assertRaisesRegex(ValueError,"Invalid opening"):
                opening_ms(invalid,runtime)

    def test_overlapping_proofs_use_separate_declarations(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        send=self.enterContext(solve.bridge(root))
        a=send("seek",scope="a")
        b=send("seek",scope="b")
        self.assertFalse(a["opening"]["reused"])
        self.assertFalse(b["opening"]["reused"])
        def ids(state,field):
            return {r[field] for r in state["pending"]}
        for key in ("ticket","checkpoint"):
            self.assertTrue(ids(a,key).isdisjoint(ids(b,key)))
        send("cancel",scope="b")
        for t in a["pending"]:
            state=send("resume",scope="a",ticket=t["ticket"],value=True)
        self.assertEqual(state["support"],2)
        self.assertTrue(send("ready")["idle"])
        c=send("seek",scope="c")
        self.assertTrue(c["opening"]["reused"])
        for key in ("ticket","checkpoint"):
            self.assertTrue(ids(c,key).isdisjoint(ids(a,key)|ids(b,key)))
        self.assertEqual(c["support"],0)
        send("cancel",scope="c")

    def test_plan_replay_does_not_hold_a_lease(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        send=self.enterContext(solve.bridge(root))
        self.assertTrue(send("ready")["idle"])
        # A rejected source still exercises the bridge's stateless operation.
        self.assertIn("error",send("replay-plan",source=""))
        self.assertTrue(send("ready")["idle"])
        send("seek",scope="open")
        try:
            self.assertIn("error",send("replay-plan",source=""))
            self.assertFalse(send("ready")["idle"])
        finally:
            send("cancel",scope="open")
        self.assertTrue(send("ready")["idle"])

    def test_refutations_and_support_end_at_cancel(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        sessions=self.enterContext(solve.BridgeSessions(root))
        journal=mock.Mock()
        old,new="a"*64,"b"*64

        def tickets(state):
            return {p["role"]:p["ticket"] for p in state["pending"]}

        with sessions.issue(journal) as send:
            start=send("seek")
            self.assertFalse(start["opening"]["reused"])
            first=tickets(start)
            send("resume",ticket=first["reproduce"],value=True)
            repair=tickets(send("resume",ticket=first["implement"],value=False,experiment=old))
            self.assertEqual(set(repair),{"implement"})
            self.assertTrue(send("known",ticket=repair["implement"],experiment=old)["known"])
            send("cancel")
        with sessions.issue(journal) as send:
            fresh=send("seek")
            self.assertTrue(fresh["opening"]["reused"])
            self.assertEqual(fresh["support"],0)
            self.assertTrue({p["checkpoint"] for p in start["pending"]}.isdisjoint(
                            p["checkpoint"] for p in fresh["pending"]))
            second=tickets(fresh)
            self.assertTrue(set(first.values()).isdisjoint(second.values()))
            self.assertFalse(journal.event.call_args.kwargs["fresh"])
            self.assertEqual(set(second),{"reproduce","implement"})
            repair=tickets(send("resume",ticket=second["implement"],value=False,experiment=new))
            self.assertEqual(second["reproduce"],repair["reproduce"])
            self.assertFalse(send("known",ticket=repair["implement"],experiment=old)["known"])
            self.assertTrue(send("known",ticket=repair["implement"],experiment=new)["known"])
            partial=send("resume",ticket=repair["implement"],value=True)
            self.assertEqual(tickets(partial),{"reproduce":second["reproduce"]})
            final=send("resume",ticket=second["reproduce"],value=True)
            self.assertEqual((final["status"],final["support"]),("completed",2))
            send("cancel")
