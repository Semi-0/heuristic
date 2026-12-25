"""Parallel Git proposals with delayed results, no external inference or tools."""
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest

import solve
from explore import Exploration
from policy_replay import replay
from projection import project_graph
from test_explore import Driver
from test_promotion import InspectTrees, git

SOURCE=(Path(__file__).parent.parent/"fixtures/combine.lain").read_text()
SERIAL=SOURCE.replace("(define parallel true)","(define parallel false)")
# (seed, held verdict, expected winner, total refutations)
CASES={
    "both":("lo - hi",None,"combine",2),
    "pending":("lo - hi","order","combine",1),
    "endpoint":("hi - lo","endpoint","endpoint",1),
    "order":("lo - hi + 1","order","order",1),
    "early":("hi - lo","order","endpoint",0),
    "serial":("lo - hi",None,"combine",2),
}


class RacingTrees(InspectTrees):
    """Barriers establish overlap. A stop signal releases the losing verifier."""
    def experiment(self,role,command,patch):
        with self.checkout(patch,role) as child:
            file=child.work/"count.py"
            raw=file.read_text()
            if command=="endpoint":
                file.write_text(raw.rstrip()+" + 1\n")
            elif command=="order":
                original="hi - lo" if "hi - lo" in raw else "lo - hi"
                file.write_text(raw.replace(original,"lo - hi" if original=="hi - lo" else "hi - lo"))
            else:
                assert command=="combine"
                file.write_text("def size(lo, hi):\n    return (hi - lo) + 1\n")
            diff=git(child.work,"diff","--binary","--full-index",self.task["base_commit"],"--")
            self.lab["proposals"][diff]=(command,child.work)
            if command!="combine":
                self.lab["edits"].wait(timeout=30)
            return "exit 0\n",diff

    def check(self,command,patch=None):
        lab=self.lab
        if not patch:
            return super().check(command)
        name,_=lab["proposals"][patch.read_bytes()]
        if name=="combine":
            lab["combined"].set()
        result=super().check(command,patch)
        lab["outcomes"][name]=result[0]
        if name!="combine":
            lab["verifiers"].wait(timeout=30)
        if name==lab["delayed"] and lab["mode"] in ("endpoint","order"):
            if not lab["combined"].wait(timeout=40):
                raise AssertionError("The continuation waited for the other verifier")
        if name==lab["cancel"]:
            if not self.tools.current.stop.wait(timeout=45):
                raise AssertionError("An outstanding check blocked verification")
            lab["stopped"]=(name,time.monotonic()-self.journal.start)
        return result


class CombineTest(unittest.TestCase):
    def case(self,path,sessions,mode,*,audit=True):
        formula,delayed,winner,count=CASES[mode]
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text(f"def size(lo, hi):\n    return {formula}\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        serial=mode=="serial"
        source=SERIAL if serial else SOURCE
        width=1 if serial else 2
        lab=dict(checked=[],private=[],proposals={},outcomes={},overlap=threading.Barrier(1),
                 edits=threading.Barrier(width),verifiers=threading.Barrier(width),combined=threading.Event(),
                 delayed=delayed,mode=mode,cancel="combine" if delayed==winner else delayed,
                 release=threading.Event())
        tools={name:name for name in ("endpoint","order","combine")}
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},
                              {"split":dict(source=source,tools=tools)}]}]}
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),path.parent,path,driver,
                               journal,{},RacingTrees,lambda *_:None,capacity=1,reserve=0)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        graph,_=project_graph(path/"events.jsonl")
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        attempts=events("trial_start")
        faults=[r["fact"] for r in events("shared") if r["fact"]["kind"]=="refutation"]
        self.assertEqual(len(faults),count)
        self.assertEqual(len(driver.calls),1)
        self.assertIn("strategy:learn-each",driver.calls[0]["messages"][0]["content"])
        self.assertFalse(events("rejected"))
        revisions=count if serial else int(count>0)
        self.assertEqual(len(plans),1+revisions)
        self.assertEqual({r["source"] for r in plans},{source})
        self.assertEqual([r["tool"] for r in attempts],["endpoint","order"]+(["combine"] if count else []))
        self.assertEqual({r["seed"] for r in attempts},{""})
        self.assertEqual(len({r["experiment"] for r in attempts}),len(attempts))
        self.assertEqual(len({v[1] for v in lab["proposals"].values()}),len(attempts))
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),len(attempts)+1)
        self.assertEqual(len(lab["checked"]),len(attempts)+1)
        self.assertTrue(lab["outcomes"][winner])
        self.assertEqual(search.winner,"solver/"+winner)
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        if serial:
            self.assertLess(events("check")[0]["seconds"],attempts[1]["seconds"])
            self.assertEqual(events("planning")[1]["grants"],["order","combine"])
        else:
            self.assertLess(attempts[1]["seconds"],events("candidate")[0]["seconds"])
        self.assertEqual(len(events("pruned")),count)
        self.assertEqual(len(events("check")),count+1)
        self.assertEqual(len({r["test"] for r in events("check")}),1)
        self.assertEqual([r["value"] for r in events("receipt")],[True]+[False]*count+[True])
        self.assertEqual(len({r["request"]["ticket"] for r in events("receipt")}),count+2)
        self.assertEqual(len({r["request"]["checkpoint"] for r in events("receipt")[1:]}),1)
        join,=events("join")
        self.assertEqual((join["support"],join["sha256"]),(2,events("check")[-1]["sha256"]))
        learned=[d for d in graph["details"] if "learnedFrom" in d]
        self.assertEqual(len(learned),revisions)
        if count:
            self.assertEqual(events("planning")[-1]["grants"],["combine"])
            state=plans[-1]["state"]
            ids=[f["id"] for f in faults]
            self.assertEqual([p["state"]["basis"] for p in plans[1:]],
                             ids if serial or count==1 else [ids])
            self.assertEqual([a["op"] for a in state["retained"]],["load"]+["rewrite"]*2*count)
            for i,fact in enumerate(faults):
                self.assertIn(":edit :"+fact["source"].split("/")[-1],state["retained"][2*i+2]["source"])
            facts=[d for d in graph["details"] if d.get("fact")=="refutation"]
            where=[d["visibleAfter"] for d in facts]
            self.assertEqual([d["learnedFrom"] for d in learned],
                             where if serial or count==1 else [where])
            self.assertLess(events("receipt")[-2]["seconds"],events("planning")[-1]["seconds"])
            self.assertLess(events("planning")[-1]["seconds"],attempts[-1]["seconds"])
        if delayed:
            lost,=events("check_superseded")
            self.assertEqual(lost["target"],"solver/"+lab["cancel"])
            self.assertEqual(lab["stopped"][0],lab["cancel"])
            self.assertGreater(lab["stopped"][1],join["seconds"])
            self.assertNotIn(lost["experiment"],[r["experiment"] for r in events("check")])
        self.assertFalse(any(word in json.dumps(graph) for word in
                             ("count.py","check-inclusive","eligible-edit","strategy:learn-each")))
        if audit:
            checked=replay(path,sessions.channel)
            self.assertEqual((checked["winner"],checked["support"]),(join["sha256"],2))
        return graph,rows

    def test_concurrent_learning(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        with solve.BridgeSessions(root) as sessions:
            for name in CASES:
                with self.subTest(case=name):
                    self.graphs[name],rows=self.case(root/name,sessions,name)
                    if name=="both":
                        self.check_trace(rows,sessions.channel)

    def check_trace(self,rows,send):
        state=next(r["state"] for r in rows if r["kind"]=="plan" and "basis" in r["state"])
        ids=state["basis"]
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            def change(value):
                record=dict(state,basis=value)
                log.write_text("".join(json.dumps(dict(r,state=record) if r.get("state") is state else r)+"\n"
                                       for r in rows))
            for value in ([],ids[:1],ids+ids,[ids[0],True],[ids[0],999],[ids[0],{}]):
                change(value)
                with self.assertRaisesRegex(ValueError,"learned strategy"):
                    project_graph(log)
            # Both IDs were available. Only re-evaluating the strategy
            # can establish the order used to build the revised policy.
            change(ids[::-1])
            project_graph(log)
            try:
                with self.assertRaisesRegex(ValueError,"Isolated strategy replay diverged"):
                    replay(log.parent,send)
            finally:
                send("cancel",scope="policy-replay")
