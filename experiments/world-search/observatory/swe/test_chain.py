"""Rebuild a late-bound follow-up from the evidence that created it."""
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
from test_explore import Driver
from test_promotion import InspectTrees, SelectedPolicy, git


CHAIN=(Path(__file__).parent.parent/"fixtures/chain.lain").read_text()
SINGLE=CHAIN.replace("(strategy:then proposal revise)","proposal")
SPENT=CHAIN.replace('(configure fix "correct")','(configure fix "read")')
ADAPTIVE=CHAIN.replace("(strategy:then proposal revise)","(strategy:then-if-faster proposal revise 250)")
BUSY=CHAIN.replace('(task "analyst" "evidence-other" "Investigate the range contract")',
    '(all-goals (task "analyst" "evidence-other" "Investigate the range contract") '
    '(task "reviewer" "evidence-types" "Check argument types"))')
FALLBACK=BUSY.replace("(strategy:then proposal revise)",
                      "(strategy:then-if-faster proposal revise 7200000)")


class EndpointTrees(InspectTrees):
    def run_cli(self,arm,command):
        if command=="one-element":
            # The independent agent must have started before this report.
            if not self.lab["thinking"].wait(timeout=30):
                raise AssertionError("Analyst never started")
            code="import runpy;assert runpy.run_path('count.py')['size'](3,3)==1"
            result=subprocess.run([sys.executable,"-I","-B","-c",code],cwd=arm.work,
                                  capture_output=True,timeout=10)
            output=f"exit {result.returncode}\nPRIVATE endpoint"
        elif command=="count-both":
            (arm.work/"count.py").write_text("def size(lo, hi):\n    return hi - lo + 2\n")
            output="exit 0\n"
        else:
            return super().run_cli(arm,command)
        arm.record(event="tool_response",output=output)
        return output


class WithAnalyst(Driver):
    latency=0
    initial_latency=0
    delayed=None

    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and "call" in kw:
            call=kw["call"]
            if call["role"]=="implement/analyst":
                self.lab["thinking"].set()
            delay=self.latency if self.lab["thinking"].is_set() else self.initial_latency
            if delay and call["role"]=="implement":
                key=call["id"]
                self.delayed=(time.monotonic()+delay,dict(id=key,result=self.pending.pop(key)))
        if op=="poll" and self.delayed and time.monotonic()>=self.delayed[0]:
            response["ready"].append(self.delayed[1])
            self.delayed=None
        return response


class FullTeam(Driver):
    """Keep both model slots occupied while the endpoint probe completes."""
    delay=10
    reviewer=None
    due=None

    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and "call" in kw:
            if kw["call"]["role"]=="implement/reviewer":
                self.reviewer=kw["call"]["id"]
            if len(self.held)==2:
                self.lab["thinking"].set()
                self.due=time.monotonic()+self.delay
        if op=="poll" and self.due and time.monotonic()>=self.due:
            self.held.remove(self.reviewer)
            response["ready"].append(dict(id=self.reviewer,result=dict(kind="reply",
                text=json.dumps({"done":"No type restrictions"}),**{"finish-reason":"stop"})))
            self.due=None
        return response


class ChainTest(unittest.TestCase):
    def case(self,root,sessions,name,source=CHAIN,driver_type=WithAnalyst,*,edition=None):
        path=root/name
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],overlap=threading.Barrier(1),
                 thinking=threading.Event(),release=threading.Event())
        grants=dict(read="one-element",both="count-both",correct="correct")
        actions={"reproduce":[{"probe":"check-inclusive"}],"implement/analyst":[None],
                 "implement/reviewer":[None],
                 "implement":[{"split":dict(source=source,tools=grants)},{"command":"correct"}],
                 "implement/inclusive":[{"command":"correct"}]}
        journal=solve.Journal(path)
        full_team=source in (BUSY,FALLBACK)
        with sessions.issue(journal) as bridge:
            driver=driver_type(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},EndpointTrees,lambda *_:None,capacity=2 if full_team else 3,reserve=0)
            if edition is not None:
                search.send=SelectedPolicy(search.send,edition)
            search.run()
        self.assertTrue(driver.held)
        self.assertEqual([status for _,status in lab["checked"]],[1,1,0])
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertEqual(search.state["support"],2)
        events=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        graph,_=project_graph(path/"events.jsonl")
        self.assertNotIn("PRIVATE",json.dumps(graph))
        self.assertNotIn("count.py",json.dumps(graph))
        self.assertNotIn("To react again",json.dumps(graph))
        rows=lambda kind:[r for r in events if r["kind"]==kind]
        plans=[r for r in rows("plan") if "source" in r]
        starts=rows("planning")
        known=source in (CHAIN,BUSY)
        choices=[d["choice"] for d in graph["details"] if "choice" in d]
        timed=source in (ADAPTIVE,FALLBACK)
        self.assertEqual(len(choices),int(timed))
        if timed:
            cost,=choices
            self.assertTrue(cost["room"])
            self.assertEqual(cost["marginMs"],7200000 if full_team else 250)
            self.assertEqual(cost["splitMs"],round(1000*(plans[1]["seconds"]-starts[1]["seconds"])))
            request=next(r for r in rows("model_request") if r["role"]=="implement")
            answer=next(r for r in rows("model_response") if r["requestId"]==request["id"])
            self.assertEqual(cost["replyMs"],round(1000*(answer["delivery"]["polled"]-request["seconds"])))
            known=not full_team and bool(driver.initial_latency)
            self.assertEqual(known,cost["invoke"])
            self.assertEqual(known,cost["splitMs"]+cost["marginMs"]<cost["replyMs"])
            if not known:
                context=driver.calls[-1]["messages"][1]["content"]
                self.assertIn("The saved handler did not run",context)
                self.assertIn("implement/both (refutation)",context)
        self.assertEqual(len(driver.calls),4+int(full_team)-int(known))
        self.assertEqual([r["tool"] for r in rows("trial_start")],
                         ["read","both"]+(["correct"] if known else []))
        self.assertEqual(len(plans),3 if known else 2)
        self.assertEqual([r.get("resume") for r in starts[1:]],[r["id"] for r in plans[:len(starts)-1]])
        self.assertEqual([r["grants"] for r in starts],
                         [list(grants)[i:] for i in range(len(starts))])
        self.assertIn("strategy:then",driver.calls[0]["messages"][0]["content"])
        self.assertEqual([r["value"] for r in rows("check")],[False,True])
        self.assertEqual(len({r["test"] for r in rows("check")}),1)
        self.assertEqual(len({r["sha256"] for r in rows("check")}),2)
        probe,failure,repair=rows("receipt")
        self.assertTrue(probe["value"])
        self.assertFalse(failure["value"])
        self.assertTrue(repair["value"])
        self.assertEqual(repair["request"]["kind"],"repair")
        self.assertEqual(failure["request"]["checkpoint"],repair["request"]["checkpoint"])
        self.assertNotEqual(failure["request"]["ticket"],repair["request"]["ticket"])
        self.assertEqual([r["role"] for r in failure["state"]["pending"]],["implement"])
        join,=rows("join")
        analyst,=[r for r in rows("retired") if r["target"]=="implement/analyst"]
        self.assertLess(join["seconds"],analyst["seconds"])
        self.assertEqual(len(rows("rejected")),int(source==SPENT))
        if full_team:
            limited=edition==20
            busy={"implement/analyst","implement/reviewer"}
            invocations=[]
            for entry in rows("policy"):
                if entry["operation"]!="dispatch":
                    continue
                board=entry["inputs"]["board"]
                offers=entry["output"].get("agents",[])
                self.assertEqual(board["agents"]+len(board["calls"]),2)
                self.assertLessEqual(sum(o["briefing"].get("continuation")!="invoke"
                                         for o in offers),board["agents"])
                if any(o["briefing"].get("continuation")=="invoke" for o in offers):
                    invocations.append(set(board["calls"]))
            self.assertEqual(invocations,[{"implement/analyst"} if limited else busy]*(len(plans)-1))
            replies=[e for e in rows("model_response") if e["role"]=="implement/reviewer"]
            self.assertEqual(len(replies),int(limited or source==FALLBACK))
            if source==FALLBACK:
                self.assertLess(failure["seconds"],replies[0]["seconds"])
                self.assertLess(replies[0]["seconds"],rows("model_request")[-1]["seconds"])
            elif not limited:
                reviewer,=[r for r in rows("retired") if r["target"]=="implement/reviewer"]
                self.assertLess(join["seconds"],reviewer["seconds"])
        if source==SPENT:
            self.assertIn("distinct tool",rows("rejected")[0]["reason"])
        if known:
            self.assertEqual(search.winner,"implement/inclusive")
            self.assertEqual([r.get("reused") for r in plans],[None,True,True])
            self.assertEqual([r["op"] for r in plans[-1]["state"]["retained"]],["load","rewrite"])
            self.assertLess(failure["seconds"],starts[-1]["seconds"])
            self.assertTrue(any(f["kind"]=="refutation" and f["source"]=="implement/both"
                                for f in starts[-1]["observations"]["timeline"]))
            first,second=[d for d in graph["details"] if d.get("resume")]
            middle,=[d for d in graph["details"] if d.get("resumed") and d.get("armed")]
            self.assertEqual(middle["resumed"]["origin"],first["visibleAfter"])
            self.assertEqual(second["resume"]["origin"],middle["visibleAfter"])
        return graph,events,search.candidate.stem

    def test_fallback_needs_model_slot(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        with solve.BridgeSessions(root) as sessions:
            _,_,winner=self.case(root,sessions,"fallback",FALLBACK,FullTeam)
            self.assertEqual(replay(root/"fallback",sessions.channel)["winner"],winner)

    def test_full_team(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        winners=set()
        with solve.BridgeSessions(root) as sessions:
            for name,edition in (("blocked",20),("free",None)):
                graph,events,winner=self.case(root,sessions,name,BUSY,FullTeam,edition=edition)
                self.graphs[name]=graph
                winners.add(winner)
                self.assertEqual(replay(root/name,sessions.channel)["winner"],winner)
        self.assertEqual(len(winners),1)

    def test_adaptive(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        winners=set()
        with solve.BridgeSessions(root) as sessions:
            for name,delay in (("slow",1.5),("fast",0)):
                class Timed(WithAnalyst):
                    latency=initial_latency=delay
                graph,events,winner=self.case(root,sessions,name,ADAPTIVE,Timed)
                self.graphs[name]=graph
                winners.add(winner)
                self.assertEqual(replay(root/name,sessions.channel)["winner"],winner)
                if delay:
                    slow_events=events
            self.check_costs(slow_events,sessions.channel)
        self.assertEqual(len(winners),1)

    def check_costs(self,events,send):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for key in ("reply-ms","split-ms","margin-ms"):
                altered=json.loads(json.dumps(events))
                decision=next(r for r in altered if r.get("operation")=="dispatch" and
                              any("wake-cost" in o for o in r["output"]["agents"]))
                for offers in (decision["inputs"]["board"]["offers"],decision["output"]["agents"]):
                    item,=[o for o in offers if "wake-cost" in o]
                    item["wake-cost"][key]+=1
                log.write_text("".join(json.dumps(e)+"\n" for e in altered))
                with self.assertRaisesRegex(ValueError,"Changed continuation costs"):
                    project_graph(log)
                try:
                    with self.assertRaisesRegex(ValueError,"Changed continuation costs"):
                        replay(log.parent,send)
                finally:
                    send("cancel",scope="policy-replay")

    def test_follow_up(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        winners=set()
        with solve.BridgeSessions(root) as sessions:
            for name,source in (("single",SINGLE),("chain",CHAIN),("spent",SPENT)):
                graph,events,winner=self.case(root,sessions,name,source)
                self.graphs[name]=graph
                winners.add(winner)
                self.assertEqual(replay(root/name,sessions.channel)["winner"],winner)
                if name=="chain":
                    self.check_links(events,sessions.channel)
        self.assertEqual(len(winners),1)

    def check_links(self,events,send):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for change in ("origin","input","grant"):
                altered=json.loads(json.dumps(events))
                first,last=[e for e in altered if e.get("resume")]
                if change=="origin":
                    last["resume"]=first["resume"]
                    reason="Changed continuation origin"
                elif change=="input":
                    last["observations"]["timeline"][-1]["ms"]+=1
                    reason="Changed experiment history"
                else:
                    last["grants"].append("read")
                    reason="Changed experiment scope"
                log.write_text("".join(json.dumps(e)+"\n" for e in altered))
                if change!="grant":
                    with self.assertRaisesRegex(ValueError,"continuation (invocation|evidence)"):
                        project_graph(log)
                try:
                    with self.assertRaisesRegex(ValueError,reason):
                        replay(log.parent,send)
                finally:
                    send("cancel",scope="policy-replay")
