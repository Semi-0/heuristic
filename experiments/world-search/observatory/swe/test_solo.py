"""An isolated tool graph and an independent clean check share one author."""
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
from test_promotion import InspectTrees, SelectedPolicy, git

SOLO=(Path(__file__).parent.parent/"fixtures/solo.lain").read_text()
ASK=SOLO.split("(define baseline")[0]
RETURN=SOLO.replace('"solver/both"','"solver/rival"')
SPENT=SOLO.replace('"correct"','"both"')
MIXED=SOLO.replace('(attempt "rival" "patch" "Try reversed bounds" "reverse")',
                   '(job "rival" (data:vector) (data:vector "patch") "Try another edit")')


class SoloTrees(InspectTrees):
    """Both proposals edit separate trees before either can finish."""
    def experiment(self,role,command,patch):
        if command=="correct":
            return super().experiment(role,command,patch)
        with self.checkout(patch,role) as child:
            expression={"over":"hi - lo + 2","reverse":"lo - hi + 1"}[command]
            (child.work/"count.py").write_text(f"def size(lo, hi):\n    return {expression}\n")
            diff=git(child.work,"diff","--binary","--full-index",self.task["base_commit"],"--")
            self.lab["proposals"][role]=(child.work,diff)
            self.lab["together"].wait(timeout=15)
            if command=="reverse":
                if not self.tools.current.stop.wait(timeout=45):
                    raise AssertionError("Slow rival stalled the repair")
                self.lab["stopped"]=self.tools.current.stop.is_set()
            return "exit 0\n",diff


class RepairDelay(Driver):
    def __init__(self,*args,delay,opening):
        super().__init__(*args)
        self.delays=(opening,delay)
        self.due=None

    def __call__(self,op,**kw):
        result=super().__call__(op,**kw)
        if op=="start" and "call" in kw:
            delay=self.delays[len(self.calls)-1]
            if delay:
                self.due=time.monotonic()+delay
                key=kw["call"]["id"]
                self.later=dict(id=key,result=self.pending.pop(key))
        if op=="poll" and self.due and time.monotonic()>=self.due:
            result["ready"].append(self.later)
            self.due=None
        return result


class SoloTest(unittest.TestCase):
    def case(self,root,sessions,name,source=SOLO,delay=0,*,opening=0,reserve=1,edition=None):
        path=root/name
        repo=path/"source"
        repo.mkdir(parents=True)
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        lab=dict(checked=[],private=[],proposals={},together=threading.Barrier(2),
                 overlap=threading.Barrier(1),release=threading.Event())
        tools=dict(both="over",reverse="reverse",correct="correct")
        work=({"try":{"both":"over","rival":"reverse"}} if source is None
              else {"split":dict(source=source,tools=tools)})
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},work]},
                           {"command":"correct"}]}
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=RepairDelay(bridge,actions,lab,delay=delay,opening=opening)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},SoloTrees,lambda *_:None,capacity=1,reserve=reserve)
            if edition is not None:
                search.send=SelectedPolicy(search.send,edition)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        graph,_=project_graph(path/"events.jsonl")
        events=lambda kind:[r for r in rows if r["kind"]==kind]
        plans=[r for r in events("plan") if "source" in r]
        starts=events("planning")
        pair,=events("check_pair")
        self.assertEqual((pair["operation"],pair["alongside"]),("probe",next(iter(work))))
        self.assertEqual(search.limits["authors"],1)
        self.assertEqual(search.limits["agents"],1)
        self.assertEqual({r["role"] for r in driver.calls},{"solver"})
        self.assertEqual(len(driver.calls),1 if source==SOLO else 2)
        first=events("model_request")[0]["briefing"]["guide"]
        self.assertTrue({"tool-plan","check-plan","follow-up"}<=first.keys())
        self.assertFalse({"delegation","providers","sharing"}&first.keys())
        self.assertEqual(len(events("rejected")),int(source in (SPENT,MIXED)))
        self.assertEqual(len(events("join")),1)
        if opening:
            enabled=bool(reserve and (edition is None or edition>=27))
            self.assertEqual(search.limits["reserve-after-ms"],1000 if enabled else 0)
            self.assertIs(search.limits.get("prepare-planner",False),enabled)
            reservations=events("sandbox_reserve")
            claimed=events("sandbox_claimed")
            setup,=[d for d in graph["details"] if d.get("goals")]
            self.assertEqual(setup["resources"],dict(actors=8,authors=1,tools=3,
                                                     delayMs=1000 if enabled else 0,preload=enabled))
            self.assertEqual(len(reservations),int(enabled and opening>1))
            self.assertEqual(len(claimed),int(bool(reservations and starts)))
            if reservations:
                r,=reservations
                request=events("model_request")[0]
                self.assertIs(r["success"],True)
                self.assertEqual(r["request"],request["id"])
                self.assertLessEqual(request["seconds"]+1,r["seconds"])
                self.assertLess(r["seconds"],events("model_response")[0]["seconds"])
                self.assertNotIn(r["request"],json.dumps(graph))
                trigger,=[d for d in graph["details"] if "reservationOrigin" in d]
                self.assertEqual(graph["events"][trigger["reservationOrigin"]-1][1:3],["solver","requested"])
                self.assertEqual(graph["events"][trigger["visibleAfter"]-1][2],"sandbox-reserved")
                if claimed:
                    self.assertLess(starts[0]["seconds"],claimed[0]["seconds"])
                    self.assertEqual(starts[0]["observations"]["sandbox-reserved"],1)
                    self.assertGreater(plans[0]["planner"]["prepared_ns"],0)
                    for plan in plans[1:]:
                        self.assertEqual(plan["planner"]["prepared_ns"],0)
                    for invocation in starts[1:]:
                        self.assertFalse(invocation["observations"]["sandbox-reserved"])
            elif starts:
                self.assertEqual(plans[0]["planner"]["prepared_ns"],0)
        join=events("join")[0]
        self.assertEqual(join["support"],2)
        self.assertEqual(search.winner,"solver/inclusive" if source==SOLO else "solver")
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertIn(b"+    return hi - lo + 1",search.candidate.read_bytes())
        self.assertEqual(len(events("work_start")),len(driver.calls))
        self.assertEqual(events("work_start")[0]["operation"],"probe")
        if source is None:
            self.assertFalse(plans or starts)
        else:
            self.assertLess(starts[0]["seconds"],events("work_start")[0]["seconds"])
        self.assertEqual([status for _,status in lab["checked"]],[1,0] if source==MIXED else [1,1,0])
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),len(lab["checked"]))
        self.assertEqual(len({r["test"] for r in events("check")}),1)
        self.assertEqual(len({r["sha256"] for r in events("check")}),len(events("check")))
        self.assertEqual(join["sha256"],events("check")[-1]["sha256"])
        self.assertFalse(any(word in json.dumps(graph) for word in
                            ("count.py","check-inclusive","return hi","Try reversed bounds","You are the only")))
        if source==MIXED:
            self.assertFalse(plans or events("trial_start") or lab["proposals"])
            self.assertEqual(len(search.actors),1)
            self.assertEqual(search.trials,0)
        else:
            self.assertEqual(len({v[0] for v in lab["proposals"].values()}),2)
            self.assertEqual(len({v[1] for v in lab["proposals"].values()}),2)
            self.assertEqual([r.get("tool") for r in events("trial_start")],
                             [None,None] if source is None else ["both","reverse"]+(["correct"] if source==SOLO else []))
            self.assertLess(join["seconds"],lab["released_at"]-journal.start)
            self.assertTrue(lab["stopped"])
            first,failed,repair=events("receipt")
            self.assertEqual([r["value"] for r in (first,failed,repair)],[True,False,True])
            self.assertEqual(failed["request"]["checkpoint"],repair["request"]["checkpoint"])
            self.assertNotEqual(failed["request"]["ticket"],repair["request"]["ticket"])
            self.assertEqual(repair["request"]["kind"],"repair")
            if source is not None and source!=ASK:
                self.assertEqual(starts[1]["resume"],plans[0]["id"])
                self.assertEqual(starts[1]["grants"],["correct"])
                self.assertLess(failed["seconds"],starts[1]["seconds"])
                self.assertTrue(any(f["kind"]=="refutation" and f["source"]=="solver/both"
                                    for f in starts[1]["observations"]["timeline"]))
            if source==SOLO:
                self.assertEqual([a["op"] for a in plans[-1]["state"]["retained"]],["load","rewrite"])
            if source==RETURN:
                self.assertEqual(plans[-1]["state"]["waves"],[])
                self.assertIn("returned control",str(driver.calls[-1]["messages"]))
                self.assertTrue(any(d.get("resumed",{}).get("returned") for d in graph["details"]))
        return graph,rows,join["sha256"]

    def test_preparation(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.graphs={}
        winners=set()
        with solve.BridgeSessions(root) as sessions:
            for name,src,delay,reserve in (("fast",SOLO,.2,1),("demand",SOLO,4,0),
                                            ("ready",SOLO,4,1),("unused",None,1.4,1)):
                with self.subTest(case=name):
                    graph,rows,winner=self.case(root,sessions,name,src,opening=delay,reserve=reserve)
                    check=replay(root/name,sessions.channel)
                    self.assertEqual((check["winner"],check["support"]),(winner,2))
                    if name=="ready":
                        self.check_reservation(rows)
                    winners.add(winner)
                    self.graphs[name]=graph
        self.assertEqual(len(winners),1)

    def check_reservation(self,rows):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for change in ("request","delay","limits"):
                altered=json.loads(json.dumps(rows))
                launch=next(r for r in altered if r["kind"]=="sandbox_reserve")
                if change=="request":
                    launch["request"]="unrelated"
                elif change=="delay":
                    request=next(r for r in altered if r["kind"]=="model_request")
                    launch["seconds"]=request["seconds"]+.1
                else:
                    opened=next(r for r in altered if r["kind"]=="opened")
                    opened["state"]["limits"]["authors"]=2
                log.write_text("".join(json.dumps(e)+"\n" for e in altered))
                with self.assertRaisesRegex(ValueError,"Changed opening limits" if change=="limits"
                                            else "Invalid sandbox reservation"):
                    project_graph(log)

    def test_solo(self):
        self.graphs={}
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        winners=set()
        with solve.BridgeSessions(root) as sessions:
            for name,source in (("saved",SOLO),("ask",ASK),("return",RETURN),("mixed",MIXED),
                                ("spent",SPENT),("plain",None)):
                with self.subTest(case=name):
                    graph,rows,winner=self.case(root,sessions,name,source)
                    check=replay(root/name,sessions.channel)
                    self.assertEqual((check["winner"],check["support"],check["check_pairs"]),(winner,2,1))
                    if name in ("saved","return"):
                        self.check_trace(name,rows,sessions.channel)
                    self.graphs[name]=graph
                    winners.add(winner)
        self.assertEqual(len(winners),1)

    def check_trace(self,name,rows,send):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"events.jsonl"
            for change in (("pair","missing","grants") if name=="saved" else ("return",)):
                altered=json.loads(json.dumps(rows))
                pair=next(r for r in altered if r["kind"]=="check_pair")
                if change=="pair":
                    pair["alongside"]="try"
                    reason="Changed paired check"
                elif change=="missing":
                    altered.remove(pair)
                    reason="Missing paired check"
                elif change=="grants":
                    event=next(r["inputs"]["event"] for r in altered if r.get("operation")=="react")
                    event["grants"].append("extra")
                    reason="Changed proposed grants"
                else:
                    plan=next(r for r in altered if r["kind"]=="plan" and "reused" in r)
                    plan["state"]["retained"]=[]
                    reason="Isolated strategy replay diverged"
                log.write_text("".join(json.dumps(e)+"\n" for e in altered))
                if change=="return":
                    with self.assertRaisesRegex(ValueError,"Unexpected work on return"):
                        project_graph(log)
                try:
                    with self.assertRaisesRegex(ValueError,reason):
                        replay(log.parent,send)
                finally:
                    send("cancel",scope="policy-replay")
