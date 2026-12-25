"""Queue an authorized fallback without another model or planning turn."""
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
from test_combine import RacingTrees
from test_explore import Driver
from test_promotion import InspectTrees, git

SOURCE=(Path(__file__).parent.parent/"fixtures/hedge.lain").read_text()
NOW=SOURCE.replace("(define delay-cap 10000)","(define delay-cap 0)")
CALLBACK=SOURCE.split("(define delay-cap")[0]+"""(define accepted (all-goals endpoint-job order-job))
(define wake-on (data:vector "refutation"))
(define on-wake
  (network [events budget]
    (if (data:empty? ((feed:matching (data:record :kind "refutation")) events))
      strategy:yield (strategy:continue both (data:vector)))))
"""
CASES=("after","paced","wins","now","callback")


class GateJournal(solve.Journal):
    def event(self,role,kind,**fields):
        saved=super().event(role,kind,**fields)
        if kind=="policy" and fields["operation"]=="dispatch":
            for entry in fields["output"].get("gates",[]):
                if entry["facts"] and entry["state"]=="waiting":
                    self.lab["pending"].set()
        return saved


class GateTrees(RacingTrees):
    def check(self,command,patch=None):
        lab=self.lab
        result=InspectTrees.check(self,command,patch)
        if not patch:
            return result
        name,_=lab["proposals"][patch.read_bytes()]
        if name!="combine":
            lab["verifiers"].wait(timeout=30)
        if name=="order":
            if lab["mode"] in ("paced","now","callback"):
                if not self.tools.current.stop.wait(timeout=45):
                    raise AssertionError("A held check prevented the fallback from running")
                lab["stopped"]=time.monotonic()-self.journal.start
            elif not lab["pending"].wait(timeout=30):
                raise AssertionError("The first failure did not start a timer")
        return result


class HedgeTest(unittest.TestCase):
    def check_trace(self,rows,send):
        wait,*_,release=[r for r in rows if r.get("operation")=="dispatch"
                         and any(n["facts"] for n in r["output"].get("gates",[]))]
        one,=wait["output"]["gates"]
        two,=release["output"]["gates"]
        rule,=[o["gate"] for o in wait["inputs"]["board"]["offers"] if "gate" in o]
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for record,key,value,reason in (
                (one,"sample",0,"Invalid tool activation"),
                (one,"facts",[True],"Invalid tool activation"),
                (one,"grace-ms",one["grace-ms"]+1,"Invalid tool activation"),
                (one,"state","settled","Unfinished tool verification"),
                (one,"state","expired","Invalid tool activation"),
                (two,"facts",two["facts"][::-1],"Invalid tool activation"),
                (two,"facts",two["facts"][:1]*2,"Invalid tool activation"),
                (release["output"],"gates",[],"Missing tool gate decision"),
                (wait["output"],"alarm-ms",0,"Invalid tool activation"),
                (rule,"grace-ms",0,"Changed tool gate")):
                previous=record[key]
                try:
                    record[key]=value
                    log.write_text("".join(json.dumps(r)+"\n" for r in rows))
                    with self.assertRaisesRegex(ValueError,reason):
                        project_graph(log)
                    if record is rule:
                        try:
                            with self.assertRaisesRegex(ValueError,"Changed tool activation rule"):
                                replay(log.parent,send)
                        finally:
                            send("cancel",scope="policy-replay")
                finally:
                    record[key]=previous

    def case(self,path,sessions,mode,*,audit=True):
        repo=path/"source"
        repo.mkdir(parents=True)
        formula="lo - hi + 1" if mode=="wins" else "lo - hi"
        git(repo,"init","-q")
        (repo/"count.py").write_text(f"def size(lo, hi):\n    return {formula}\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],proposals={},overlap=threading.Barrier(1),
                 edits=threading.Barrier(2),verifiers=threading.Barrier(2),mode=mode,
                 pending=threading.Event(),release=threading.Event())
        tools={name:name for name in ("endpoint","order","combine")}
        source={"now":NOW,"callback":CALLBACK}.get(mode,SOURCE)
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},
                              {"split":dict(source=source,tools=tools)}]}]}
        journal=GateJournal(path)
        journal.lab=lab
        with sessions.issue(journal) as bridge:
            driver=Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),path.parent,path,driver,
                               journal,{},GateTrees,lambda *_:None,capacity=1,reserve=0)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        attempts=events("trial_start")
        faults=[r for r in events("shared") if r["fact"]["kind"]=="refutation"]
        combine=mode!="wins"
        self.assertEqual(len(driver.calls),1)
        self.assertIn("schedule:hedge",driver.calls[0]["messages"][0]["content"])
        self.assertEqual(len(events("planning")),2 if mode=="callback" else 1)
        self.assertEqual(len(plans),len(events("planning")))
        self.assertFalse(events("rejected"))
        self.assertEqual([r["tool"] for r in attempts],["endpoint","order"]+(["combine"] if combine else []))
        self.assertEqual(len({r["experiment"] for r in attempts}),len(attempts))
        self.assertEqual({r["seed"] for r in attempts},{""})
        self.assertEqual(len({v[1] for v in lab["proposals"].values()}),len(attempts))
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        join,=events("join")
        self.assertEqual((join["support"],join["sha256"]),(2,events("check")[-1]["sha256"]))
        self.assertEqual(search.winner,"solver/combine" if combine else "solver/order")
        self.assertEqual(len(faults),2 if mode=="after" else 1)
        self.assertEqual(len(events("pruned")),len(faults))
        self.assertEqual([r["value"] for r in events("receipt")],[True]+[False]*len(faults)+[True])
        self.assertEqual(len(lab["checked"]),1+len(attempts))
        gates=[(g,r["inputs"]["board"]["now-ms"],r["output"]["alarm-ms"])
               for r in events("policy") for g in r["output"].get("gates",[]) if g["facts"]]
        self.assertEqual(bool(gates),mode!="callback")
        first=int(faults[0]["seconds"]*1000)
        sample=next(r for r in events("shared") if r["fact"]["kind"]=="trial"
                    and r["target"]==faults[0]["target"])
        grace=0 if mode=="now" else min(10000,first-int(sample["seconds"]*1000))
        for g,now,alarm in gates:
            self.assertEqual(g["sample"],sample["fact"]["id"])
            self.assertEqual(g["grace-ms"],grace)
            if g["state"]=="waiting":
                self.assertEqual(alarm,first+grace)
                self.assertLess(now,alarm)
        if gates:
            last,now,_=gates[-1]
            self.assertEqual(last["facts"],[f["fact"]["id"] for f in faults])
        if mode in ("paced","now","callback"):
            if gates:
                self.assertEqual(last["state"],"expired")
                self.assertGreaterEqual(now,first+grace)
            else:
                self.assertIsInstance(plans[1]["reused"],bool)
                self.assertEqual(events("planning")[-1]["grants"],["combine"])
                self.assertLess(faults[0]["seconds"],events("planning")[-1]["seconds"])
            self.assertGreater(lab["stopped"],join["seconds"])
            self.assertEqual([r["target"] for r in events("check_superseded")],["solver/order"])
        else:
            self.assertTrue(lab["pending"].is_set())
            self.assertEqual(last["state"],"matched" if combine else "waiting")
        graph,_=project_graph(path/"events.jsonl")
        if audit:
            checked=replay(path,sessions.channel)
            self.assertEqual((checked["winner"],checked["support"]),(join["sha256"],2))
        return graph,rows

    def test_scheduling(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        with solve.BridgeSessions(root) as sessions:
            for name in CASES:
                with self.subTest(case=name):
                    self.graphs[name],rows=self.case(root/name,sessions,name)
                    if name=="after":
                        self.check_trace(rows,sessions.channel)
