"""Use real concurrent subprocess results as inputs to a saved Lain network."""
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
from projection import controller_source, project_graph
from review import guide_lengths, trial_outcome
from test_explore import Driver
from test_promotion import InspectTrees, SelectedPolicy, git


SOURCE=(Path(__file__).parent.parent/"fixtures/diagnose.lain").read_text()
ROUTE=(Path(__file__).parent.parent/"fixtures/route-trials.lain").read_text()


def source_for(mode):
    if mode=="any":
        return SOURCE.replace("(wake:exit 1)",'(data:vector "trial")')
    if mode=="sibling":
        return SOURCE.split("(define accepted")[0]+"""
            (define fix (job "correct" (data:vector) (data:vector "patch") "Repair the inclusive count"))
            (define accepted (all-goals survey
              (schedule:listen-for fix (data:vector "sign" "edge") (wake:exit 1))))
            (define wake-on (data:vector "refutation"))"""
    return SOURCE


class Ordered(Driver):
    """Release the second tool only after dispatch considered the first."""
    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="dispatch" and any(f["kind"]=="trial" for f in kw["board"]["inbox"]["facts"]):
            self.lab["considered"].set()
        return response


class RangeTests(InspectTrees):
    def run_cli(self,arm,command):
        if command not in ("positive","singleton","nonnegative"):
            return super().run_cli(arm,command)
        self.lab["readers"].append((arm.work,command))
        self.lab["together"].wait(timeout=30)
        early=self.lab["early"]
        if (command=="positive")==early:
            gate="release" if early else "considered"
            if not self.lab[gate].wait(timeout=45):
                raise AssertionError("Waiting for both results before dispatch")
        expr={"positive":"size(2,6)>0","singleton":"size(3,3)==1","nonnegative":"size(3,3)>=0"}[command]
        program="import runpy;size=runpy.run_path('count.py')['size'];assert "+expr
        result=subprocess.run([sys.executable,"-I","-B","-c",program],cwd=arm.work,
                              capture_output=True,timeout=10)
        self.lab["codes"][command]=result.returncode
        result=f"exit {result.returncode}\nPRIVATE {expr}\nexit 1\n"
        arm.record(event="tool_response",output=result)
        return result


class OutcomeTest(unittest.TestCase):
    def case(self,root,sessions,name,mode,*,audit=True,edition=None,route=False):
        path=root/name
        path.mkdir()
        repo=path/"source"
        repo.mkdir()
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(early=mode=="early",release=threading.Event(),considered=threading.Event(),
                 readers=[],checked=[],private=[],codes={},together=threading.Barrier(2),
                 overlap=threading.Barrier(1))
        source=ROUTE if route else source_for(mode)
        if route:
            self.assertIn(mode,("filtered","early","miss"))
        grants=dict(sign="positive",edge="nonnegative" if mode=="miss" else "singleton",apply="correct")
        actions={"reproduce":[{"probe":"check-inclusive"}],
                 "implement":[{"split":dict(source=source,tools=grants)}],
                 "implement/correct":[{"command":"correct"}]}
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=Ordered(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},RangeTests,lambda *_:None,capacity=3,reserve=0)
            if edition is not None:
                search.send=SelectedPolicy(search.send,edition)
            search.run()
        self.assertEqual(len({folder for folder,_ in lab["readers"]}),2)
        self.assertEqual(lab["codes"],{"positive":0,grants["edge"]:int(mode!="miss")})
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertCountEqual([status for _,status in lab["checked"]],[1,0])
        self.assertEqual(search.winner,"implement/correct")
        self.assertEqual(search.state["support"],2)
        automatic=mode in ("filtered","early")
        self.assertEqual(len(driver.calls),2 if automatic else 3)
        self.assertEqual(search.trials,3 if automatic else 2)
        self.assertTrue(all("wake:exit" in c["messages"][0]["content"] for c in driver.calls[:2]))
        records=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        if route:
            self.assertTrue(all("route:using" in c["messages"][0]["content"] for c in driver.calls[:2]))
        for event in records:
            if event.get("operation")=="dispatch":
                for offer in event["output"]["agents"]:
                    packet=offer["briefing"]
                    if packet.get("continuation")=="invoke":
                        self.assertNotIn("guide",packet)
                    elif "guide" in packet:
                        names=[s["id"] for s in packet["guide"]]
                        self.assertEqual(len(names),len(set(names)))
                        self.assertEqual("history" in names,bool(packet.get("timeline")))
                        self.assertEqual("tools" in names,bool(packet.get("experiments")))
                        self.assertEqual("delegation" in names,packet["split"])
                        self.assertEqual("revision" in names,packet["revise"])
        readings=[r for r in records if r["kind"]=="shared" and r["target"] in ("implement/sign","implement/edge")]
        self.assertEqual([r["fact"]["exit"] for r in readings],
                         [1] if mode=="early" else [0,int(mode!="miss")])
        starts=[r for r in records if r["kind"]=="trial_start"]
        self.assertLess(starts[1]["seconds"],readings[0]["seconds"])
        join,=[r for r in records if r["kind"]=="join"]
        self.assertLess(join["seconds"],lab["released_at"]-journal.start)
        if mode!="sibling":
            resume,=[r for r in records if r.get("resume")]
            codes=[r["exit"] for r in resume["observations"]["timeline"] if r["kind"]=="trial"]
            self.assertEqual(codes,[0] if mode=="any" else [r["fact"]["exit"] for r in readings])
            self.assertEqual(resume["grants"],["apply"])
        else:
            self.assertIn("from implement/edge (trial)",driver.calls[-1]["messages"][1]["content"])
        graph,_=project_graph(path/"events.jsonl")
        if route:
            private,_=project_graph(path/"events.jsonl",private_source=True)
            guide=next(r["output"]["agents"][0]["briefing"]["guide"] for r in records
                       if r.get("operation")=="dispatch" and r["output"]["agents"])
            # Use the exact edition delivered in this journal, including
            # sections selected for a saved callback or an isolated trial.
            library=private["flows"][0]["scheduler"]
            for section in guide:
                self.assertIn(section["text"],library.replace('\\"','"'))
                self.assertNotIn(json.dumps(section["text"])[1:-1],json.dumps(graph))
            self.assertNotIn("(guide:section ",json.dumps(graph))
            self.assertIn("(guide:section ",library)
            self.assertIn(ROUTE,[f.get("authored") for f in private["flows"]])
        for token in ("PRIVATE","count.py","check-inclusive",search.candidate.stem):
            self.assertNotIn(token,json.dumps(graph))
        actor=search.winner if mode=="sibling" else "implement"
        signal=next(d["wake"] for d in graph["details"] if d.get("wake") and
                    d["owner"]==actor and d["scheduling"]=="selected")
        self.assertEqual(signal.get("exit"),None if mode=="any" else 1)
        if mode=="miss":
            self.assertEqual(signal["state"],"settled")
        else:
            trigger=next(d for d in graph["details"] if d["visibleAfter"]==signal["origin"])
            self.assertEqual(trigger["exit"],0 if mode=="any" else 1)
        if audit:
            self.assertEqual(replay(path,sessions.channel)["winner"],search.candidate.stem)
            if mode=="filtered":
                self.check_integrity(path,sessions.channel)
                if route:
                    self.check_guides(path,sessions.channel)
        return graph,search.candidate.stem

    def test_composed_routes(self):
        with tempfile.TemporaryDirectory() as tmp, solve.BridgeSessions(Path(tmp)) as sessions:
            self.guides={}
            winners=set()
            for name in ("original","filtered","early","miss"):
                old=name=="original"
                graph,patch=self.case(Path(tmp),sessions,name,"filtered" if old else name,
                                      edition=17 if old else None,route=not old)
                self.guides[name]=graph
                winners.add(patch)
                requests=[d["context"] for d in graph["details"] if "context" in d]
                self.assertEqual(len(requests),3 if name=="miss" else 2)
                self.assertTrue(all(("guide" in r)!=old for r in requests))
            self.assertEqual(len(winners),1)

    def check_guides(self,path,channel):
        original=(path/"events.jsonl").read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for change in ("missing","length","order"):
                events=list(map(json.loads,original))
                packet=next(e["briefing"] for e in events if e["kind"]=="model_request")
                guide=packet["guide"]
                if change=="missing":
                    del packet["guide"]
                elif change=="length":
                    guide["verification"]+=1
                else:
                    packet["guide"]=dict(reversed(guide.items()))
                log.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,"Changed instruction guide"):
                    project_graph(log)
                try:
                    with self.assertRaisesRegex(ValueError,"Changed or missing model briefing|Changed instruction order"):
                        replay(log.parent,channel)
                finally:
                    channel("cancel",scope="policy-replay")

    def test_instruction_sections(self):
        row=dict(id="opening",text="A → B")
        self.assertEqual(guide_lengths([row]),{"opening":6})
        for guide in ([],[row,row],[dict(row,text="")],[dict(row,id="bad name")],
                      [dict(row,text="x"*8193)],[dict(row,other=True)]):
            with self.assertRaisesRegex(ValueError,"Invalid instruction"):
                guide_lengths(guide)

    def test_instruction_catalog(self):
        root=Path(__file__).parent
        for edition,modules in enumerate(json.loads((root/"controllers.json").read_text()),1):
            with self.subTest(edition=edition):
                source="".join((root.parent/(name+".lain")).read_text() for name in modules)
                self.assertEqual(controller_source(source,True),source)
                self.assertNotIn("(guide:section ",controller_source(source,False))
                if '(guide:section "' in source:
                    changed=source.replace('(guide:section "','(guide:section "UNRECOGNIZED-',1)
                    with self.assertRaisesRegex(ValueError,"Unrecognized instruction library"):
                        controller_source(changed,False)

    def test_instruction_source_visibility(self):
        source=(Path(__file__).parent/"guide.lain").read_text()
        self.assertEqual(controller_source(source,True),source)
        self.assertNotIn("guide:section",controller_source(source,False))
        with self.assertRaisesRegex(ValueError,"Unrecognized instruction library"):
            controller_source(source.replace("Make the smallest","PRIVATE"),False)

    def check_integrity(self,path,channel):
        original=(path/"events.jsonl").read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for change in ("report","exit","history","condition"):
                events=list(map(json.loads,original))
                if change=="report":
                    out=next(e for e in events if e["kind"]=="tool_response" and e["role"]=="implement/sign")
                    out["output"]=out["output"].replace("exit 0","exit 1")
                elif change=="exit":
                    first=next(e for e in events if e["kind"]=="shared" and e["target"]=="implement/sign")
                    first["fact"]["exit"]=False
                elif change=="history":
                    invocation=next(e for e in events if e.get("resume"))
                    next(r for r in invocation["observations"]["timeline"] if r.get("exit")==1)["exit"]=0
                else:
                    offer=next(o for e in events if e.get("operation")=="dispatch"
                               for o in e["output"]["agents"] if o.get("signal",{}).get("state")=="evidence")
                    offer["watch"]["match"]["exit"]=0
                log.write_text("".join(json.dumps(e)+"\n" for e in events))
                if change in ("report","exit"):
                    reason="Changed experiment output" if change=="report" else "Changed trial exit"
                    try:
                        with self.assertRaisesRegex(ValueError,reason):
                            replay(log.parent,channel)
                    finally:
                        channel("cancel",scope="policy-replay")
                if change!="report":
                    with self.assertRaisesRegex(ValueError,"trial exit|continuation evidence|delegation condition"):
                        project_graph(log)

    def test_outcome_routes(self):
        with tempfile.TemporaryDirectory() as tmp, solve.BridgeSessions(Path(tmp)) as sessions:
            self.routes={}
            winners=set()
            for mode in ("any","filtered","early","miss","sibling"):
                graph,patch=self.case(Path(tmp),sessions,mode,mode)
                self.routes[mode]=graph
                winners.add(patch)
            self.assertEqual(len(winners),1)

    def test_trial_envelope(self):
        trial=dict(source="agent/read",kind="trial")
        for line in ["unknown","exit 300","exit 0 ignored","exit true"," exit 0","exit 1.0"]:
            self.assertEqual(trial_outcome(trial,"agent/read \n"+line+"\nexit 1\n"),{})
        self.assertEqual(trial_outcome(trial,"agent/read \nexit -9\nexit 1\n"),{"exit":-9})
        self.assertEqual(trial_outcome(dict(kind="finding"),"exit 1\n"),{})
