"""Accumulate Lain revisions across author replies without repeating a losing edit."""
import json
from pathlib import Path
import tempfile
import threading
import unittest

import solve
from explore import Exploration
from policy_replay import replay
from projection import project_graph
from test_contrast import RangeTrees
from test_explore import Driver
from test_promotion import git

SOURCE=(Path(__file__).parent.parent/"fixtures/remember.lain").read_text()
RECURSIVE=SOURCE.replace("reuse-grants false","reuse-grants true")


class SignedTrees(RangeTrees):
    def run_cli(self,arm,command):
        if command=="decrement":
            file=arm.work/"count.py"
            file.write_text(file.read_text().rstrip()+" - 1\n")
            return "exit 0\n"
        return super().run_cli(arm,command)


class MemoryTest(unittest.TestCase):
    def case(self,path,sessions,expression,expected,*,reuse=False,audit=True):
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text(f"def size(lo, hi):\n    return {expression}\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],overlap=threading.Barrier(1),release=threading.Event())
        # Resubmit an identical menu on every request. Only the inherited
        # Lain rule can change the choice before a tool is launched.
        tools=dict(plus="increment",minus="decrement",distance="correct")
        source=RECURSIVE if reuse else SOURCE
        menu={"split":dict(source=source,tools=tools)}
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},menu]},menu,menu]}
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),path.parent,path,driver,
                               journal,{},SignedTrees,lambda *_:None,capacity=1,reserve=0)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        graph,_=project_graph(path/"events.jsonl")
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        attempts=len(expected)
        self.assertEqual(len(driver.calls),1 if reuse else attempts)
        self.assertEqual(len(plans),attempts if reuse else 2*attempts-1)
        self.assertFalse(events("rejected"))
        self.assertEqual([r["tool"] for r in events("trial_start")],expected)
        self.assertEqual(len({r["experiment"] for r in events("trial_start")}),attempts)
        self.assertEqual({r["seed"] for r in events("trial_start")},{""})
        self.assertEqual({r["source"] for r in plans},{source})
        self.assertEqual(plans[0]["prior"],[])
        self.assertIn("strategy:learn",driver.calls[0]["messages"][0]["content"])
        self.assertEqual([code for _,code in lab["checked"]],[1]*attempts+[0])
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),attempts+1)
        self.assertEqual(search.winner,"solver/"+expected[-1])
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertEqual(len(events("pruned")),attempts-1)
        receipts=events("receipt")
        self.assertEqual([r["value"] for r in receipts],[True]+[False]*(attempts-1)+[True])
        self.assertEqual(len({r["request"]["checkpoint"] for r in receipts[1:]}),1)
        self.assertEqual(len({r["request"]["ticket"] for r in receipts[1:]}),attempts)
        learned=[d for d in graph["details"] if "learnedFrom" in d]
        inherited=[d for d in graph["details"] if "inheritedFrom" in d]
        self.assertEqual(len(learned),attempts-1)
        self.assertEqual([d["inheritedFrom"] for d in inherited],
                         [] if reuse else [d["visibleAfter"] for d in learned])
        facts={r["fact"]["id"]:r["fact"] for r in events("shared")}
        for i,decision in enumerate(learned):
            update=plans[i+1 if reuse else 2*i+1]["state"]
            self.assertEqual([a["op"] for a in update["retained"]],["load"]+["rewrite"]*(2*i+2))
            fact=facts[update["basis"]]
            self.assertEqual((fact["kind"],fact["source"]),("refutation","solver/"+expected[i]))
            if reuse:
                self.assertEqual(update["waves"][0][0]["tool"],expected[i+1])
                self.assertNotIn("returned",decision["resumed"])
                self.assertEqual(events("planning")[i+1]["grants"],list(tools)[i+1:])
            else:
                self.assertEqual(update["waves"],[])
                self.assertEqual(plans[2*i+2]["prior"],update["retained"])
                message=driver.calls[i+1]["messages"][1]["content"]
                self.assertIn("Inherited untrusted strategy",message)
                self.assertIn("strategy:except",message)
                self.assertTrue(decision["resumed"]["returned"])
        self.assertFalse(any(word in json.dumps(graph) for word in
                             ("count.py","check-inclusive","strategy:except","strategy:learn","may-use")))
        join,=events("join")
        if audit:
            result=replay(path,sessions.channel)
            self.assertEqual((result["winner"],result["support"]),(join["sha256"],2))
        return graph,rows

    def test_remember(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        with solve.BridgeSessions(root) as sessions:
            for name,formula,tools in (("recursive","lo - hi",["plus","minus","distance"]),
                                       ("reversed","lo - hi",["plus","minus","distance"]),
                                       ("long","hi - lo + 2",["plus","minus"]),
                                       ("short","hi - lo",["plus"])):
                with self.subTest(case=name):
                    self.graphs[name],rows=self.case(root/name,sessions,formula,tools,reuse=name=="recursive")
                    if name=="reversed":
                        self.check_trace(rows,sessions.channel)

    def check_trace(self,rows,send):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for change in ("outside","receipt","prior","unrelated"):
                altered=json.loads(json.dumps(rows))
                plans=[r for r in altered if r["kind"]=="plan" and "source" in r]
                state=plans[1]["state"]
                if change=="outside":
                    state["basis"]=999
                elif change=="receipt":
                    altered.remove(next(r for r in altered if r["kind"]=="retained"))
                elif change=="prior":
                    plans[2]["prior"]=[]
                else:
                    # A different valid ID in the same briefing passes the
                    # projection boundary. Only replay can check the policy.
                    state["basis"]=next(r["id"] for r in plans[1]["observations"]["timeline"]
                                        if r["kind"]!="refutation")
                log.write_text("".join(json.dumps(e)+"\n" for e in altered))
                if change!="unrelated":
                    with self.assertRaisesRegex(ValueError,"learned strategy"):
                        project_graph(log)
                else:
                    project_graph(log)
                    try:
                        with self.assertRaisesRegex(ValueError,"Isolated strategy replay diverged"):
                            replay(log.parent,send)
                    finally:
                        send("cancel",scope="policy-replay")
