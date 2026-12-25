"""An isolated callback can keep watching unfinished siblings without a new edit."""
import json
from pathlib import Path
import tempfile
import threading
import unittest

import solve
from explore import Exploration
from policy_replay import replay
from projection import project_graph
from review import plan_watch, watch_scope
from test_combine import RacingTrees, SOURCE
from test_explore import Driver
from test_promotion import InspectTrees, git

WAIT=SOURCE.replace("(define wait-for-peer false)","(define wait-for-peer true)")
CASES=("during","later","wins","invalid")


class HeldTrees(RacingTrees):
    def check(self,command,patch=None):
        result=InspectTrees.check(self,command,patch)
        if patch and patch.read_bytes() in self.lab["proposals"]:
            name,_=self.lab["proposals"][patch.read_bytes()]
            if name!="combine":
                self.lab["verifiers"].wait(timeout=30)
                if name==self.lab["peer"] and not self.lab["release_peer"].wait(timeout=30):
                    raise AssertionError("The scheduled callback did not reach the peer")
        return result


class WatchJournal(solve.Journal):
    def __init__(self,path,lab):
        super().__init__(path)
        self.lab=lab

    def event(self,role,kind,**fields):
        result=super().event(role,kind,**fields)
        mode=self.lab["mode"]
        if mode=="during" and kind=="planning" and fields.get("resume"):
            self.lab["release_peer"].set()
        elif mode=="invalid" and kind=="rejected":
            self.lab["release_peer"].set()
        elif kind=="policy" and fields["operation"]=="dispatch":
            for offer in fields["output"].get("deferred",[]):
                if offer.get("watch",{}).get("carried") and offer.get("subject"):
                    self.lab["release_peer"].set()
        return result


class AwaitTest(unittest.TestCase):
    def test_scoped_reuse(self):
        state={"waves":[[{"id":"gauge"}]],"carry":["west"],"wake":["trial"],"continuation":True,
               "match":{"exit":0},"deadline":{"limit-ms":50,"drop":"west"}}
        offer={"watch":{"roles":["weather/east","weather/west"]},"signal":{"state":"evidence"}}
        scope=watch_scope(offer,3)
        watch=plan_watch("weather",state,7,90,scope)
        self.assertEqual(watch,{"roles":["weather/gauge","weather/west"],"carried":["weather/west"],
                               "since":3,"on":["trial"],"match":{"exit":0},"target":"weather/west",
                               "since-ms":90,"limit-ms":50})
        recent=watch_scope(dict(offer,watch=watch),7)
        with self.assertRaisesRegex(ValueError,"preceding group"):
            plan_watch("weather",dict(state,carry=["east"]),9,100,recent)
        for signal in ("settled","expired","waiting"):
            scope=watch_scope(dict(offer,signal={"state":signal}),3)
            with self.assertRaisesRegex(ValueError,"Invalid continued watch"):
                plan_watch("weather",state,7,90,scope)

    def check_trace(self,rows):
        plan=next(r for r in rows if "carry" in r.get("state",{}))
        call=next(r for r in rows if r["kind"]=="planning" and "observed-through" in r["observations"])
        offer=next(a for r in rows if r.get("operation")=="dispatch"
                   for a in r["output"]["agents"] if "carried" in a.get("watch",{}))
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for record,key,value,reason in (
                (call["observations"],"observed-through",True,"cursor"),
                (call["observations"],"observed-through",0,"cursor"),
                (plan["state"],"carry",["foreign"],"preceding group"),
                (plan["state"],"carry",["order","order"],"Invalid continued watch"),
                (plan["state"],"continuation",False,"Invalid continued watch"),
                (offer["watch"],"since",7,"Changed delegation"),
                (offer["watch"],"carried",["solver/endpoint"],"Changed delegation")):
                previous=record[key]
                try:
                    record[key]=value
                    log.write_text("".join(json.dumps(r)+"\n" for r in rows))
                    with self.assertRaisesRegex(ValueError,reason):
                        project_graph(log)
                finally:
                    record[key]=previous

    def case(self,path,sessions,mode,*,audit=True):
        peer="endpoint" if mode=="later" else "order"
        formula="lo - hi + 1" if mode=="wins" else "lo - hi"
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text(f"def size(lo, hi):\n    return {formula}\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],proposals={},overlap=threading.Barrier(1),
                 edits=threading.Barrier(2),verifiers=threading.Barrier(2),mode=mode,peer=peer,
                 release_peer=threading.Event(),release=threading.Event())
        tools={name:name for name in ("endpoint","order","combine")}
        source=WAIT.replace("(data:vector peer)",'(data:vector "other")') if mode=="invalid" else WAIT
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},
                              {"split":dict(source=source,tools=tools)}]}]}
        if mode=="invalid":
            actions["solver"].append({"command":"correct"})
        journal=WatchJournal(path,lab)
        with sessions.issue(journal) as bridge:
            driver=Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),path.parent,path,driver,
                               journal,{},HeldTrees,lambda *_:None,capacity=1,reserve=0)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        graph,_=project_graph(path/"events.jsonl")
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        asks=events("planning")
        attempts=events("trial_start")
        faults=[r for r in events("shared") if r["fact"]["kind"]=="refutation"]
        combine=mode in ("during","later")
        self.assertEqual(len(driver.calls),2 if mode=="invalid" else 1)
        self.assertIn("strategy:await",driver.calls[0]["messages"][0]["content"])
        self.assertEqual([r["tool"] for r in attempts],["endpoint","order"]+(["combine"] if combine else []))
        self.assertEqual(len({r["experiment"] for r in attempts}),len(attempts))
        self.assertEqual({r["seed"] for r in attempts},{""})
        self.assertEqual(len({v[1] for v in lab["proposals"].values()}),len(attempts))
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        join,=events("join")
        self.assertEqual((join["support"],join["sha256"]),(2,events("check")[-1]["sha256"]))
        self.assertEqual(search.winner,"solver/combine" if combine else "solver/order" if mode=="wins" else "solver")
        self.assertEqual(len(asks),3 if combine else 2)
        self.assertEqual([a["grants"] for a in asks[1:]],[["combine"]]*(len(asks)-1))
        if mode=="invalid":
            rejected,=events("rejected")
            self.assertIn("outside the preceding group",rejected["reason"])
            self.assertEqual(len(plans),1)
            self.assertFalse(events("retained"))
        else:
            self.assertFalse(events("rejected"))
            self.assertEqual(len(plans),len(asks))
            self.assertEqual(plans[1]["state"]["carry"],[peer])
            self.assertEqual(plans[1]["state"]["waves"],[])
            self.assertEqual([p["state"]["basis"] for p in plans[1:]],[f["fact"]["id"] for f in faults])
            self.assertEqual(len(faults),2 if combine else 1)
            self.assertEqual(len(events("pruned")),len(faults))
            self.assertEqual([r["value"] for r in events("receipt")],[True]+[False]*len(faults)+[True])
            self.assertEqual(len(lab["checked"]),1+len(attempts))
            continued=[d for d in graph["details"] if d.get("resumed",{}).get("carried")]
            self.assertEqual([d["resumed"]["carried"] for d in continued],[["solver/"+peer]])
            if mode!="during":
                held=[a for r in events("policy") for a in r["output"].get("deferred",[])
                      if a.get("watch",{}).get("carried")]
                self.assertTrue(any(a["subject"] and a["signal"]["state"]=="settled" for a in held))
            if combine:
                self.assertEqual(len(plans[2]["state"]["retained"]),5)
                self.assertEqual(plans[2]["state"]["retained"][:3],plans[1]["state"]["retained"])
                self.assertEqual(asks[2]["observations"]["observed-through"],faults[0]["fact"]["id"])
                self.assertLess(asks[1]["seconds"],faults[1]["seconds"])
                self.assertEqual(faults[1]["seconds"]<plans[1]["seconds"],mode=="during")
                self.assertLess(faults[1]["seconds"],asks[2]["seconds"])
                self.assertLess(asks[2]["seconds"],attempts[-1]["seconds"])
                if mode=="during":
                    self.check_trace(rows)
        if audit:
            checked=replay(path,sessions.channel)
            self.assertEqual((checked["winner"],checked["support"]),(join["sha256"],2))
        return graph,rows

    def test_existing_jobs(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        with solve.BridgeSessions(root) as sessions:
            for name in CASES:
                with self.subTest(case=name):
                    self.graphs[name],rows=self.case(root/name,sessions,name)
