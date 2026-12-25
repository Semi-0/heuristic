"""One unchanged planner across independent Git diagnostics and team sizes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest

import solve
from explore import Exploration
from policy_replay import replay
from projection import project_graph
from test_contrast import RangeTrees
from test_explore import Driver
from test_promotion import git

SOURCE=(Path(__file__).parent.parent/"fixtures/diagnostics.lain").read_text()
# Input, first report, capacity, winner. The planner never sees these expectations.
CASES={
    "early":("hi - lo","direction",1,"solver/adjust"),
    "later":("hi - lo","offset",1,"solver/adjust"),
    "team":("lo - hi","direction",2,"implement/rethink"),
    "solo":("lo - hi","direction",1,"solver"),
    "unknown":("hi - lo + 2","offset",1,"solver"),
    "refuted":("hi - lo + int(hi-lo > 2)","direction",1,"solver"),
    "swap":("lo - hi + 1","offset",2,"implement/swap"),
}


class SurveyTrees(RangeTrees):
    def run_cli(self,arm,command):
        if command not in ("offset","direction"):
            return super().run_cli(arm,command)
        question="size(3,3)" if command=="offset" else "int(size(2,3)>size(2,2))"
        script=f"import runpy;size=runpy.run_path('count.py')['size'];raise SystemExit({question})"
        result=subprocess.run([sys.executable,"-I","-B","-c",script],cwd=arm.work,timeout=10)
        self.lab["readers"].append((arm.work,command))
        self.lab["both"].wait(timeout=30)
        if command!=self.lab["first"]:
            # The second observation becomes available on a continued watch.
            # Otherwise hold it until cancellation, proving independent progress.
            if not self.lab["release"].wait(timeout=60):
                raise AssertionError("A slow sibling blocked the decision")
            self.lab["released"]=time.monotonic()-self.journal.start
        text=f"exit {result.returncode}\nPRIVATE {question}\n"
        arm.record(event="tool_response",output=text)
        return text


class SurveyJournal(solve.Journal):
    def event(self,role,kind,**fields):
        saved=super().event(role,kind,**fields)
        if kind=="plan" and fields["state"].get("carry"):
            self.lab["release"].set()
        return saved


class DiagnosisTest(unittest.TestCase):
    def case(self,path,sessions,mode,*,audit=True):
        expression,first,slots,winner=CASES[mode]
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text(f"def size(lo, hi):\n    return {expression}\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],readers=[],overlap=threading.Barrier(1),
                 both=threading.Barrier(2),release=threading.Event(),first=first)
        tools=dict(offset="offset",direction="direction",add="increment")
        plan={"split":dict(source=SOURCE,tools=tools)}
        probe={"probe":"check-inclusive"}
        repair={"command":"correct"}
        actions=({"solver":[{"alongside":[probe,plan]},repair]} if slots==1 else
                 {"reproduce":[probe],"implement":[plan],
                  "implement/rethink":[repair],"implement/swap":[repair]})
        journal=SurveyJournal(path)
        journal.lab=lab
        with sessions.issue(journal) as bridge:
            driver=Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),path.parent,path,driver,
                               journal,{},SurveyTrees,lambda *_:None,capacity=slots,reserve=0)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        attempts=events("trial_start")
        facts=[r["fact"] for r in events("shared")]
        readings=[r for r in facts if r["kind"]=="trial" and r["source"].split("/")[-1] in ("offset","direction")]
        wait=mode in ("later","solo","team")
        automatic=mode in ("early","later","refuted")
        expected=["offset","direction"]+(["add"] if automatic else [])
        self.assertFalse(events("rejected"))
        self.assertIn("strategy:screen",str(driver.calls[0]["messages"]))
        self.assertEqual({r["source"] for r in plans},{SOURCE})
        self.assertEqual([r["tool"] for r in attempts],expected)
        self.assertEqual(len({r["experiment"] for r in attempts}),len(expected))
        self.assertEqual(len({work for work,_ in lab["readers"]}),2)
        self.assertEqual(len(readings),2 if wait else 1)
        self.assertEqual(readings[0]["source"].split("/")[-1],first)
        self.assertEqual(sum("carry" in r["state"] for r in plans),int(wait))
        self.assertEqual(len(plans),2+int(wait)+int(mode=="refuted"))
        self.assertEqual(search.winner,winner)
        self.assertEqual(len(driver.calls),slots+int(not automatic or mode=="refuted"))
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        join,=events("join")
        self.assertEqual((join["support"],join["sha256"]),(2,events("check")[-1]["sha256"]))
        self.assertEqual([r["value"] for r in events("receipt")],
                         [True,False,True] if mode=="refuted" else [True,True])
        self.assertEqual([code for _,code in lab["checked"]],[1,1,0] if mode=="refuted" else [1,0])
        decision=plans[1+int(wait)]["state"]
        expected_results={"early":[[1,-1,-1]],"later":[[1,1,-1],[1,-1]],
                          "solo":[[-1,1,1],[1,-1]],"team":[[-1,1,1],[1,-1]],
                          "refuted":[[1,-1,-1]],"swap":[[-1,-1,1]],"unknown":[[-1,-1,-1]]}
        self.assertEqual(decision["screen"],[dict(id=r["id"],results=results)
            for r,results in zip(readings,expected_results[mode],strict=True)])
        if wait:
            self.assertEqual(plans[1]["state"]["screen"],decision["screen"][:1])
        if mode=="unknown":
            self.assertNotIn("retained",decision)
            self.assertEqual(decision["waves"],[])
        else:
            ids=[f["id"] for f in readings]
            self.assertEqual(decision["basis"],ids if wait else ids[0])
            self.assertEqual(len(decision["retained"]),1 if automatic else 5 if mode=="swap" else 3)
        if slots==2:
            call=next(c for c in driver.calls if c["role"]==winner)
            self.assertIn("Inherited untrusted strategy",str(call["messages"]))
            self.assertIn(readings[0]["source"],str(call["messages"]))
        if mode=="refuted":
            fault,=[r for r in facts if r["kind"]=="refutation"]
            self.assertEqual(plans[-1]["state"]["basis"],fault["id"])
            self.assertEqual(plans[-1]["state"]["retained"][-1],
                             {"name":"repair","op":"rewrite","source":"(define repair :none\n)"})
            _,failed,retry=events("receipt")
            self.assertEqual(failed["request"]["checkpoint"],retry["request"]["checkpoint"])
            self.assertNotEqual(failed["request"]["ticket"],retry["request"]["ticket"])
        if wait:
            self.assertLess(lab["released"],join["seconds"])
        else:
            self.assertGreater(lab["released"],join["seconds"])
        graph,_=project_graph(path/"events.jsonl")
        self.assertFalse(any(word in json.dumps(graph) for word in
                             ("PRIVATE","count.py","check-inclusive","strategy:predict","Reverse subtraction")))
        if audit:
            checked=replay(path,sessions.channel)
            self.assertEqual((checked["winner"],checked["support"]),(join["sha256"],2))
        return graph,rows

    def check_trace(self,rows,send):
        plan=next(r for r in rows if r["kind"]=="plan" and len(r["state"].get("screen",[]))==2)
        state=plan["state"]
        first,last=state["screen"]
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            def write(trace):
                changed=dict(plan,state=dict(state,screen=trace))
                log.write_text("".join(json.dumps(changed if r is plan else r)+"\n" for r in rows))
            for trace in ([],[first,first],[first,dict(last,id=9999)],[first,dict(last,results=[1])],
                          [dict(first,results=[True])],[dict(first,results=[3])],
                          [dict(first,results=[1]*13)],[dict(first,note="PRIVATE")]):
                write(trace)
                with self.assertRaisesRegex(ValueError,"Invalid hypothesis"):
                    project_graph(log)
            # A different prediction with the same width and evidence must
            # fail re-execution even though its public shape is plausible.
            write([first,dict(last,results=last["results"][::-1])])
            project_graph(log)
            try:
                with self.assertRaisesRegex(ValueError,"Isolated strategy replay diverged"):
                    replay(log.parent,send)
            finally:
                send("cancel",scope="policy-replay")

    def test_partial_evidence(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        with solve.BridgeSessions(root) as sessions:
            for name in CASES:
                with self.subTest(case=name):
                    self.graphs[name],rows=self.case(root/name,sessions,name)
                    if name=="later":
                        self.check_trace(rows,sessions.channel)
