"""One Lain policy comparison, two predictions, independent Git verification."""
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

SOURCE=(Path(__file__).parent.parent/"fixtures/contrast.lain").read_text()


class RangeTrees(InspectTrees):
    """Fixed test operations. Only the Lain source chooses interventions."""
    def run_cli(self,arm,command):
        if command=="measure":
            case="import runpy;raise SystemExit(runpy.run_path('count.py')['size'](3,3))"
            code=subprocess.run([sys.executable,"-I","-B","-c",case],
                                cwd=arm.work,timeout=10,check=False).returncode
            return f"exit {code}\n"
        if command=="increment":
            file=arm.work/"count.py"
            file.write_text(file.read_text().rstrip()+" + 1\n")
            return "exit 0\n"
        return super().run_cli(arm,command)


class ContrastTest(unittest.TestCase):
    def case(self,path,sessions,expression,reading,expected):
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text(f"def size(lo, hi):\n    return {expression}\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],overlap=threading.Barrier(1),release=threading.Event())
        tools=dict(read="measure",add="increment",replace="correct")
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},
                                         {"split":dict(source=SOURCE,tools=tools)}]}]}
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),path.parent,path,driver,
                               journal,{},RangeTrees,lambda *_:None,capacity=1,reserve=0)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        graph,_=project_graph(path/"events.jsonl")
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        sample,=[r["fact"] for r in events("shared") if r["fact"]["source"]=="solver/sample"
                 and r["fact"]["kind"]=="trial"]
        self.assertEqual(sample["exit"],reading)
        self.assertEqual(len(driver.calls),1)
        self.assertIn("compare",events("model_request")[0]["briefing"]["guide"])
        self.assertEqual([r["tool"] for r in events("trial_start")],["read",*expected])
        self.assertEqual(len(plans),1+len(expected))
        self.assertEqual(plans[1]["state"]["inputs"],[sample["id"]]*2)
        comparison,=[d for d in graph["details"] if "trialInputs" in d]
        a,b=comparison["trialInputs"]
        self.assertEqual(a,b)
        report,=[d for d in graph["details"] if d["visibleAfter"]==a["origin"]]
        self.assertEqual((report["owner"],report["exit"]),("solver/sample",reading))
        self.assertEqual([d["retainedOps"] for d in graph["details"] if "retainedOps" in d],
                         [["load"] if label=="add" else ["load","rewrite"] for label in expected])
        for plan,label in zip(plans[1:],expected):
            self.assertEqual([a["op"] for a in plan["state"]["retained"]],
                             ["load"] if label=="add" else ["load","rewrite"])
        self.assertEqual(search.winner,"solver/adjust" if expected[-1]=="add" else "solver/normalize")
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertIn(b"+    return hi - lo + 1",search.candidate.read_bytes())
        self.assertEqual([code for _,code in lab["checked"]],[1]*len(expected)+[0])
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),len(lab["checked"]))
        join,=events("join")
        self.assertEqual(join["support"],2)
        if len(expected)==2:
            first,failed,repair=events("receipt")
            self.assertEqual([r["value"] for r in (first,failed,repair)],[True,False,True])
            self.assertEqual(failed["request"]["checkpoint"],repair["request"]["checkpoint"])
            self.assertEqual(repair["request"]["kind"],"repair")
            self.assertLess(failed["seconds"],events("planning")[-1]["seconds"])
            self.assertEqual(events("planning")[-1]["grants"],["replace"])
        self.assertFalse(any(word in json.dumps(graph) for word in
                             ("count.py","check-inclusive","return hi","Add one endpoint","strategy:instrument")))
        result=replay(path,sessions.channel)
        self.assertEqual((result["winner"],result["support"]),(join["sha256"],2))
        if len(expected)==2:
            self.check_trace(rows,sessions.channel)
        return graph

    def check_trace(self,rows,send):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for change in ("input","operation","lineage"):
                altered=json.loads(json.dumps(rows))
                state=next(r["state"] for r in altered if r["kind"]=="plan" and "inputs" in r["state"])
                if change=="input":
                    state["inputs"][1]=999
                elif change=="operation":
                    state["retained"][0]["op"]="tell"
                else:
                    state["retained"][0]["source"]+=" "
                log.write_text("".join(json.dumps(e)+"\n" for e in altered))
                if change!="lineage":
                    with self.assertRaisesRegex(ValueError,"Invalid trial input|Invalid retained source"):
                        project_graph(log)
                else:
                    try:
                        with self.assertRaisesRegex(ValueError,"Isolated strategy replay diverged"):
                            replay(log.parent,send)
                    finally:
                        send("cancel",scope="policy-replay")

    def test_compare(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        with solve.BridgeSessions(root) as sessions:
            for name,formula,sample,tools in (("short","hi - lo",0,["add"]),
                                               ("long","hi - lo + 2",2,["replace"]),
                                               ("reversed","lo - hi",0,["add","replace"])):
                with self.subTest(case=name):
                    self.graphs[name]=self.case(root/name,sessions,formula,sample,tools)
