"""A single isolated policy picks two of three grants and a repair agent."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

import solve
from explore import Exploration
from policy_replay import replay
from projection import project_graph
from test_explore import Driver
from test_promotion import InspectTrees, git

SOURCE=(Path(__file__).parent.parent/"fixtures/questions.lain").read_text()
READINGS={"wide":"int(size(2,6)>5)","negative":"int(size(2,3)<0)","singleton":"size(3,3)"}
# Each repair has its own scripted operation. Only Lain assigns a job.
EDITS={"add":("hi - lo","hi - lo + 1"),"flip":("lo - hi","hi - lo + 1"),
       "reverse":("1 + (lo - hi)","1 + (hi - lo)"),"halve":("2 * (hi - lo)","(hi - lo)")}
CASES={"add":("hi - lo",0,0),"flip":("lo - hi",0,1),
       "reverse":("1 + (lo - hi)",1,0),"halve":("1 + 2 * (hi - lo)",1,1)}


class QuestionTrees(InspectTrees):
    def run_cli(self,arm,command):
        if command in READINGS:
            script="import runpy;size=runpy.run_path('count.py')['size'];raise SystemExit("+READINGS[command]+")"
            status=subprocess.run([sys.executable,"-I","-B","-c",script],cwd=arm.work,timeout=10).returncode
            self.lab["readers"].append((arm.work,command))
            return f"exit {status}\nPRIVATE {script}\n"
        if command in EDITS:
            source=arm.work/"count.py"
            source.write_text(source.read_text().replace(*EDITS[command]))
            return "exit 0\n"
        return super().run_cli(arm,command)


class QuestionTest(unittest.TestCase):
    def case(self,path,sessions,mode,*,audit=True):
        expression,first,second=CASES[mode]
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text(f"def size(lo, hi):\n    return {expression}\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],readers=[],overlap=threading.Barrier(1),release=threading.Event())
        actions={"reproduce":[{"probe":"check-inclusive"}],
                 "implement":[{"split":dict(source=SOURCE,tools={k:k for k in READINGS})}],
                 **{"implement/"+name:[{"command":name}] for name in EDITS}}
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),path.parent,path,driver,
                               journal,{},QuestionTrees,lambda *_:None,capacity=2,reserve=0)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        attempts=events("trial_start")
        relevant="wide" if first else "negative"
        self.assertFalse(events("rejected"))
        self.assertIn("probe:next",str(driver.calls[0]["messages"]))
        self.assertEqual({r["source"] for r in plans},{SOURCE})
        self.assertEqual([r["tool"] for r in attempts],["singleton",relevant])
        self.assertEqual([cmd for _,cmd in lab["readers"]],["singleton",relevant])
        self.assertEqual(len({work for work,_ in lab["readers"]}),2)
        self.assertEqual(len({r["experiment"] for r in attempts}),2)
        initial,followup,final=[r["state"] for r in plans]
        self.assertEqual(initial["trials"],[3,3,2])
        self.assertEqual(followup["trials"],[1,2] if first else [2,1])
        facts=[f["fact"] for f in events("shared") if f["fact"]["kind"]=="trial"]
        self.assertEqual([f["exit"] for f in facts],[first,second])
        ids=[f["id"] for f in facts]
        self.assertEqual(final["basis"],ids)
        self.assertEqual(followup["screen"],final["screen"][:1])
        self.assertEqual(final["screen"],[dict(id=ids[0],results=[-1,-1,1,1] if first else [1,1,-1,-1]),
                                          dict(id=ids[1],results=[-1,1] if second else [1,-1])])
        self.assertEqual(final["retained"][-1]["op"],"load")
        self.assertEqual(search.winner,"implement/"+mode)
        self.assertEqual(len(driver.calls),3)
        self.assertEqual(driver.calls[-1]["role"],search.winner)
        context=str(driver.calls[-1]["messages"])
        self.assertIn("Inherited untrusted strategy",context)
        for key in ["singleton",relevant]:
            self.assertIn("implement/"+key,context)
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        join,=events("join")
        self.assertEqual((join["support"],join["sha256"]),(2,events("check")[-1]["sha256"]))
        self.assertEqual([code for _,code in lab["checked"]],[1,0])
        graph,_=project_graph(path/"events.jsonl")
        self.assertFalse(any(word in json.dumps(graph) for word in
                             ("PRIVATE","count.py","check-inclusive","probe:next","Remove the extra factor")))
        if audit:
            checked=replay(path,sessions.channel)
            self.assertEqual((checked["winner"],checked["support"]),(join["sha256"],2))
        return graph,rows

    def test_select_questions(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs,self.decisions={},{}
        with solve.BridgeSessions(root) as sessions:
            for name in CASES:
                with self.subTest(case=name):
                    self.graphs[name],rows=self.case(root/name,sessions,name)
                    self.decisions[name]=[r["state"] for r in rows if r["kind"]=="plan" and "source" in r]
