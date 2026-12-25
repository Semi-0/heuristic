"""Offline concurrency controls. Actual Lain, no provider, containers or grading."""
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest

import solve
import score
from policy_replay import Decisions, replay
from explore import Exploration, Effect, Actor
from projection import project_graph

SPLIT = """(define leaf (network [id]
 (job id (data:vector) (data:vector "evidence") "Check an alternative cause")))
(define first-check (leaf "mapper"))
(define other (job "next" (data:vector "mapper") (data:vector "patch") "Use evidence"))
(define accepted (all-goals first-check other))"""


def provider_plan(*,single=False,withdraw=False,settle=False):
    source=(Path(__file__).parent.parent/"fixtures/upon-any.lain").read_text()
    if single:
        source=source.replace("schedule:upon-any edit providers",'schedule:upon edit "mapper"')
    if withdraw:
        source=source.split("(define wake-on")[0]
    if settle:
        source=source.replace('(wake:either (wake:on "finding") (wake:on "proposal"))','(wake:on "proposal")')
    return source


class Fixture(solve.Worker):
    def __init__(self,task,role,path,journal,brief,context):
        self.path,self.arm,self.journal=path,role,journal
        path.mkdir(parents=True)
        self.messages=[{"role":"system","content":brief},{"role":"user","content":context}]
        self.lab = task["lab"]
        self.record(event="start", deadline=7200000)

    def remaining(self):
        return 600

    def request(self):
        key = self.record_request()
        return {"role":self.arm,"id":key,"messages":[dict(m) for m in self.messages]}

    def check(self,command,patch=None):
        self.lab["checks"].append((command,patch.read_text() if patch else None))
        self.record(event="tool_response",output="exit 0\nPRIVATE")
        if patch:
            return patch.read_text()=="fixed", "public check result"
        return command!="fail", "clean base"

    def experiment(self,role,command,patch):
        self.lab["together"].wait(timeout=4)
        self.lab["seeds"].append(patch.read_text() if patch else None)
        if command=="slow":
            # Cancellation, not a sleep, releases this sibling. Keep a
            # deadlock watchdog independent of the ordering assertion.
            if not self.lab["release"].wait(timeout=30):
                raise AssertionError("slow sibling blocked the feedback loop")
            return "finished slow",b""
        self.record(event="tool_response",output="exit 1\nPRIVATE")
        return "observed "+command,command.encode()

    def edit(self,command):
        return "working "+command,command.encode()


class DiagnosticFixture(Fixture):
    def request(self):
        # Remove the transcript so only the pinned briefing can supply the reference.
        del self.messages[2:]
        return super().request()

    def edit(self,command):
        if command=="fixed":
            return "exit 0\n",b"fixed"
        if command.startswith("PRIVATE"):
            return "exit 1\n",b""
        raise AssertionError("A rejected pair edited the tree")

    def check(self,command,patch=None):
        self.lab["checks"].append((command,patch.read_text() if patch else None))
        return patch is not None or command=="PRIVATE setup", "result"


class ChangingFailureFixture(Fixture):
    """Same scripted service delays in both arms. Worker measures actual elapsed time."""
    def check(self,command,patch=None):
        value=patch.read_text() if patch else None
        self.lab["checks"].append((command,value))
        if not patch:
            return command!="fail","original"
        # A complete first candidate has a slow prefix and a late failure.
        if value=="first" and command!="critical":
            time.sleep(16)
        if value=="repeat" and command!="fail":
            self.tools.current.stop.wait(timeout=3)
        failed={"first":"critical","shift":"fail","repeat":"fail"}.get(value)
        return command!=failed,"checked"


class ReleaseFixture(Fixture):
    """Keep the old worker alive until a different candidate is being verified."""
    def check(self,command,patch=None):
        if not patch:
            return super().check(command)
        value=patch.read_text()
        self.lab["checks"].append((command,value))
        stop=self.tools.current.stop
        if value=="bad":
            self.lab["together"].wait(timeout=10)
            if command=="fail":
                return False,"failed"
            if stop.wait(timeout=12):
                self.lab["repair"].set()
            if self.lab["editing"].wait(timeout=12):
                self.lab["comparison"].set()
            return False,"late result"
        self.lab["editing"].set()
        return not stop.is_set(),"verified"


class CheckOrderFixture(Fixture):
    def timed_check(self,command,patch):
        # Script service observations without sleeping. Planning and the
        # rest of the journal still use the real monotonic clock.
        return (*self.check(command,patch),1000 if command=="critical" else 20000)

    def check(self,command,patch=None):
        value=patch.read_text() if patch else None
        self.lab["checks"].append((command,value))
        if not patch:
            return command!="fail", "clean base"
        # The second edit exposes the same symptom. Other tests can overlap,
        # but their responses arrive only once the repair request is prepared.
        if value=="fault-two" and command!="critical":
            if not self.lab["repair"].wait(timeout=20):
                raise AssertionError("A failed edit waited for unrelated checks")
        return value=="fixed" or command!="critical", "observed "+command

    def request(self):
        result=super().request()
        if any(value=="fault-two" for _,value in self.lab["checks"]):
            self.lab["repair"].set()
        return result


class Driver:
    def __init__(self,bridge,actions,lab):
        self.bridge,self.actions,self.lab=bridge,actions,lab
        self.pending,self.calls={},[]
        self.held = set()

    def __call__(self,op,**kw):
        if op=="start" and "call" in kw:
            c=kw["call"]
            role=c["role"]
            self.calls.append(c)
            action = self.actions[role].pop(0)
            if action is None:
                self.held.add(c["id"])
            else:
                self.pending[c["id"]]=dict(kind="reply",text=json.dumps(action),
                                             **{"finish-reason":"stop"})
            return {"started":c["id"]}
        if op=="poll":
            result = self.bridge(op)
            for k,v in self.pending.items():
                result["ready"].append(dict(id=k,result=v))
            self.pending.clear()
            return result
        if op=="cancel":
            self.lab["released_at"]=time.monotonic()
            self.lab["release"].set()
        return self.bridge(op,**kw)


class RivalJournal(solve.Journal):
    def event(self,role,kind,**fields):
        event=super().event(role,kind,**fields)
        if kind=="candidate" and fields["target"]=="solver/first":
            self.lab["first"].set()
        if kind=="shared" and fields["fact"]["kind"]=="refutation":
            self.lab["editing"].set()
        return event


class RivalDriver(Driver):
    journal_type=RivalJournal

    def __call__(self,op,**kw):
        if op=="start" and "call" in kw and len(self.calls)==2:
            self.lab["repair"].set()
        return super().__call__(op,**kw)


class RivalFixture(Fixture):
    """The first hypothesis is refuted while the second check remains active."""
    def experiment(self,role,command,patch):
        if command!="bad" and not self.lab["first"].wait(timeout=12):
            raise AssertionError("The first trial was never observed")
        return "observed "+command,command.encode()

    def check(self,command,patch=None):
        value=patch.read_text() if patch else None
        self.lab["checks"].append((command,value))
        if not value:
            return False,"base"
        if value=="bad":
            if not self.lab["comparison"].wait(timeout=12):
                raise AssertionError("Rival checks never overlapped")
            return False,"refuted first"
        if value=="fixed" and self.lab["repair"].is_set():
            return True,"repaired"
        self.lab["comparison"].set()
        if not self.lab["editing"].wait(timeout=12):
            raise AssertionError("The first refutation was never processed")
        if value=="stalled":
            if not self.lab["repair"].wait(timeout=12):
                raise AssertionError("No recovery before the rival finished")
            if not self.tools.current.stop.wait(timeout=12):
                raise AssertionError("Obsolete verification was never stopped")
        else:
            # Release independently of how long the owner's next decision takes.
            time.sleep(.15)
        return value=="fixed","checked"


class StalledTeam(Driver):
    """Keep both model slots occupied until a selective cancellation."""
    delayed=None
    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role")=="implement/independent":
            key=kw["call"]["id"]
            if self.pending.get(key):
                self.delayed=(time.monotonic(),key,self.pending.pop(key))
        if op=="poll" and self.delayed and time.monotonic()-self.delayed[0]>15:
            raise AssertionError("A full team prevented the timer from firing")
        if op=="cancel-one":
            self.lab["cancelled"]=kw["id"]
            _,key,value=self.delayed
            self.pending[key]=value
            self.delayed=None
        return response


class RouteDriver(Driver):
    """Release both investigations in a controlled order after both start."""
    def __init__(self,*args):
        super().__init__(*args)
        self.samples={}
        self.order=self.actions.pop("order")
        self.until=None

    def __call__(self,op,**kw):
        result=super().__call__(op,**kw)
        if op=="start" and "call" in kw:
            c=kw["call"]
            if c["role"] in self.order:
                self.samples[c["role"]]=(c["id"],self.pending.pop(c["id"]))
                self.until=time.monotonic()+45
        if op=="poll" and len(self.samples)==2 and self.order:
            key,reply=self.samples[self.order.pop(0)]
            result["ready"].append(dict(id=key,result=reply))
        if op=="poll" and self.until and time.monotonic()>self.until:
            raise AssertionError("A waiting branch blocked the learned route")
        return result


class MappingDriver(Driver):
    """Same delayed scope report whether or not the editor needs to wait for it."""
    delayed=None
    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role")=="implement/mapper":
            key=kw["call"]["id"]
            if sum(c["role"]=="implement/mapper" for c in self.calls)==2:
                self.delayed=time.monotonic()+5,key,self.pending.pop(key)
        if op=="poll" and self.delayed and time.monotonic()>=self.delayed[0]:
            _,key,value=self.delayed
            response["ready"].append(dict(id=key,result=value))
            self.delayed=None
        return response


class SurvivingProvider(Driver):
    """Release the second finding only after the first supplier is dropped."""
    deferred=None
    withdrawn=False

    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role")=="implement/counter":
            key=kw["call"]["id"]
            if key in self.pending:
                self.deferred=key,self.pending.pop(key)
        if op=="withdraw":
            self.withdrawn=True
        if op=="poll" and self.withdrawn and self.deferred:
            key,reply=self.deferred
            response["ready"].append(dict(id=key,result=reply))
            self.deferred=None
        return response


class DelayedReply(Driver):
    """Keep the original reply pending for the same interval in both cases."""
    hold_seconds=6.5
    delayed=None
    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role")=="implement" and self.delayed is None:
            key=kw["call"]["id"]
            self.delayed=(time.monotonic()+self.hold_seconds,key,self.pending.pop(key))
        if op=="poll" and self.delayed and time.monotonic()>=self.delayed[0]:
            _,key,value=self.delayed
            response["ready"].append(dict(id=key,result=value))
            self.delayed=False
        return response


class ConditionalFixture(Fixture):
    """Make either side finish first without relying on process timing."""
    def check(self,command,patch=None):
        self.lab["checks"].append((command,patch.read_text() if patch else None))
        if patch:
            if command=="late-patch" and not self.lab["repair"].wait(timeout=12):
                raise AssertionError("A slow result held up the prerequisite")
            return (patch.read_text()=="fixed") != (command=="inconclusive"),"patch output"
        if command!="late-patch" and not self.lab["editing"].wait(timeout=12):
            raise AssertionError("No provisional result during pending prerequisite")
        self.lab["editing"].clear()
        return {"invalid":True,"inconclusive":None}.get(command,False),"base output"


class ConditionalJournal(solve.Journal):
    def event(self,role,kind,**fields):
        event=super().event(role,kind,**fields)
        if kind=="preview" and fields["phase"]=="held":
            self.lab["editing"].set()
        return event


class ConditionalDriver(Driver):
    journal_type=ConditionalJournal

    def __call__(self,op,**kw):
        result=super().__call__(op,**kw)
        if op=="judge" and result.get("preview")=="admit":
            self.lab["repair"].set()
        return result


class CompetingFixture(Fixture):
    """The base cannot finish until two independent patch checks overlap."""
    def check(self,command,patch=None):
        value=patch.read_text() if patch else None
        self.lab["checks"].append((command,value))
        if not patch:
            self.lab["hold_count"]=1 if command=="invalid" else 2
            if not self.lab["editing"].wait(timeout=20):
                raise AssertionError("Did not receive both concurrent checks")
            self.lab["editing"].clear()
            return command=="invalid","base"
        self.lab["together"].wait(timeout=20)
        if command=="invalid" and value=="bad":
            if not self.tools.current.stop.wait(timeout=20):
                raise AssertionError("A discarded preview kept running")
            self.lab["comparison"].set()
            return True,"late discarded result"
        if command=="valid" and value=="fixed" and not self.lab["first"].wait(timeout=20):
            raise AssertionError("The failed alternative did not reach the owner")
        return value=="fixed","patch"


class CompetingJournal(solve.Journal):
    held=0

    def event(self,role,kind,**fields):
        event=super().event(role,kind,**fields)
        if kind=="preview" and fields["phase"]=="held":
            self.held+=1
            if self.held==1:
                self.lab["first"].set()
            if self.held==self.lab.get("hold_count",2):
                self.held=0
                self.lab["first"].clear()
                self.lab["editing"].set()
        return event


class CompetingDriver(Driver):
    journal_type=CompetingJournal


class LateCompetitor(Fixture):
    """A later hypothesis wins while the first check still owns its slot."""
    def experiment(self,role,command,patch):
        if command=="fixed" and not self.lab["comparison"].wait(timeout=20):
            raise AssertionError("Search waited for the second edit before checking the first")
        return "observed "+command,command.encode()

    def check(self,command,patch=None):
        value=patch.read_text() if patch else None
        self.lab["checks"].append((command,value))
        if not patch:
            if not self.lab["editing"].wait(timeout=20):
                raise AssertionError("No second provisional result")
            return False,"base"
        if value=="bad":
            self.lab["comparison"].set()
            if not self.tools.current.stop.wait(timeout=20):
                raise AssertionError("The winner waited for the earlier experiment")
            self.lab["stopped_at"]=time.monotonic()
            return False,"cancelled"
        return True,"success"


class PairedFixture(Fixture):
    """Force an edit to arrive before its probe, or a bad probe before its edit."""
    def check(self,command,patch=None):
        if not patch and command=="wait-for-edit":
            if not self.lab["editing"].wait(timeout=20):
                raise AssertionError("The edit could not progress alongside its check")
            self.lab["checks"].append((command,None))
            return False,"observed regression on base"
        return super().check(command,patch)

    def edit(self,command):
        if command=="wait-for-probe":
            if not self.lab["repair"].wait(timeout=20):
                raise AssertionError("The probe could not progress alongside its edit")
            return "finished edit",b"fixed"
        return super().edit(command)


class PairedDriver(Driver):
    def __call__(self,op,**kw):
        result=super().__call__(op,**kw)
        if op=="dispatch" and kw["board"]["base-owners"] and any(
                offer.get("subject") for offer in result["deferred"]):
            self.lab["editing"].set()
        if op=="judge" and result["notice"]=="refutation":
            self.lab["repair"].set()
        return result


class HeldPlanner(Driver):
    """Deliver the compiler reply only after a new turn is in flight."""
    hold_until_join=False

    def __init__(self,*args):
        super().__init__(*args)
        self.delayed=[]
        self.watchdog=time.monotonic()+80

    def deliver(self):
        return sum(c["role"]=="implement" for c in self.calls)>=2

    def __call__(self,op,**kw):
        result=super().__call__(op,**kw)
        if op=="poll":
            ready=result["ready"]
            self.delayed.extend(r for r in ready if "sandbox-use" in r)
            ready[:]=[r for r in ready if "sandbox-use" not in r]
            if time.monotonic()>self.watchdog:
                raise AssertionError("Foreground blocked waiting for the planner")
            if not self.hold_until_join and self.deliver():
                ready.extend(self.delayed)
                self.delayed.clear()
        return result


class InspectionJournal(solve.Journal):
    def event(self,role,kind,**fields):
        event=super().event(role,kind,**fields)
        if kind=="shared" and fields["target"] in ("implement/sample","implement/analyst"):
            self.lab["comparison"].set()
        return event


class InspectionDriver(Driver):
    journal_type=InspectionJournal
    analyst=None

    def __init__(self,bridge,actions,lab):
        super().__init__(bridge,actions,lab)
        lab["direct"]=actions.pop("direct")

    def __call__(self,op,**kw):
        result=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role")=="implement/analyst":
            self.lab["first"].set()
            if self.lab["direct"]:
                key=kw["call"]["id"]
                self.analyst=key,self.pending.pop(key)
        if op=="poll" and self.analyst and self.lab["comparison"].is_set():
            key,reply=self.analyst
            result["ready"].append(dict(id=key,result=reply))
            self.analyst=None
        return result


class DelayedInspection(InspectionDriver,DelayedReply):
    """Keep the same first reply pending under both reservation policies."""


class InspectionFixture(Fixture):
    def experiment(self,role,command,patch):
        if command=="fixed":
            return "applied",b"fixed"
        if command!="inspect" or not self.lab["first"].wait(timeout=12):
            raise AssertionError("The diagnostic jobs did not overlap")
        if not self.lab["direct"] and not self.lab["comparison"].wait(timeout=12):
            raise AssertionError("The agent never reported its diagnosis")
        return "PRIVATE include the right endpoint",b""


class WaitingAnalyst(Driver):
    def __call__(self,op,**kw):
        result=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role")=="implement/analyst":
            self.lab["direct"]=True
            self.lab["first"].set()
        return result


class InterruptTrials(Fixture):
    def experiment(self,role,command,patch):
        self.lab["editing"].set()
        if not self.tools.current.stop.wait(timeout=12):
            raise AssertionError("Withdrawn job did not stop")
        self.lab["comparison"].set()
        return "obsolete",b"late"

    def edit(self,command):
        if not self.lab["comparison"].wait(timeout=10):
            raise AssertionError("Replacement started without interrupting the old trial")
        return super().edit(command)


class AfterEdit(HeldPlanner):
    def deliver(self):
        return sum(c["role"]=="implement" for c in self.calls)>=3


class SingleExperiment(Fixture):
    def experiment(self,role,command,patch):
        self.lab["seeds"].append(patch.read_text() if patch else None)
        return "observed "+command,command.encode()


class OverlapFixture(CheckOrderFixture):
    def edit(self,command):
        if command=="fixed":
            self.lab["editing"].set()
            if not self.lab["comparison"].wait(timeout=45):
                raise AssertionError("Foreground did not overlap the planner")
        return super().edit(command)


class OverlapDriver(Driver):
    def __call__(self,op,**kw):
        if op=="compare":
            if not self.lab["editing"].is_set():
                raise AssertionError("The edit waited for the planner")
            self.lab["comparison"].set()
        return super().__call__(op,**kw)


class ExploreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.ctx=solve.bridge(Path(cls.tmp.name))
        cls.bridge=staticmethod(cls.ctx.__enter__())

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None,None,None)
        cls.tmp.cleanup()

    def simulate(self,actions,*,capacity=None,worker=Fixture,transport=Driver,reserve=1,edition=None):
        root=Path(self.tmp.name)
        path=root/self._testMethodName
        path.mkdir()
        lab=dict(repair=threading.Event(),together=threading.Barrier(2),release=threading.Event(),checks=[],seeds=[])
        lab.update(editing=threading.Event(),comparison=threading.Event(),first=threading.Event())
        driver=transport(self.bridge,actions,lab)
        journal=getattr(transport,"journal_type",solve.Journal)(path)
        journal.lab=lab
        search=Exploration(dict(base_commit="base",lab=lab),root,path,driver,
                           journal,{},worker,lambda *_: None,capacity=capacity,reserve=reserve)
        if edition is not None:
            from test_promotion import SelectedPolicy
            search.send=SelectedPolicy(search.send,edition)
        search.run()
        self.assertEqual(search.candidate.read_text(),"fixed")
        self.assertEqual(search.state["support"],2)
        events=[json.loads(line) for line in (path/"events.jsonl").read_text().splitlines()]
        joined,=[e for e in events if e["kind"]=="join"]
        self.assertEqual(joined["support"],2)
        self.assertLessEqual(joined["seconds"],lab["released_at"]-search.journal.start)
        return driver,search,events

    def test_one_actor_can_discharge_both_goals(self):
        driver,search,events=self.simulate({
            "solver":[{"probe":"wrong"},{"probe":"fail"},{"command":"fixed"}]},capacity=1)
        self.assertEqual(list(search.actors),["solver"])
        self.assertEqual(search.limits["authors"],1)
        self.assertEqual(search.limits["agents"],1)
        self.assertEqual(search.limits["actors"],8)
        self.assertEqual({call["role"] for call in driver.calls},{"solver"})
        self.assertEqual(search.limits["reserve-after-ms"],1000)
        self.assertIs(search.limits["prepare-planner"],True)
        self.assertEqual(len(driver.calls),3)
        graph,_=project_graph(search.path/"events.jsonl")
        self.assertIn("swe:deliver",graph["flows"][0]["scheduler"])
        setup,=[d for d in graph["details"] if d.get("goals")]
        self.assertEqual(setup["slots"],1)
        self.assertEqual({g["id"]:g["actor"] for g in setup["goals"]},
                         {"reproduce":"solver","implement":"solver"})
        self.assertEqual([e["request"]["role"] for e in events if e["kind"]=="receipt"],
                         ["reproduce","reproduce","implement"])
        self.assertEqual([e["value"] for e in events if e["kind"]=="receipt"],[False,True,True])
        self.assertIn("fail",str(driver.calls[-1]["messages"]))
        self.assertEqual(replay(search.path,self.bridge)["support"],2)
        path=search.path/"events.jsonl"
        original=path.read_text()
        missing=next(e["id"] for e in events if e["kind"]=="model_request")
        path.write_text("".join(json.dumps(e)+"\n" for e in events if e["id"]!=missing))
        with self.assertRaisesRegex(ValueError,"Response without matching"):
            replay(search.path,self.bridge)
        path.write_text(original)
        for capacity,slots in [(2,2),(3,3),(30,3)]:
            plan=self.bridge("seek",capacity=capacity,scope="team")
            self.assertEqual(plan["limits"]["agents"],slots)
            self.assertEqual(len(plan["members"]),2)

    def test_reuse_private_command(self):
        long="PRIVATE regression "+"a"*1800+"END"
        driver,search,events=self.simulate({"solver":[
            {"command":"PRIVATE setup"},{"probe":{"from":1}},
            {"alongside":[{"probe":{"from":1}},{"command":"invalid-stale-edit"}]},
            {"command":long},{"alongside":[{"probe":{"from":2}},{"command":"fixed"}]}]},
            capacity=1,worker=DiagnosticFixture)
        self.assertEqual(len(driver.calls),5)
        boards=[c["messages"][1]["content"] for c in driver.calls]
        self.assertIn('{"probe":{"from":1}}',boards[1])
        self.assertNotIn('"from":',boards[2])
        self.assertIn('{"probe":{"from":2}}',boards[-1])
        self.assertNotIn(long,boards[-1])
        self.assertEqual([r["value"] for r in events if r["kind"]=="receipt"],[False,True,True])
        self.assertCountEqual(driver.lab["checks"],[("PRIVATE setup",None),(long,None),(long,"fixed")])
        self.assertEqual([e["briefing"].get("recall") for e in events if e["kind"]=="model_request"],
                         [None,[1],None,None,[2]])
        self.assertEqual([r["operation"] for r in events if r["kind"]=="work_start"].count("command"),3)
        journal=search.path/"events.jsonl"
        graph,_=project_graph(journal)
        refs=[d["origin"] for d in graph["details"] if d.get("evidence")=="reuse"]
        self.assertEqual(len(refs),2)
        self.assertEqual(refs,[d["visibleAfter"] for d in graph["details"] if d.get("evidence")=="private"])
        self.assertEqual(refs,[i for d in graph["details"] for i in d.get("context",{}).get("recall",[])])
        for word in ("PRIVATE","invalid-stale-edit",solve.briefings.fingerprint(long)):
            self.assertNotIn(word,json.dumps(graph))
        self.assertEqual(replay(search.path,self.bridge)["support"],2)
        paired,=[e for e in events if e.get("action")=="alongside"]
        paired["submission"][0]["probe"]["from"]=1
        journal.write_text("".join(json.dumps(e)+"\n" for e in events))
        with self.assertRaisesRegex(ValueError,"Unknown private command reference"):
            replay(search.path,self.bridge)
        with self.assertRaisesRegex(ValueError,"Undelivered private command"):
            project_graph(journal)
        paired["submission"][0]["probe"]["from"]=2
        command=next(e for e in events if e.get("action")=="command")
        command["submission"]="changed"
        journal.write_text("".join(json.dumps(e)+"\n" for e in events))
        with self.assertRaisesRegex(ValueError,"Changed private command result"):
            replay(search.path,self.bridge)

    def test_private_command_permissions(self):
        diagnostics=solve.briefings.Diagnostics()
        for role,cmd,code in [("a","old",1),("b","other",1),("a","latest",1),
                              ("c","passed",0),("d","error",2),("e","duplicate",1)]:
            diagnostics.add("base",role,cmd,code)
        status={solve.briefings.experiment_id("base","probe","duplicate"):"pending"}
        offers=[dict(id=r,role=r,kind="continue",needs={},priority={},patch="",subject="",depth=0,
                     children=False,diagnostics=diagnostics.observations(r,status)) for r in "abcde"]
        board=dict(agents=2,tools=1,done={},offers=offers,alternatives=[],observations=[],
                   inbox=dict(facts=[],actors=0,trials=0),requirements=[],inflight=0,
                   **{"pending-tests":0})
        before=self.bridge("dispatch",board=board,scope="permissions")["agents"]
        self.assertFalse(any(o["briefing"]["recall"] for o in before))
        self.bridge("seek",capacity=2,scope="permissions")
        a,b=self.bridge("dispatch",board=board,scope="permissions")["agents"]
        allowed=diagnostics.deliver(a)
        self.assertEqual(allowed,{3:"latest"})
        self.assertEqual(diagnostics.deliver(b),{2:"other"})
        for o in offers:
            o["diagnostics"]=diagnostics.observations(o["role"],status)
        board["agents"]=5
        later=self.bridge("dispatch",board=board,scope="permissions")["agents"]
        self.assertEqual(len(later),5)
        self.assertFalse(any(o["briefing"]["recall"] for o in later))
        for index in (None,False,True,1,2,3.0,"3",[],{},4,5,6):
            pair={"alongside":[{"probe":{"from":index}},{"command":"never"}]}
            self.assertIsNone(solve.briefings.resolve(pair,allowed))
        b["briefing"]=a["briefing"]
        b["diagnostics"]=a["diagnostics"]
        with self.assertRaisesRegex(ValueError,"Invalid private command selection"):
            diagnostics.deliver(b)

    def test_solo_edit_before_probe(self):
        driver,search,events=self.simulate({
            "solver":[{"command":"fixed"},{"probe":"fail"}]},capacity=1)
        self.assertEqual(len(driver.calls),2)
        self.assertFalse(any(e["output"]["alarm-ms"] for e in events if e.get("operation")=="dispatch"))
        self.assertEqual(replay(search.path,self.bridge)["support"],2)

    def test_preview_frees_capacity_for_other_work(self):
        scope="only-if-useful"
        def send(op,**kw):
            return self.bridge(op,scope=scope,**kw)
        send("seek")
        try:
            trial=dict(id="trial",kind="trial",role="solver/left",needs={})
            base=dict(operation="probe",test="regression")
            def choose(slots,active,offers,previews,**options):
                return send("dispatch",board=dict(offers=offers,done={},tools=slots,agents=0,
                     alternatives=["old","new"],observations=[],requirements=[],previews=previews,
                     inflight=len(active)+len(previews),**{"pending-tests":len(active),
                     "active-tests":active,"base-owners":["solver"]*len(active)},**options))
            choice=choose(1,[base],[],[])
            self.assertEqual(choice["preview"],dict(candidate="new",test="regression"))
            self.assertFalse(choice["wake-preview"])
            self.assertNotIn("preview",choose(1,[base],[trial],[]))
            self.assertNotIn("preview",choose(1,[dict(base,operation="guard")],[],[]))
            self.assertNotIn("preview",choose(1,[base],[],["regression"]))
            self.assertTrue(choose(0,[base],[trial],["regression"])["wake-preview"])
            group=choose(2,[base],[],[],provisional=[])
            self.assertEqual(group["preview"],dict(test="regression",candidates=["new","old"]))
            self.assertEqual(choose(2,[base],[trial],[],provisional=[])["preview"]["candidates"],["new"])
            other=dict(base,test="other")
            later=choose(1,[other,base],[],["regression"],provisional=["old"])
            self.assertEqual(later["preview"],dict(test="regression",candidates=["new"]))
            self.assertNotIn("preview",choose(1,[other],[],["regression"],provisional=["old"]))
            self.assertNotIn("preview",choose(1,[base],[],["regression"],provisional=["old","new"]))
            self.assertNotIn("preview",choose(1,[base],[trial],[],provisional=[]))
        finally:
            send("cancel")

    def competing(self,invalid=False):
        turns=[{"alongside":[{"probe":"invalid" if invalid else "valid"},
                             {"try":{"wrong":"bad","right":"fixed"}}]}]
        if invalid:
            turns.append({"probe":"valid"})
        driver,search,events=self.simulate({"solver":turns},capacity=1,
                                          worker=CompetingFixture,transport=CompetingDriver)
        self.assertEqual(len(driver.calls),1+int(invalid))
        self.assertEqual(search.winner,"solver/right")
        self.assertEqual(len(search.results),2)
        self.assertEqual([o["prior-slot"] for o in search.results.values()],[0,0])
        self.assertEqual(len(search.held)+len(search.previews),0)
        self.assertEqual([e["value"] for e in events if e["kind"]=="check"],[False,True])
        self.assertEqual(search.refutations,1+int(invalid))
        self.assertEqual([e["operation"] for e in events if e["kind"]=="policy"][-2:],["judge","resume"])
        rows=[e for e in events if e["kind"]=="preview"]
        phases=[e["phase"] for e in rows]
        self.assertEqual(phases[-6:],["start","start","held","held","admit","admit"])
        self.assertEqual([e["experiment"] for e in events if e["kind"]=="check"],
                         [r["experiment"] for r in rows[-4:-2]])
        self.assertLess(events.index(rows[-1]),next(i for i,e in enumerate(events) if e["kind"]=="check"))
        report=replay(search.path,self.bridge)
        self.assertEqual((report["previews"],report["discarded"]),(2+2*invalid,2*invalid))
        path=search.path/"events.jsonl"
        graph,_=project_graph(path)
        self.assertEqual(len([d for d in graph["details"] if d.get("preview")=="admit"]),2)
        self.assertNotIn("late discarded result",json.dumps(graph))
        return driver,events,rows,path

    def competing_repair(self,second):
        actions=[{"probe":"fail"},{"try":{"first":"bad","second":second}}]
        if second!="fixed":
            actions.append({"command":"fixed"})
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=RivalFixture,transport=RivalDriver)
        dispatches=[e for e in events if e.get("operation")=="dispatch"]
        waiting=next(e for e in dispatches if e["output"].get("pauses"))
        pause,=waiting["output"]["pauses"]
        start=next(e for e in events if e["kind"]=="shared" and e["fact"]["kind"]=="refutation")
        self.assertEqual(pause["fact"],start["fact"]["id"])
        self.assertEqual(pause["role"],"solver")
        self.assertEqual(pause["until-ms"],int(start["seconds"]*1000)+1500)
        self.assertEqual(waiting["output"]["alarm-ms"],pause["until-ms"])
        self.assertEqual(waiting["output"]["agents"],[])
        self.assertEqual([o["candidate"] for o in waiting["inputs"]["board"]["observations"]
                          if o["kind"]=="pending"],[pause["rival"]])
        self.assertEqual(len(driver.calls),2+int(second!="fixed"))
        self.assertEqual(sum(e["kind"]=="model_request" for e in events),len(driver.calls))
        self.assertEqual(search.refutations,1+int(second=="wrong"))
        self.assertEqual(search.winner,"solver/second" if second=="fixed" else "solver")
        self.assertEqual([r["request"]["role"] for r in events if r["kind"]=="receipt"],
                         ["reproduce"]+["implement"]*(1+search.refutations))
        self.assertEqual(len(driver.lab["checks"]),len(set(driver.lab["checks"])))
        self.assertEqual(replay(search.path,self.bridge)["winner"],search.candidate.stem)
        if second!="fixed":
            resumed=next(e for e in dispatches if e["output"].get("agents") and
                         e["seconds"]>waiting["seconds"])
            self.assertEqual(resumed["output"]["agents"][0]["id"],pause["id"])
            self.assertIn("refutation",driver.calls[-1]["messages"][1]["content"])
            if second=="stalled":
                self.assertGreaterEqual(resumed["inputs"]["board"]["now-ms"],pause["until-ms"])
                closed,=[e for e in events if e["kind"]=="check_superseded"]
                self.assertEqual(closed["target"],"solver/second")
            else:
                self.assertEqual(sum(r["kind"]=="failed" for r in resumed["inputs"]["board"]["observations"]),2)
                self.assertEqual(resumed["output"]["alarm-ms"],0)
        return events,waiting

    def test_rival_finishes_before_repair(self):
        events,waiting=self.competing_repair("fixed")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"events.jsonl"
            pause,=waiting["output"]["pauses"]
            original=pause["rival"]
            pause["rival"]=next(e["sha256"] for e in events if e["kind"]=="check" and not e["value"])
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Invalid repair deadline"):
                project_graph(path)
            pause["rival"]=original
            waiting["inputs"]["board"]["fact-ms"][-1]-=1
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Invalid repair deadline"):
                project_graph(path)
            with self.assertRaisesRegex(ValueError,"Changed publication clock"):
                replay(Path(tmp),self.bridge)

    def test_rival_also_fails(self):
        self.competing_repair("wrong")

    def test_rival_stalls(self):
        self.competing_repair("stalled")

    def test_concurrent_patch_checks(self):
        driver,events,rows,path=self.competing()
        self.assertCountEqual(driver.lab["checks"],[("valid",v) for v in (None,"bad","fixed")])
        original=path.read_text()
        try:
            a,b=rows[:2]
            i,j=events.index(a),events.index(b)
            events[i],events[j]=b,a
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Conditional check without running prerequisite"):
                replay(path.parent,self.bridge)
            events[i]=a
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Invalid conditional check start"):
                project_graph(path)
        finally:
            path.write_text(original)

    def test_withdraw_provisional_group(self):
        driver,events,rows,path=self.competing(invalid=True)
        self.assertEqual([e["phase"] for e in rows[:5]],["start","start","held","discard","discard"])
        self.assertTrue(driver.lab["comparison"].is_set())
        self.assertCountEqual(driver.lab["checks"],[(cmd,v) for cmd in ("invalid","valid")
                                                    for v in (None,"bad","fixed")])
        self.assertEqual(len([e for e in events if e["kind"]=="receipt" and not e["value"]]),2)

    def test_later_competitor_wins_without_waiting(self):
        actions={"solver":[{"alongside":[{"probe":"valid"},{"try":{"first":"bad","second":"fixed"}}]}]}
        driver,search,events=self.simulate(actions,capacity=1,worker=LateCompetitor,transport=ConditionalDriver)
        self.assertEqual(search.winner,"solver/second")
        self.assertEqual(len(driver.calls),1)
        self.assertCountEqual(driver.lab["checks"],[("valid",v) for v in (None,"bad","fixed")])
        self.assertLessEqual(driver.lab["released_at"],driver.lab["stopped_at"])
        offers=[e["output"]["preview"] for e in events if e.get("operation")=="dispatch" and "preview" in e["output"]]
        self.assertEqual([o["candidates"] for o in offers],[[key] for key in search.changes])
        self.assertEqual([e["target"] for e in events if e["kind"]=="check"],["solver/second"])
        self.assertEqual(search.refutations,0)
        closed,=[e for e in events if e["kind"]=="check_superseded"]
        self.assertEqual((closed["target"],closed["held"]),("solver/first",False))
        audit=replay(search.path,self.bridge)
        self.assertEqual((audit["previews"],audit["superseded"]),(2,1))
        path=search.path/"events.jsonl"
        original=path.read_text()
        try:
            closed["held"]=True
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Invalid superseded check"):
                replay(search.path,self.bridge)
            with self.assertRaisesRegex(ValueError,"Invalid superseded check"):
                project_graph(path)
            path.write_text("".join(json.dumps(e)+"\n" for e in events if e is not closed))
            with self.assertRaisesRegex(ValueError,"Unclosed verifier request"):
                replay(search.path,self.bridge)
        finally:
            path.write_text(original)

    def test_patch_result_waits_for_base(self):
        driver,search,events=self.simulate({"solver":[{"command":"fixed"},{"probe":"late-base"}]},
                      worker=ConditionalFixture,transport=ConditionalDriver,capacity=1)
        rows=[e for e in events if e["kind"]=="preview"]
        self.assertEqual([r["phase"] for r in rows],["start","held","admit"])
        self.assertCountEqual(driver.lab["checks"],[("late-base",None),("late-base","fixed")])
        receipt,=[e for e in events if e["kind"]=="receipt" and e["request"]["role"]=="reproduce"]
        check,=[e for e in events if e["kind"]=="check"]
        self.assertLess(rows[1]["seconds"],receipt["seconds"])
        self.assertFalse(any(e.get("operation")=="dispatch" and rows[1]["seconds"]<e["seconds"]<receipt["seconds"]
                             for e in events))
        self.assertLess(receipt["seconds"],rows[2]["seconds"])
        self.assertLess(rows[2]["seconds"],check["seconds"])
        self.assertEqual(replay(search.path,self.bridge)["previews"],1)
        path=search.path/"events.jsonl"
        saved=path.read_text()
        for row,field,new,reason in [(rows[1],"value",False,"Changed early result"),
                                     (rows[2],"held",False,"Unsupported conditional result"),
                                     (rows[0],"test","x","Mismatched conditional check")]:
            original=row[field]
            row[field]=new
            try:
                path.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,reason):
                    replay(search.path,self.bridge)
            finally:
                row[field]=original
                path.write_text(saved)

    def test_unsupported_patch_result_is_discarded(self):
        driver,search,events=self.simulate({"solver":[{"command":"fixed"},{"probe":"invalid"},
                   {"probe":"inconclusive"},{"probe":"late-patch"}]},
                    worker=ConditionalFixture,transport=ConditionalDriver,capacity=1)
        self.assertEqual([e["phase"] for e in events if e["kind"]=="preview"],
                         ["start","held","discard"]*2+["start","admit"])
        self.assertEqual([e["value"] for e in events if e["kind"]=="preview" and e["phase"]=="held"],
                         [True,False])
        self.assertEqual([e["value"] for e in events if e["kind"]=="check"],[True])
        self.assertEqual([e["request"]["role"] for e in events if e["kind"]=="receipt" and not e["value"]],
                         ["reproduce"])
        self.assertEqual(len(search.results),1)
        self.assertEqual(len(search.checks),1)
        self.assertEqual(len(driver.lab["checks"]),6)
        report=replay(search.path,self.bridge)
        self.assertEqual((report["previews"],report["discarded"]),(3,2))
        path=search.path/"events.jsonl"
        graph,_=project_graph(path)
        details=[d for d in graph["details"] if "preview" in d]
        self.assertEqual([d["slot"] for d in details if "slot" in d],[1])
        self.assertFalse(any("value" in d for d in details))
        saved=path.read_text()
        discard=next(e for e in events if e["kind"]=="preview" and e["phase"]=="discard")
        discard["phase"]="admit"
        try:
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Unsupported conditional result"):
                replay(search.path,self.bridge)
            with self.assertRaisesRegex(ValueError,"Invalid conditional check transition"):
                project_graph(path)
        finally:
            path.write_text(saved)

    def test_conditional_failure_repairs_only_the_edit(self):
        driver,search,events=self.simulate({"solver":[{"command":"bad"},{"probe":"late-base"},
                             {"command":"fixed"}]},capacity=1,worker=ConditionalFixture,transport=ConditionalDriver)
        self.assertEqual([e["value"] for e in events if e["kind"]=="check"],[False,True])
        self.assertEqual([e["request"]["role"] for e in events if e["kind"]=="receipt"],
                         ["reproduce","implement","implement"])
        self.assertCountEqual(driver.lab["checks"],[("late-base",v) for v in (None,"bad","fixed")])
        self.assertEqual(replay(search.path,self.bridge)["support"],2)

    def test_stalled_probe_releases_author(self):
        driver,search,events=self.simulate({
            "reproduce":[None],"implement":[{"command":"fixed"},{"probe":"fail"}]})
        self.assertEqual(len(driver.calls),3)
        self.assertCountEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        decisions=[e for e in events if e.get("operation")=="dispatch"]
        held,=[e for e in decisions if e["output"]["alarm-ms"]]
        deferred,=held["output"]["deferred"]
        board=held["inputs"]["board"]
        created,=[int(e["seconds"]*1000) for e in events if e["kind"]=="candidate"]
        self.assertEqual(held["output"]["alarm-ms"],created+2000)
        self.assertEqual(deferred["delay"],{"provider":"reproduce","until-ms":created+2000,"state":"waiting"})
        self.assertEqual(board["calls"],["reproduce"])
        resumed=decisions[decisions.index(held)+1]
        self.assertEqual(resumed["inputs"]["board"]["calls"],["reproduce"])
        self.assertGreaterEqual(resumed["inputs"]["board"]["now-ms"],created+2000)
        self.assertEqual(resumed["output"]["agents"][0]["id"],deferred["id"])
        self.assertIn("Supply a probe now",driver.calls[-1]["messages"][1]["content"])
        self.assertIn("New patch",driver.calls[-1]["messages"][1]["content"])
        self.assertEqual(replay(search.path,self.bridge)["support"],2)
        path=search.path/"events.jsonl"
        graph,_=project_graph(path)
        delays=[d["delay"] for d in graph["details"] if "delay" in d]
        self.assertEqual(delays,[dict(provider="reproduce",state=s,limitMs=2000) for s in ("waiting","expired")])
        self.assertNotIn(deferred["id"],json.dumps(graph))
        original=path.read_text()
        for target,field,value,reason in [
                (board,"calls",[],"Changed active calls"),
                (board,"now-ms",created-1,"Changed dispatch clock"),
                (board["offers"][0],"since-ms",created+1,"Changed candidate clock"),
                (held["output"],"alarm-ms",0,"diverged")]:
            saved=target[field]
            target[field]=value
            try:
                path.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,reason):
                    replay(search.path,self.bridge)
            finally:
                target[field]=saved
                path.write_text(original)
        deferred["delay"]["provider"]="implement"
        try:
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Invalid prerequisite delay"):
                project_graph(path)
        finally:
            path.write_text(original)

    def test_parallel_repair(self):
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"try":{"slow":"slow","early":"bad"}},{"command":"bad"},
                         {"command":"fixed"},None]})
        self.assertEqual(driver.lab["seeds"],[None,None])
        self.assertEqual(driver.lab["checks"].count(("fail","bad")),1)
        self.assertIn(("fail","fixed"),driver.lab["checks"])
        self.assertTrue(any(e["output"]["deferred"] for e in events if e.get("operation")=="dispatch"))
        verified=next(i for i,e in enumerate(events) if e["kind"]=="check" and e["value"])
        fixed=next(i for i,e in enumerate(events) if e["kind"]=="candidate" and e["sha256"]==search.candidate.stem)
        self.assertFalse(any(e["kind"]=="model_request" for e in events[fixed:verified]))
        self.assertEqual(len([e for e in events if e["kind"]=="receipt" and not e["value"]]),1)
        turns=[c for c in driver.calls if c["role"]=="implement"]
        self.assertIn("observed bad",str(turns[1]["messages"]))
        self.assertTrue(any("public check result" in str(c["messages"]) for c in turns[1:]))
        self.assertEqual(search.stages["implement/slow"],"stopped")
        self.assertTrue(any(e["kind"]=="pruned" for e in events))
        graph,_=project_graph(search.path/"events.jsonl")
        self.assertNotIn("PRIVATE",json.dumps(graph))
        self.assertIn("implement/early",[n["id"] for n in graph["nodes"]])
        self.assertEqual({e[1] for e in graph["events"] if e[2]=="launched"},
                         {"implement/early","implement/slow"})
        self.assertTrue(any(d.get("scheduling")=="deferred" and d["candidate"]=="Patch 2"
                            for d in graph["details"]))
        backjump,=[d for d in graph["details"] if d.get("restored")]
        self.assertTrue(backjump["checkpoint"].startswith("World "))
        self.assertTrue(any(d.get("evidence")=="check" and d["value"] is False
                            and d["experiment"]==backjump["experiment"] for d in graph["details"]))
        self.assertTrue(any(d.get("transition")=="fork → testing" for d in graph["details"]))
        report=replay(search.path,self.bridge)
        self.assertEqual(report["support"],2)
        self.assertEqual(report["winner"],search.candidate.stem)
        self.assertEqual(report["decisions"],len([e for e in events if e["kind"]=="policy"]))
        trace=search.path/"events.jsonl"
        original=trace.read_text()
        next(e for e in events if e["kind"]=="check" and not e["value"])["value"]=True
        trace.write_text("".join(json.dumps(e)+"\n" for e in events))
        with self.assertRaisesRegex(ValueError,"Changed verifier observation"):
            replay(search.path,self.bridge)
        trace.write_text(original)
        search.candidate.write_text("changed")
        with self.assertRaisesRegex(ValueError,"Changed winner bytes"):
            replay(search.path,self.bridge)

    def test_first_verified_trial_wins(self):
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"try":{"slow":"slow","fast":"fixed"}},None]})
        self.assertEqual(search.winner,"implement/fast")
        self.assertTrue(driver.lab["release"].is_set())
        self.assertEqual(search.stages["implement/slow"],"stopped")

    def test_mapper_can_win_while_parent_is_thinking(self):
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"wrong"},{"probe":"fail"}],
            "implement":[{"split":SPLIT},None],
            "implement/mapper":[{"command":"fixed"},None]})
        self.assertTrue(driver.held)
        self.assertEqual(search.winner,"implement/mapper")
        self.assertNotIn("implement/next",[c["role"] for c in driver.calls])
        helper=next(c for c in driver.calls if c["role"]=="implement/mapper")
        board=helper["messages"][1]["content"]
        self.assertIn("probe fail",board)
        self.assertIn("reproduce refutation",board)
        self.assertIn("wrong",board)

    def test_late_plan_preserves_the_next_turn(self):
        source=(Path(__file__).parent.parent/"fixtures/revise.lain").read_text()
        driver,search,events=self.simulate({
            "reproduce":[None],
            "implement":[{"alongside":[{"split":source},{"command":"bad"}]},None],
            "implement/mapper":[{"probe":"fail"}],
            "implement/alternate":[{"command":"fixed"},None]},transport=HeldPlanner)
        turns=[c for c in driver.calls if c["role"]=="implement"]
        self.assertEqual(len(turns),2)
        self.assertIn("strategy experiment is still running",turns[1]["messages"][1]["content"])
        self.assertNotIn('{"split":',turns[1]["messages"][0]["content"])
        pending=next(e for e in events if e["kind"]=="planning")
        compiled=next(e for e in events if e.get("source")==source)
        self.assertLess(events.index(pending),events.index(compiled))
        self.assertLess(next(i for i,e in enumerate(events) if e["id"]==turns[1]["id"]),events.index(compiled))
        self.assertEqual(search.winner,"implement/alternate")
        self.assertFalse(any(a.planning for a in search.actors.values()))
        self.assertEqual(replay(search.path,self.bridge)["paired"],1)

    def test_trial_winner_cancels_the_plan(self):
        class HoldThroughJoin(HeldPlanner):
            hold_until_join=True
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"alongside":[{"split":SPLIT},{"try":{"slow":"slow","early":"fixed"}}]},None]},
            transport=HoldThroughJoin)
        self.assertEqual(search.winner,"implement/early")
        self.assertEqual([e["target"] for e in events if e["kind"]=="plan_cancelled"],["implement"])
        self.assertFalse(any(e.get("source") for e in events))
        self.assertEqual(replay(search.path,self.bridge)["cancelled"],1)
        path=search.path/"events.jsonl"
        path.write_text("".join(json.dumps(e)+"\n" for e in events if e["kind"]!="plan_cancelled"))
        with self.assertRaisesRegex(ValueError,"Incomplete planner lifecycle"):
            replay(search.path,self.bridge)

    def test_revision_and_edit_share_a_turn(self):
        source=(Path(__file__).parent.parent/"fixtures/check-order.lain").read_text()
        actions=[{"probe":"fail"},{"guard":"alpha"},{"guard":"beta"},{"guard":"critical"},
                 {"command":"fault-one"},{"alongside":[{"revise":source},{"command":"fixed"}]}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=OverlapFixture,
                                           transport=OverlapDriver)
        self.assertTrue(driver.lab["editing"].is_set() and driver.lab["comparison"].is_set())
        self.assertEqual(len(driver.calls),6)
        self.assertEqual(search.ranking,[12,11,10,9])
        self.assertEqual(sorted(cmd for cmd,p in driver.lab["checks"] if p=="fixed"),
                         ["alpha","beta","critical","fail"])
        start=next(i for i,e in enumerate(events) if e["kind"]=="planning")
        finish=next(i for i,e in enumerate(events) if e["kind"]=="plan" and e.get("revision"))
        edit=max(i for i,e in enumerate(events) if e["kind"]=="work_start")
        done=max(i for i,e in enumerate(events) if e["kind"]=="work_finish")
        self.assertTrue(start<edit<finish<done)
        self.assertIn('"alongside"',driver.calls[-1]["messages"][0]["content"])
        self.assertEqual(replay(search.path,self.bridge)["paired"],1)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"events.jsonl"
            events[start]["alongside"]="probe"
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Changed planning request"):
                replay(Path(tmp),self.bridge)

    def test_incompatible_pairs_have_no_partial_effects(self):
        actions=[{"alongside":[{"split":SPLIT},{"command":"not-run"}]},
                 {"alongside":[{"command":"not-run"},{"probe":"not-run"}]},
                 {"probe":"fail"},{"command":"fixed"}]
        driver,search,events=self.simulate({"solver":actions},capacity=1)
        self.assertFalse(any(e["kind"]=="planning" for e in events))
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        self.assertIn("Neither action ran",str(driver.calls[1]["messages"]))
        self.assertEqual(replay(search.path,self.bridge)["paired"],0)

    def test_finding_requires_foreground_admission(self):
        private="withheld detail"
        published="private finding from solver 74e01"
        actions=[{"alongside":[{"done":private},{"command":"invalid"}]},
                 {"alongside":[{"share":private},{"try":{"a":"first","a-1":"second"}}]},
                 {"alongside":[{"share":private},{"use":"unknown-patch"}]},
                 {"probe":"fail"},
                 {"alongside":[{"share":private},{"probe":"fail"}]},
                 {"alongside":[{"share":published},{"command":"fixed"}]}]
        driver,search,events=self.simulate({"solver":actions},capacity=1)
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        self.assertEqual(len([r for r in events if r["kind"]=="work_start"]),2)
        self.assertEqual(len([r for r in events if r["kind"]=="pair_declined"]),2)
        self.assertEqual([r["finding"] for r in events if r["kind"]=="shared"
                          and r["fact"]["kind"]=="finding"],[published])
        self.assertEqual(replay(search.path,self.bridge)["handoffs"],1)
        path=search.path/"events.jsonl"
        graph,_=project_graph(path)
        self.assertEqual([d["handoff"] for d in graph["details"] if "handoff" in d],["command"])
        self.assertNotIn(private,json.dumps(graph))
        self.assertNotIn(published,json.dumps(graph))
        text=path.read_text()
        try:
            # A different duplicate status still produces the same refusal.
            # Replay must compare the evidence behind the response too.
            check=next(r["inputs"]["event"] for r in events if r.get("operation")=="react"
                       and r["inputs"]["event"]["kind"]=="probe" and "alongside" in r["inputs"]["event"])
            prior=check["previous"]
            check["previous"]="pending" if prior!="pending" else "accepted"
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            check["previous"]=prior
            with self.assertRaisesRegex(ValueError,"Changed foreground check history"):
                replay(search.path,self.bridge)
            row=next(r for r in events if r["kind"]=="shared" and "alongside" in r)
            for field,value,error in [("alongside","guard","Changed paired finding"),
                                      ("finding","other finding","Changed shared observation")]:
                saved=row[field]
                row[field]=value
                path.write_text("".join(json.dumps(e)+"\n" for e in events))
                row[field]=saved
                if field=="alongside":
                    with self.assertRaisesRegex(ValueError,"Invalid paired finding"):
                        project_graph(path)
                with self.assertRaisesRegex(ValueError,error):
                    replay(search.path,self.bridge)
            path.write_text("".join(json.dumps(e)+"\n" for e in events if e is not row))
            with self.assertRaisesRegex(ValueError,"Missing paired finding"):
                replay(search.path,self.bridge)
        finally:
            path.write_text(text)
            self.bridge("cancel",scope="policy-replay")

    def test_check_and_edit_in_one_turn(self):
        actions=[{"alongside":[{"probe":"wait-for-edit"},{"command":"fixed"}]}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=PairedFixture,
                                           transport=PairedDriver)
        self.assertEqual(len(driver.calls),1)
        self.assertIn('"alongside"',driver.calls[0]["messages"][0]["content"])
        self.assertTrue(driver.lab["editing"].is_set())
        self.assertCountEqual(driver.lab["checks"],[("wait-for-edit",None),("wait-for-edit","fixed")])
        self.assertEqual([e["operation"] for e in events if e["kind"]=="work_finish"],["command","probe"])
        self.assertEqual(replay(search.path,self.bridge)["check_pairs"],1)
        graph,_=project_graph(search.path/"events.jsonl")
        self.assertIn("probe + command",[e[3] for e in graph["events"] if e[2]=="check-pair"])
        self.assertNotIn("wait-for-edit",json.dumps(graph))
        path=search.path/"events.jsonl"
        for target,field,value,reason in [
                (next(e for e in events if e["kind"]=="check_pair"),"alongside","try","Changed paired check"),
                (next(e for e in events if e["kind"]=="work_finish" and e["operation"]=="probe"),
                 "value",True,"Changed clean-base observation"),
                (next(e["inputs"]["board"] for e in events if e.get("operation")=="dispatch" and
                      e["inputs"]["board"]["base-owners"]),"base-owners",[],"Changed base workload")]:
            saved=target[field]
            target[field]=value
            try:
                path.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,reason):
                    replay(search.path,self.bridge)
            finally:
                target[field]=saved
                path.write_text("".join(json.dumps(e)+"\n" for e in events))

    def run_probe_and_trials(self,paired):
        actions=[{"probe":"fail"},{"try":{"slow":"slow","early":"fixed"}}]
        if paired:
            actions=[{"alongside":actions}]
        driver,search,events=self.simulate({"solver":actions},capacity=1)
        self.assertEqual(len(driver.calls),1 if paired else 2)
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        self.assertEqual(search.winner,"solver/early")
        self.assertEqual(search.stages["solver/slow"],"stopped")
        dispatched=[e["output"]["tools"] for e in events if e.get("operation")=="dispatch" and e["output"]["tools"]]
        self.assertEqual([[o["kind"] for o in group] for group in dispatched],
                         [["base","trial","trial"]] if paired else [["base"],["trial","trial"]])
        self.assertEqual(replay(search.path,self.bridge)["check_pairs"],int(paired))

    def test_check_and_trials_in_separate_turns(self):
        self.run_probe_and_trials(False)

    def test_check_and_trials_in_one_turn(self):
        self.run_probe_and_trials(True)

    def test_bad_paired_probe_preserves_the_edit(self):
        actions=[{"alongside":[{"probe":"wrong"},{"command":"wait-for-probe"}]},{"probe":"fail"}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=PairedFixture,
                                           transport=PairedDriver)
        self.assertEqual([e["operation"] for e in events if e["kind"]=="work_finish"],["probe","command","probe"])
        self.assertEqual(len(driver.calls),2)
        self.assertIn("wrong",str(driver.calls[1]["messages"]))
        self.assertIn("New patch",str(driver.calls[1]["messages"]))
        self.assertEqual(len(search.changes),1)
        self.assertEqual([e["value"] for e in events if e["kind"]=="receipt"],[False,True,True])
        self.assertEqual(replay(search.path,self.bridge)["check_pairs"],1)

    def test_guard_blocks_early_conclusion(self):
        class Guard(Fixture):
            def check(self,command,patch=None):
                if command=="keep" and not patch and not self.lab["editing"].wait(timeout=20):
                    raise AssertionError("The first check waited for the pending guard")
                return super().check(command,patch)

        class Journal(solve.Journal):
            def event(self,role,kind,**fields):
                row=super().event(role,kind,**fields)
                if (kind=="policy" and fields["operation"]=="judge" and
                        fields["inputs"]["event"]["kind"]=="verify"):
                    self.lab["editing"].set()
                return row

        class ReleaseGuard(Driver):
            journal_type=Journal

        actions=[{"probe":"fail"},{"alongside":[{"guard":"keep"},{"command":"fixed"}]}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=Guard,transport=ReleaseGuard)
        first,last=[e for e in events if e.get("operation")=="judge" and e["inputs"]["event"]["kind"]=="verify"]
        initial,final=[e["inputs"]["event"]["coverage"] for e in (first,last)]
        self.assertEqual(first["output"]["decision"],"accept")
        self.assertNotIn("winner",first["output"])
        self.assertEqual((len(initial["requirements"]),len(initial["pending"])),(1,1))
        self.assertEqual(initial["requirements"]+initial["pending"],final["requirements"])
        self.assertEqual(final["pending"],[])
        self.assertEqual(last["output"]["winner"],search.candidate.stem)
        self.assertEqual(replay(search.path,self.bridge)["support"],2)
        path=search.path/"events.jsonl"
        original=path.read_text()
        try:
            initial["pending"]=[]
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Changed verifier coverage"):
                replay(search.path,self.bridge)
        finally:
            path.write_text(original)
            self.bridge("cancel",scope="policy-replay")

    def test_paired_guard_is_mandatory_and_duplicates_do_not_edit(self):
        actions=[{"probe":"fail"},{"alongside":[{"probe":"fail"},{"command":"not-run"}]},
                 {"alongside":[{"guard":"not-run"},{"use":"unknown-patch"}]},
                 {"alongside":[{"guard":"keep"},{"command":"fixed"}]}]
        driver,search,events=self.simulate({"solver":actions},capacity=1)
        self.assertEqual(len(search.changes),1)
        self.assertEqual(len(search.checks),2)
        self.assertEqual(sorted(cmd for cmd,p in driver.lab["checks"] if p=="fixed"),["fail","keep"])
        self.assertNotIn(("not-run",None),driver.lab["checks"])
        self.assertEqual(len([e for e in events if e["kind"]=="work_start" and e["operation"]=="command"]),1)
        self.assertEqual(replay(search.path,self.bridge)["check_pairs"],1)

    def test_new_guard_invalidates_pending_ranking_without_blocking_repair(self):
        class AfterRepair(HeldPlanner):
            def deliver(self):
                return self.lab["editing"].is_set()

            def __call__(self,op,**kw):
                if op=="compare":
                    self.lab["comparison"].set()
                return super().__call__(op,**kw)

        source=(Path(__file__).parent.parent/"fixtures/check-order.lain").read_text()
        actions=[{"probe":"fail"},{"guard":"alpha"},{"guard":"beta"},{"guard":"critical"},{"command":"fault-one"},
                 {"alongside":[{"revise":source},{"guard":"extra"}]},{"command":"fixed"}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=OverlapFixture,
                                           transport=AfterRepair)
        comparison,=[e for e in events if e.get("operation")=="compare"]
        self.assertEqual(comparison["output"]["reason"],"stale")
        self.assertFalse(search.ranking or search.incumbent)
        self.assertIn("strategy experiment is still running",driver.calls[-1]["messages"][1]["content"])
        self.assertNotIn('"revise"',driver.calls[-1]["messages"][0]["content"])
        self.assertTrue(any(e.get("operation")=="dispatch" and e["output"]["recover"]=="solver"
                            and e["inputs"]["board"]["background"]==1 for e in events))
        self.assertEqual(sorted(cmd for cmd,p in driver.lab["checks"] if p=="fixed"),
                         ["alpha","beta","critical","extra","fail"])
        self.assertEqual(replay(search.path,self.bridge)["paired"],1)

    def learn_route(self,first,second):
        def split(file):
            return {"split":(Path(__file__).parent.parent/"fixtures"/(file+".lain")).read_text()}
        driver,search,events=self.simulate({
            "order":["implement/"+first,"implement/"+second],
            "reproduce":[{"probe":"fail"}],
            "implement":[split("observe-routes"),split("learn-route")],
            "implement/west":[{"done":"PRIVATE west"}],"implement/east":[{"done":"PRIVATE east"}],
            "implement/confirm-"+first:[{"done":"PRIVATE confirmed"}],"implement/confirm-"+second:[None],
            "implement/repair":[split("refine-route")],
            "implement/repair/apply-"+first:[{"command":"fixed"}]},transport=RouteDriver)
        self.assertEqual(driver.order,[])
        original,learned,refined=[e for e in events if e["kind"]=="plan" and "source" in e]
        self.assertNotIn("timeline",original["observations"])
        self.assertEqual(original["observations"]["last-split-ms"],0)
        starts=[e for e in events if e["kind"]=="planning"]
        for start,end,following in zip(starts[:2],(original,learned),(learned,refined),strict=True):
            elapsed=round((end["seconds"]-start["seconds"])*1000)
            self.assertEqual(following["observations"]["last-split-ms"],elapsed)
            self.assertEqual(following["observations"]["last-plan-ms"],0)
            call=[c for c in driver.calls if c["role"]==following["target"]][-1]
            self.assertIn(f"Last accepted split on this branch took {elapsed} ms",call["messages"][1]["content"])
        self.assertEqual(learned["prior"],original["state"]["retained"])
        inputs=learned["observations"]["timeline"]
        reports={r["source"]:r for r in inputs if r["kind"]=="finding"}
        self.assertEqual(list(reports),["implement/"+first,"implement/"+second])
        self.assertLess(*(r["ms"] for r in reports.values()))
        self.assertEqual(learned["state"]["inputs"],[reports["implement/"+s]["id"] for s in ("west","east")])
        for r in inputs:
            shared,=[e for e in events if e["kind"]=="shared" and e["fact"]["id"]==r["id"]]
            self.assertEqual(r,dict(id=r["id"],source=shared["target"],kind=shared["fact"]["kind"],
                                    ms=int(shared["seconds"]*1000)))
        prompt=[c["messages"] for c in driver.calls if c["role"]=="implement"][-1]
        self.assertIn("strategy:race-on",prompt[0]["content"])
        self.assertIn("event:via",prompt[0]["content"])
        self.assertIn(f'at {reports["implement/"+first]["ms"]} ms',prompt[1]["content"])
        kept=learned["state"]["retained"]
        self.assertEqual([a["op"] for a in kept],["load","rewrite"] if first=="east" else ["load"])
        self.assertEqual(refined["prior"],kept)
        self.assertEqual(refined["state"]["retained"],kept)
        self.assertEqual(refined["state"]["inputs"],[])
        self.assertIn("implement/confirm-"+first,[r["source"] for r in refined["observations"]["timeline"]])
        self.assertEqual(search.winner,"implement/repair/apply-"+first)
        self.assertEqual(len(driver.held),1)
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        graph,_=project_graph(search.path/"events.jsonl")
        self.assertNotIn("PRIVATE",json.dumps(graph))
        compared,reviewed=[d["trialInputs"] for d in graph["details"] if "trialInputs" in d]
        self.assertEqual([d["trialPlanMs"] for d in graph["details"] if "trialInputs" in d],
                         [round((end["seconds"]-start["seconds"])*1000)
                          for start,end in zip(starts[1:],(learned,refined),strict=True)])
        self.assertEqual(reviewed,[])
        for ref,role in zip(compared,("implement/west","implement/east"),strict=True):
            self.assertEqual(graph["events"][ref["origin"]-1][1:3],[role,"shared"])
            self.assertEqual(ref["ms"],reports[role]["ms"])
        self.assertEqual(replay(search.path,self.bridge)["plans"],3)
        # Editing both copies cannot change what was available at dispatch.
        with tempfile.TemporaryDirectory() as tmp:
            for e in events:
                if e["kind"] in ("planning","plan") and e["target"]=="implement":
                    if first=="east":
                        for item in e["observations"].get("timeline",[]):
                            item["ms"]+=1
                    elif e["observations"].get("last-split-ms"):
                        e["observations"]["last-split-ms"]+=1
            (Path(tmp)/"events.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Changed experiment history"):
                replay(Path(tmp),self.bridge)

    def test_learn_earlier_route(self):
        self.learn_route("east","west")

    def test_keep_earlier_route(self):
        self.learn_route("west","east")

    def test_isolated_strategy_revises_the_team(self):
        source=(Path(__file__).parent.parent/"fixtures/revise.lain").read_text()
        followup=(Path(__file__).parent.parent/"fixtures/refine.lain").read_text()
        driver,search,events=self.simulate({
            "reproduce":[None],
            "implement":[{"probe":"wrong"},{"split":source},{"probe":"fail"}],
            "implement/mapper":[None],
            "implement/alternate":[{"split":followup},None],
            "implement/alternate/best":[{"command":"fixed"},None]})
        plan=next(e["state"] for e in events if e["kind"]=="plan" and e["target"]=="implement")
        self.assertEqual(plan["trials"],[8,5,5,2])
        latest=next(e for e in events if e["kind"]=="plan" and e["target"]=="implement/alternate")
        self.assertEqual(latest["state"]["trials"],[5,8])
        self.assertEqual([e["sandbox_use"] for e in events if e.get("source")],[1,2])
        self.assertEqual(latest["observations"]["actors-left"],4)
        self.assertEqual(latest["observations"]["refutations"],1)
        self.assertGreater(latest["observations"]["elapsed-ms"],0)
        self.assertIn("Search observations",str(driver.calls[0]["messages"]))
        self.assertEqual(latest["prior"],plan["retained"])
        self.assertEqual(latest["state"]["retained"],plan["retained"])
        self.assertEqual(search.winner,"implement/alternate/best")
        self.assertTrue(driver.held)
        graph,origin=project_graph(search.path/"events.jsonl")
        self.assertIsNotNone(origin)
        self.assertEqual(graph["nodes"][0]["port"],"search")
        self.assertIn(["implement","strategy",4],[e[1:] for e in graph["events"]])
        self.assertIn(["implement/alternate/best","winner"],[e[1:] for e in graph["events"]])
        self.assertNotIn("strategy:revise",json.dumps(graph))
        private,_=project_graph(search.path/"events.jsonl",private_source=True)
        self.assertNotIn("PRIVATE",json.dumps(private))
        self.assertEqual(private["flows"][-1]["authored"],followup)
        self.assertEqual(private["flows"][-1]["measurements"],[5,8])
        self.assertEqual(private["flows"][-1]["prior"],plan["retained"])
        self.assertEqual(private["flows"][-1]["lineage"],plan["retained"])
        with self.assertRaisesRegex(ValueError,"Private planner code"):
            score.publish(search.path/"blocked.html",{"issues":[{"lain":{"graph":private}}]})
        self.assertFalse((search.path/"blocked.html").exists())
        for node in graph["nodes"][1:]:
            self.assertEqual(graph["events"][node["visibleAfter"]-1][1:3],[node["parent"],"planned"])
        self.assertEqual(replay(search.path,self.bridge)["plans"],2)

    def run_delegation(self,conditional):
        fixture="wake-repair" if conditional else "wake-eager"
        source=(Path(__file__).parent.parent/"fixtures"/(fixture+".lain")).read_text()
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"split":source}]+([] if conditional else [None]),
            "implement/author":[{"command":"fixed"}]})
        self.assertEqual(len(driver.calls),3 if conditional else 4)
        self.assertEqual(search.winner,"implement/author")
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        self.assertEqual(bool(driver.held),not conditional)
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def delayed_plan(self,reserve):
        plan=(Path(__file__).parent.parent/"fixtures/wake-repair.lain").read_text()
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],"implement":[{"split":plan}],
            "implement/author":[{"command":"fixed"}]},transport=DelayedReply,reserve=reserve)
        self.assertEqual(search.winner,"implement/author")
        self.assertEqual(len(driver.calls),3)
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        self.assertEqual(search.limits["reserve-after-ms"],reserve*1000)
        reservations=[e for e in events if e["kind"]=="sandbox_reserve"]
        claims=[e for e in events if e["kind"]=="sandbox_claimed"]
        self.assertEqual((len(reservations),len(claims)),(reserve,reserve))
        graph,_=project_graph(search.path/"events.jsonl")
        worker,=[d for d in graph["details"] if "sandboxUse" in d]
        self.assertEqual(worker.get("reserved",False),bool(reserve))
        self.assertEqual(worker["sandboxUse"],1)
        planned,=[e for e in events if e["kind"]=="planning"]
        self.assertEqual(planned["observations"]["sandbox-reserved"],reserve)
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)
        if reserve:
            r,=reservations
            request=next(e for e in events if e["id"]==r["request"])
            reply=next(e for e in events if e.get("requestId")==r["request"])
            self.assertTrue(request["seconds"]+1<=r["seconds"]<reply["seconds"]<planned["seconds"]<claims[0]["seconds"])
            self.assertNotIn(r["request"],json.dumps(graph))
            path=search.path/"events.jsonl"
            original=path.read_text()
            try:
                r["seconds"]=request["seconds"]+.01
                path.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,"Unexpected sandbox reservation"):
                    replay(search.path,self.bridge)
            finally:
                path.write_text(original)

    def test_start_planner_on_demand(self):
        self.delayed_plan(0)

    def test_reserve_during_model_call(self):
        self.delayed_plan(1)

    def test_unused_reservation_does_not_hold_join(self):
        class ShortDelay(DelayedReply):
            hold_seconds=1.5
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],"implement":[{"command":"fixed"}]},transport=ShortDelay)
        self.assertEqual(sum(e["kind"]=="sandbox_reserve" for e in events),1)
        self.assertFalse(any(e["kind"] in ("planning","sandbox_claimed") for e in events))
        self.assertEqual(replay(search.path,self.bridge)["plans"],0)

    def test_parent_continues_immediately(self):
        self.run_delegation(False)

    def dependency_case(self,early):
        fixture="upon-finding" if early else "upon-report"
        source=(Path(__file__).parent.parent/"fixtures"/(fixture+".lain")).read_text()
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],"implement":[{"split":source}],
            "implement/mapper":[{"share":"PRIVATE diagnosis"},{"done":"PRIVATE scope report"}],
            "implement/editor":[{"command":"fixed"}]},transport=MappingDriver)
        editor,=[c for c in driver.calls if c["role"]=="implement/editor"]
        self.assertEqual(len(driver.calls),5)
        self.assertEqual(search.winner,"implement/editor")
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        content=editor["messages"][1]["content"]
        self.assertIn("PRIVATE diagnosis",content)
        self.assertEqual("PRIVATE scope report" in content,not early)
        self.assertEqual("Job started on #" in content,early)
        self.assertEqual(bool(driver.delayed),early)
        file=search.path/"events.jsonl"
        graph,_=project_graph(file)
        self.assertNotIn("PRIVATE",json.dumps(graph))
        node,=[n for n in graph["nodes"] if n["id"]==search.winner]
        self.assertEqual(node["needs"],["implement/mapper"])
        self.assertEqual("upon" in node,early)
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)
        if early:
            waits=[d for d in graph["details"] if d.get("wake",{}).get("initial")]
            self.assertEqual([d["wake"]["state"] for d in waits],["waiting","evidence"])
            origin=waits[1]["wake"]["origin"]
            context=next(d for d in graph["details"] if d["owner"]==search.winner and "context" in d)
            self.assertLess(origin,waits[1]["visibleAfter"])
            self.assertEqual(context["context"]["sources"][0],origin)
            self.assertFalse(any(e["kind"]=="yielded" and e.get("target")=="implement/mapper" for e in events))

    def test_require_final_report(self):
        self.dependency_case(False)

    def test_start_on_finding(self):
        self.dependency_case(True)

    def test_withdraw_one_provider(self):
        source=provider_plan(withdraw=True)
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"split":source},{"drop":"mapper"},None],
            "implement/mapper":[None],"implement/counter":[{"share":"PRIVATE surviving evidence"},None],
            "implement/editor":[{"command":"fixed"}]},transport=SurvivingProvider,reserve=0)
        self.assertEqual(search.retired,{"implement/mapper"})
        self.assertEqual(search.winner,"implement/editor")
        author,=[c for c in driver.calls if c["role"]==search.winner]
        self.assertIn("PRIVATE surviving evidence",author["messages"][1]["content"])
        change,=[e for e in events if e.get("operation")=="withdraw"]
        self.assertEqual(change["output"]["watches"],{search.winner:["implement/counter"]})
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)
        path=search.path/"events.jsonl"
        graph,_=project_graph(path)
        pending=[d["wake"] for d in graph["details"] if d.get("wake",{}).get("initial")]
        self.assertEqual(pending[0]["roles"],["implement/mapper","implement/counter"])
        self.assertEqual(pending[-1]["roles"],["implement/counter"])
        self.assertEqual(pending[-1]["state"],"evidence")
        self.assertNotIn("PRIVATE",json.dumps(graph))
        original=path.read_text()
        try:
            change["output"]["watches"][search.winner]=["implement/mapper"]
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"withdraw.*diverged"):
                replay(search.path,self.bridge)
        finally:
            path.write_text(original)
            self.bridge("cancel",scope="policy-replay")

    def test_withdraw_last_provider(self):
        source=provider_plan(withdraw=True)
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"split":source},{"drop":"counter"},{"drop":"mapper"},{"command":"fixed"}],
            "implement/mapper":[None],"implement/counter":[None]},reserve=0)
        self.assertEqual(search.retired,{"implement/mapper","implement/counter","implement/editor"})
        self.assertEqual(search.winner,"implement")
        self.assertNotIn("implement/editor",[c["role"] for c in driver.calls])
        first,second=[e["output"] for e in events if e.get("operation")=="withdraw"]
        self.assertEqual(first["watches"],{"implement/editor":["implement/mapper"]})
        self.assertEqual(set(second["roles"]),{"implement/mapper","implement/editor"})
        self.assertEqual(driver.lab["checks"].count(("fail",None)),1)
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_providers_settle(self):
        source=provider_plan(settle=True)
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],"implement":[{"split":source}],
            "implement/mapper":[{"done":"PRIVATE scope"}],"implement/counter":[{"done":"PRIVATE count"}],
            "implement/editor":[{"command":"fixed"}]},reserve=0)
        author,=[c for c in driver.calls if c["role"]==search.winner]
        content=author["messages"][1]["content"]
        for suffix,summary in [("mapper","scope"),("counter","count")]:
            self.assertIn(f"Untrusted report from implement/{suffix}: PRIVATE {summary}",content)
            self.assertIn(f"Prerequisite implement/{suffix} finished",content)
        graph,_=project_graph(search.path/"events.jsonl")
        self.assertNotIn("PRIVATE",json.dumps(graph))
        self.assertIn("settled",[d["wake"]["state"] for d in graph["details"] if d.get("wake",{}).get("initial")])
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_withdraw_before_finding(self):
        source=(Path(__file__).parent.parent/"fixtures/upon-finding.lain").read_text()
        source="\n".join(line for line in source.splitlines() if not line.startswith("(define wake-on"))
        driver,search,_=self.simulate({"reproduce":[{"probe":"fail"}],
            "implement":[{"split":source},{"drop":"mapper"},{"command":"fixed"}],
            "implement/mapper":[None]})
        self.assertEqual(search.retired,{"implement/mapper","implement/editor"})
        self.assertFalse(any(c["role"]=="implement/editor" for c in driver.calls))
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_withdraw_after_finding(self):
        class DuringEdit(Driver):
            withdrawn=False
            held_edit=None
            def __call__(self,op,**kw):
                result=super().__call__(op,**kw)
                if op=="start" and kw.get("call",{}).get("role")=="implement/editor":
                    key=kw["call"]["id"]
                    self.held_edit=(key,self.pending.pop(key))
                if op=="withdraw":
                    self.withdrawn=True
                if op=="poll" and self.held_edit and self.withdrawn:
                    key,value=self.held_edit
                    result["ready"].append(dict(id=key,result=value))
                    self.held_edit=None
                return result
        source=(Path(__file__).parent.parent/"fixtures/upon-finding.lain").read_text()
        source=source.replace('"refutation"','"finding"')
        driver,search,events=self.simulate({"reproduce":[{"probe":"fail"}],
            "implement":[{"split":source},{"drop":"mapper"},{"done":"Yield to the editor"}],
            "implement/mapper":[{"share":"PRIVATE diagnosis"},None],
            "implement/editor":[{"command":"fixed"}]},transport=DuringEdit)
        self.assertTrue(driver.withdrawn)
        self.assertEqual(search.retired,{"implement/mapper"})
        self.assertEqual(search.winner,"implement/editor")
        selected=next(e["seconds"] for e in events if e["kind"]=="dispatch" and e["target"]==search.winner)
        withdrawn=next(e["seconds"] for e in events if e["kind"]=="retired" and e["target"]=="implement/mapper")
        self.assertLess(selected,withdrawn)
        self.assertLess(withdrawn,next(e["seconds"] for e in events if e["kind"]=="candidate"))
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_unmatched_edge_with_hard_dependency(self):
        source="""(define mapper (job "mapper" (data:vector) (data:vector "evidence") "Report"))
        (define independent (job "other" (data:vector) (data:vector "draft") "Advise"))
        (define edit (job "editor" (data:vector "other") (data:vector "patch") "Repair"))
        (define dependent (schedule:upon edit "mapper" (wake:on "refutation")))
        (define accepted (all-goals (all-goals dependent mapper) independent))
        (define wake-on (data:vector))"""
        driver,search,events=self.simulate({"reproduce":[{"probe":"fail"}],
            "implement":[{"split":source}],"implement/mapper":[{"done":"PRIVATE mapping"}],
            "implement/other":[{"done":"PRIVATE advice"}],"implement/editor":[{"command":"fixed"}]})
        editor,=[c for c in driver.calls if c["role"]=="implement/editor"]
        content=editor["messages"][1]["content"]
        self.assertIn("Untrusted report from implement/mapper: PRIVATE mapping",content)
        self.assertIn("Untrusted report from implement/other: PRIVATE advice",content)
        self.assertIn("Prerequisite implement/mapper finished",content)
        file=search.path/"events.jsonl"
        graph,_=project_graph(file)
        self.assertNotIn("PRIVATE",json.dumps(graph))
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)
        original=file.read_text()
        try:
            for change,reason in (("report","Changed or missing model briefing"),
                                  ("edge","Changed delegation condition"),("needs","Changed job dependencies")):
                changed=[json.loads(line) for line in original.splitlines()]
                offer=next(o for e in changed if e.get("operation")=="dispatch"
                           for o in e["inputs"]["board"]["offers"] if o["role"]=="implement/editor")
                if change=="report":
                    next(e for e in changed if e["kind"]=="yielded"
                         and e["target"]=="implement/mapper")["report"]="forged"
                elif change=="edge":
                    offer["watch"]["roles"]=["implement/other"]
                else:
                    offer["needs"]={}
                file.write_text("".join(json.dumps(e)+"\n" for e in changed))
                with self.assertRaisesRegex(ValueError,reason):
                    replay(search.path,self.bridge)
        finally:
            file.write_text(original)

    def test_parent_waits_through_verified_winner(self):
        self.run_delegation(True)

    def test_parent_rewrites_its_wake_rule(self):
        fixtures=Path(__file__).parent.parent/"fixtures"
        first=(fixtures/"wake-repair.lain").read_text()
        second=(fixtures/"wake-finding.lain").read_text()
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"split":first},{"split":second},{"command":"fixed"}],
            "implement/author":[{"command":"bad"},None],
            "implement/review":[{"share":"diagnosis from reviewer"},None]})
        plans=[e for e in events if e["kind"]=="plan" and e.get("source")]
        self.assertEqual([p["state"]["wake"] for p in plans],[["refutation"],["finding","refutation"]])
        self.assertEqual([p["state"]["trials"] for p in plans],[[2,1],[1,0]])
        self.assertEqual(plans[1]["prior"],plans[0]["state"]["retained"])
        self.assertEqual(plans[1]["observations"]["refutations"],1)
        self.assertEqual(len(plans[1]["state"]["retained"]),3)
        self.assertEqual(search.winner,"implement")
        requests=[c for c in driver.calls if c["role"]=="implement"]
        self.assertEqual(len(requests),3)
        self.assertIn("from implement/author (refutation)",requests[1]["messages"][1]["content"])
        self.assertIn("from implement/review (finding)",requests[2]["messages"][1]["content"])
        self.assertIn("diagnosis from reviewer",requests[2]["messages"][1]["content"])
        decisions=[e["output"] for e in events if e.get("operation")=="dispatch"]
        resumed=[o for d in decisions for o in d["agents"] if "watch" in o]
        self.assertEqual([o["signal"]["facts"][0]["kind"] for o in resumed],["refutation","finding"])
        for o in resumed:
            self.assertEqual(o["briefing"]["items"][0],o["signal"]["facts"][0])
        self.assertTrue(any(o.get("signal",{}).get("state")=="waiting" for d in decisions for o in d["deferred"]))
        graph,_=project_graph(search.path/"events.jsonl")
        origins={d["visibleAfter"]:d["fact"] for d in graph["details"] if "fact" in d}
        causes=[d for d in graph["details"] if d.get("wake",{}).get("state")=="evidence"]
        self.assertEqual([origins[d["wake"]["origin"]] for d in causes],["refutation","finding"])
        self.assertTrue(all(d["wake"]["origin"]<d["visibleAfter"] for d in causes))
        self.assertNotIn("diagnosis from reviewer",json.dumps(graph))
        self.assertNotIn("strategy:revise",json.dumps(graph))
        self.assertEqual(replay(search.path,self.bridge)["plans"],2)
        watch=next(o["watch"] for e in events if e.get("operation")=="dispatch"
                   for o in e["inputs"]["board"]["offers"] if "watch" in o)
        watch["since"]+=1
        path=search.path/"events.jsonl"
        original=path.read_text()
        try:
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Changed delegation condition"):
                replay(search.path,self.bridge)
        finally:
            path.write_text(original)

    def test_parent_recovers_stalled_team(self):
        fixtures=Path(__file__).parent.parent/"fixtures"
        first=(fixtures/"wake-timeout.lain").read_text()
        second=(fixtures/"wake-reorganize.lain").read_text()
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"split":first},{"split":second},{"command":"fixed"}],
            "implement/slow":[None],
            "implement/independent":[{"guard":"always"},None],
            "implement/fresh":[{"done":"diagnosis from fresh reviewer"}]},
            capacity=2,transport=StalledTeam)
        self.assertEqual(search.retired,{"implement/slow","implement/dependent"})
        self.assertEqual(search.winner,"implement")
        self.assertNotIn("implement/dependent",[c["role"] for c in driver.calls])
        self.assertEqual(driver.lab["cancelled"],next(c["id"] for c in driver.calls if c["role"]=="implement/slow"))
        self.assertCountEqual(driver.lab["checks"],[(t,p) for t in ("fail","always") for p in (None,"fixed")])
        plans=[e for e in events if e["kind"]=="plan" and e.get("source")]
        self.assertEqual([p["state"]["deadline"]["limit-ms"] for p in plans],[1500,6000])
        self.assertEqual(plans[1]["prior"],plans[0]["state"]["retained"])
        self.assertEqual(plans[1]["state"]["trials"],[1,0])
        self.assertEqual(plans[1]["observations"]["timeouts"],1)
        self.assertGreaterEqual(plans[1]["observations"]["last-wait-ms"],1500)
        dispatch=[e for e in events if e.get("operation")=="dispatch"]
        cut,=[e for e in dispatch if "withdraw" in e["output"]]
        self.assertEqual(cut["inputs"]["board"]["agents"],0)
        self.assertEqual(cut["output"]["withdraw"]["target"],"implement/slow")
        resumed=[o for e in dispatch for o in e["output"].get("agents",[]) if "watch" in o]
        self.assertEqual([o["signal"]["state"] for o in resumed],["expired","evidence"])
        requests=[c for c in driver.calls if c["role"]=="implement"]
        self.assertEqual(len(requests),3)
        self.assertIn("Delegation deadline reached",requests[1]["messages"][1]["content"])
        self.assertIn("Withdrawn: implement/slow",str(requests[1]["messages"]))
        self.assertIn("diagnosis from fresh reviewer",requests[2]["messages"][1]["content"])
        self.assertEqual(replay(search.path,self.bridge)["plans"],2)
        path=search.path/"events.jsonl"
        graph,_=project_graph(path)
        wakes=[(d["scheduling"],d["wake"]["state"],d["wake"]["limitMs"])
               for d in graph["details"] if "wake" in d]
        self.assertIn(("deadline","expired",1500),wakes)
        self.assertIn(("selected","expired",1500),wakes)
        self.assertIn(("selected","evidence",6000),wakes)
        self.assertNotIn("diagnosis from fresh reviewer",json.dumps(graph))
        original=path.read_text()
        try:
            cut["output"]["withdraw"]["target"]="implement/independent"
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Invalid deadline withdrawal"):
                project_graph(path)
            with self.assertRaisesRegex(ValueError,"dispatch.*diverged"):
                replay(search.path,self.bridge)
        finally:
            path.write_text(original)

    def test_parent_resumes_after_all_helpers_finish(self):
        source='(define wake-on (data:vector)) (define accepted (job "helper" (data:vector) (data:vector "evidence") "Review"))'
        driver,search,events=self.simulate({"reproduce":[{"probe":"fail"}],
            "implement":[{"split":source},{"command":"fixed"}],
            "implement/helper":[{"done":"No issue"}]})
        request=[c for c in driver.calls if c["role"]=="implement"][-1]
        self.assertIn("Delegated group finished",request["messages"][1]["content"])
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_unknown_wake_event_is_rejected(self):
        source='(define wake-on (data:vector "private")) (define accepted (job "helper" (data:vector) (data:vector "evidence") "Review"))'
        result=self.bridge("replay-plan",source=source,prior=[],observations={},revision=False)
        self.assertIn("wake-on",result["error"])

    def test_deadline_must_name_a_local_helper_and_positive_limit(self):
        for ms,target in [(0,"mapper"),(7200001,"mapper"),(1,"other")]:
            with self.subTest(ms=ms,target=target):
                source=SPLIT+f' (define wake-on (wake:within {ms} "{target}" (wake:on "finding")))'
                result=self.bridge("replay-plan",source=source,prior=[],observations={},revision=False)
                self.assertIn("wake-on limit",result["error"])

    def test_withdrawal_preserves_independent_work(self):
        driver,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],
            "implement":[{"split":SPLIT},{"drop":"mapper"},{"command":"fixed"},None],
            "implement/mapper":[None]})
        self.assertEqual(search.retired,{"implement/mapper","implement/next"})
        self.assertEqual(search.winner,"implement")
        self.assertNotIn("implement/next",[c["role"] for c in driver.calls])
        self.assertEqual(driver.lab["checks"].count(("fail",None)),1)
        self.assertTrue(any("Withdrawn" in str(c["messages"]) for c in driver.calls))
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_late_trial_does_not_wake_another_group(self):
        def action(kind,mode,group=1,duplicate=False,**options):
            budget=dict(actors=2,units=2,width=3,depth=1,trials=3)
            budget.update(options)
            return self.bridge("react",event=dict(kind=kind,mode=mode,current=2,group=group,budget=budget,
                               previous="pending" if duplicate else "unseen",patch=True,children=0,depth=0))
        self.assertEqual(action("observed","testing")["after"],"remember")
        self.assertEqual(action("observed","testing",2)["after"],"request")
        self.assertEqual(action("observed","thinking",2)["after"],"remember")
        self.assertEqual(action("guard","thinking",duplicate=True)["effect"],"prune")
        self.assertEqual(action("done","thinking")["after"],"finish")
        self.assertEqual(action("split","thinking",actors=1)["effect"],"compile")
        self.assertEqual(action("compiled","waiting",actors=2)["effect"],"delegate")
        self.assertEqual(action("try","thinking",units=3)["effect"],"fork")
        budget={"checks":4,"slots":3,"failures":1,"revisions":1,
                "remaining-ms":6000,"check-ms":6000,"last-plan-ms":0}
        self.assertEqual(action("revise","thinking",**budget)["effect"],"revise")
        for field,value in [("slots",4),("failures",0),("revisions",0),("last-plan-ms",6000),
                            ("remaining-ms",5500),("check-ms",5500)]:
            self.assertEqual(action("revise","thinking",**{**budget,field:value})["effect"],"skip-revision")
        self.assertEqual(action("revise","thinking",**{**budget,"last-plan-ms":150,
                               "check-ms":151})["effect"],"revise")
        for op,options in [("try",dict(units=1)),("try",dict(units=4)),
                           ("try",dict(trials=1)),("split",dict(actors=0)),
                           ("compiled",dict(actors=1)),("split",dict(depth=0))]:
            self.assertEqual(action(op,"thinking",**options),dict(effect="capacity",after="request"))

    def learn_assignment(self,direct,automatic=False,*,edition=None):
        def source(plan):
            return (Path(__file__).parent.parent/"fixtures"/(plan+".lain")).read_text()
        first=dict(source=source("observe-work"),tools={"read":"inspect"})
        second=dict(source=source("choose-work"),tools={"apply":"fixed"})
        steps=[{"split":first},{"split":second}]
        if automatic:
            steps=[{"split":dict(source=source("continue-work"),tools={"read":"inspect","apply":"fixed"})}]
        driver,search,events=self.simulate({"direct":direct,"reproduce":[{"probe":"fail"}],
                 "implement":steps,
                 "implement/analyst":[{"done":"PRIVATE include the right endpoint"}],
                 "implement/correct":[{"command":"fixed"}]},worker=InspectionFixture,edition=edition,
                 transport=DelayedInspection if edition else InspectionDriver)
        baseline,plan=[e for e in events if e["kind"]=="plan" and "source" in e]
        if automatic:
            self.assertTrue(baseline["state"]["continuation"])
            self.assertTrue(plan["reused"])
            self.assertEqual((plan["source"],plan["prior"]),(baseline["source"],baseline["prior"]))
            invocation,=[e for e in events if e.get("resume")]
            self.assertEqual(invocation["resume"],baseline["id"])
            self.assertEqual(invocation["grants"],["apply"])
            self.assertEqual([c["role"] for c in driver.calls].count("implement"),1)
        else:
            self.assertEqual(plan["prior"],baseline["state"]["retained"])
        policy=plan["state"]
        refs={item["source"]:item for item in plan["observations"]["timeline"]}
        a,b=[refs["implement/"+k] for k in ("analyst","sample")]
        self.assertEqual(policy["inputs"],[a["id"],b["id"]])
        earlier,later=(b,a) if direct else (a,b)
        self.assertLess(earlier["ms"],later["ms"])
        self.assertEqual([r["op"] for r in policy["retained"]],["load","rewrite"] if direct else ["load"])
        self.assertEqual(policy["waves"][0][0].get("tool"),"apply" if direct else None)
        self.assertEqual(len(search.journal.requests),5-int(direct)-int(automatic))
        self.assertEqual(search.trials,2 if direct else 1)
        self.assertEqual(search.winner,"implement/correct")
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        self.assertEqual(replay(search.path,self.bridge)["plans"],2)
        graph,_=project_graph(search.path/"events.jsonl")
        self.assertNotIn("PRIVATE",json.dumps(graph))
        self.assertEqual(sum(n.get("execution")=="tool" for n in graph["nodes"]),search.trials)
        if edition:
            first,last=[d for d in graph["details"] if "sandboxUse" in d]
            self.assertTrue(first["reserved"])
            self.assertIs(first["precompiled"],True)
            self.assertNotIn("precompiled",last)
            self.assertEqual("preparationMs" in first,edition==16)
            self.assertNotIn("preparationMs",last)
            self.assertEqual(last["plannerMs"]["startup"],0)
            for d in (first,last):
                begin=next(p["at"] for p in graph["details"] if p.get("budget")
                           and p["owner"]==d["owner"] and p["visibleAfter"]<d["visibleAfter"]
                           and (d==first or p["visibleAfter"]>first["visibleAfter"]))
                self.assertAlmostEqual(sum(d["plannerMs"].values()),(d["at"]-begin)*1000,delta=1.05)
            with tempfile.TemporaryDirectory() as tmp:
                journal=Path(tmp)/"events.jsonl"
                for bad in (dict(prepared_ns=0 if edition==16 else 1),dict(queue_ns=10**14),
                            dict(phases_ns={"startup":True}),dict(precompiled=1)):
                    journal.write_text("".join(json.dumps(dict(e,planner={**e["planner"],**bad})
                        if e is baseline else e)+"\n" for e in events))
                    with self.assertRaisesRegex(ValueError,"Invalid planner durations"):
                        project_graph(journal)
                with self.assertRaisesRegex(ValueError,"Invalid planner durations"):
                    replay(Path(tmp),self.bridge)
        if automatic:
            link,=[d["resume"] for d in graph["details"] if d.get("resume")]
            self.assertEqual(link["origin"],graph["flows"][1]["visibleAfter"])
            self.assertLess(link["wake"],graph["flows"][2]["visibleAfter"])
            with tempfile.TemporaryDirectory() as tmp:
                journal=Path(tmp)/"events.jsonl"
                invocation["resume"]="wrong"
                journal.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,"continuation invocation"):
                    project_graph(journal)
                if direct:
                    with self.assertRaisesRegex(ValueError,"continuation origin"):
                        replay(Path(tmp),self.bridge)

    def test_continuation_tool_first(self):
        self.learn_assignment(True,True)

    def test_reserved_runtime(self):
        self.learn_assignment(True,True,edition=15)

    def test_reserved_library(self):
        self.learn_assignment(True,True,edition=16)

    def test_continuation_analyst_first(self):
        self.learn_assignment(False,True)

    def test_continuation_before_join(self):
        source=(Path(__file__).parent.parent/"fixtures/continue-first.lain").read_text()
        packet=dict(source=source,tools={"read":"inspect","apply":"fixed"})
        driver,search,events=self.simulate({"implement":[{"split":packet}],"reproduce":[{"probe":"fail"}],
            "implement/analyst":[None]},transport=WaitingAnalyst,worker=InspectionFixture)
        self.assertEqual(len(driver.held),1)
        self.assertEqual(len(driver.calls),3)
        self.assertEqual(search.winner,"implement/correct")
        self.assertNotIn("implement/analyst",search.reports)
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        selected,=[o for e in events if e.get("operation")=="dispatch" for o in e["output"]["agents"]
                   if o["briefing"].get("continuation")=="invoke"]
        self.assertEqual(selected["signal"]["facts"][0]["source"],"implement/sample")
        self.assertEqual(replay(search.path,self.bridge)["plans"],2)

    def test_continuation_grant_is_spent(self):
        source=(Path(__file__).parent.parent/"fixtures/continue-first.lain").read_text()
        packet=dict(source=source.replace('"apply"','"read"'),tools={"read":"inspect"})
        driver,search,events=self.simulate({"implement":[{"split":packet},{"command":"fixed"}],
            "reproduce":[{"probe":"fail"}],"implement/analyst":[None]},
            transport=WaitingAnalyst,worker=InspectionFixture)
        self.assertEqual(search.trials,1)
        self.assertEqual(search.winner,"implement")
        self.assertNotIn("implement/correct",search.actors)
        self.assertIn("distinct tool",next(e["reason"] for e in events if e["kind"]=="rejected"))
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_continuation_keeps_parent_strategy(self):
        source='''(define retain-strategy
                    (strategy:fork strategy:root "(define automatic (network [x] false))"))
                  (define accepted (job "survey" (data:vector) (data:vector "evidence") "Survey"))
                  (define wake-on (data:vector "finding"))
                  (define on-wake (network [events now]
                    (strategy:continue
                      (job "correct" (data:vector) (data:vector "patch") "Choose the correction")
                      (data:vector "refutation"))))'''
        next_plan='''(define accepted
                       (job (if (strategy:measure strategy:prior "(automatic 0)") "wrong" "apply")
                            (data:vector) (data:vector "patch") "Make the correction"))
                     (define wake-on (data:vector "refutation"))'''
        _,search,events=self.simulate({
            "reproduce":[{"probe":"fail"}],"implement":[{"split":source}],
            "implement/survey":[{"done":"PRIVATE survey"}],
            "implement/correct":[{"split":next_plan}],
            "implement/correct/apply":[{"command":"fixed"}]})
        initial,resumed,child=[e for e in events if e["kind"]=="plan" and "source" in e]
        self.assertEqual(resumed["prior"],initial["prior"])
        self.assertNotIn("retained",resumed["state"])
        self.assertEqual(child["prior"],initial["state"]["retained"])
        self.assertEqual(search.winner,"implement/correct/apply")
        self.assertEqual(replay(search.path,self.bridge)["plans"],3)

    def test_learn_tool_job(self):
        self.learn_assignment(True)

    def test_keep_model_job(self):
        self.learn_assignment(False)

    def test_withdraw_running_tool(self):
        source="""(define scan (job "scan" (data:vector) (data:vector "evidence") "Diagnose"))
          (define next-job (job "consumer" (data:vector "scan") (data:vector "patch") "Apply"))
          (define accepted (all-goals (schedule:using scan "read") next-job))"""
        packet=dict(source=source,tools={"read":"slow"})
        driver,search,events=self.simulate({"implement":[{"split":packet},{"drop":"scan"},{"command":"fixed"}],
                 "reproduce":[{"probe":"fail"}]},worker=InterruptTrials)
        self.assertTrue(driver.lab["editing"].is_set() and driver.lab["comparison"].is_set())
        self.assertEqual(search.retired,{"implement/scan","implement/consumer"})
        self.assertEqual(len(search.changes),1)
        self.assertFalse(any(e.get("target")=="implement/scan" and e["kind"]=="shared" for e in events))
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","fixed")])
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_direct_failure_resumes_author(self):
        source="""(define edit (job "edit" (data:vector) (data:vector "patch") "Try edit"))
          (define accepted (schedule:using edit "apply"))
          (define wake-on (data:vector "refutation"))"""
        packet=dict(source=source,tools={"apply":"wrong"})
        driver,search,events=self.simulate({"implement":[{"split":packet},{"command":"fixed"}],
            "reproduce":[{"probe":"fail"}]},worker=SingleExperiment)
        self.assertEqual([c["role"] for c in driver.calls].count("implement"),2)
        self.assertIn("refutation",driver.calls[-1]["messages"][1]["content"])
        self.assertEqual(driver.lab["checks"],[("fail",None),("fail","wrong"),("fail","fixed")])
        self.assertEqual(search.winner,"implement")
        self.assertEqual(search.refutations,1)
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_direct_winner(self):
        source="""(define arm (network [name port]
          (schedule:using (job name (data:vector) (data:vector port) "Try one edit") name)))
          (define accepted (all-goals (arm "first" "draft") (arm "second" "patch")))
          (define wake-on (data:vector "refutation"))"""
        packet=dict(source=source,tools=dict(first="slow",second="fixed"))
        driver,search,events=self.simulate({"implement":[{"split":packet}],"reproduce":[{"probe":"fail"}]})
        self.assertEqual(len(driver.calls),2)
        self.assertEqual(search.winner,"implement/second")
        self.assertEqual(search.trials,2)
        self.assertEqual(len(search.actors),4)
        self.assertCountEqual(driver.lab["seeds"],[None,None])
        self.assertEqual([e["target"] for e in events if e["kind"]=="trial_start"],
                         ["implement/first","implement/second"])
        self.assertIn("implement/second",search.reports)
        self.assertNotIn("implement/first",search.reports)
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"events.jsonl"
            for kind,key,value,reason in [("trial_start","experiment","bad","changed experiment launch"),
                                          ("planning","seed","bad","Changed experiment scope"),
                                          ("yielded","report","bad","Changed experiment report")]:
                change=next(e for e in events if e["kind"]==kind and e.get("target")!="reproduce")
                old=change[key]
                change[key]=value
                p.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,reason):
                    replay(Path(tmp),self.bridge)
                change[key]=old
            # The first experiment still has its worker while the second
            # patch is being verified. A forged free slot must be rejected
            # even if it would make no difference to the chosen checks.
            board=next(e["inputs"]["board"] for e in events
                       if e.get("operation")=="dispatch" and e["output"]["checks"])
            self.assertEqual(board["tools"],2)
            board["tools"]+=1
            p.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Reused experiment capacity"):
                replay(Path(tmp),self.bridge)

    def test_direct_assignment_requires_grants(self):
        source=(Path(__file__).parent.parent/"fixtures/inspect.lain").read_text()
        missing=dict(source=source,tools=dict(singleton="unused"))
        duplicate=dict(source=source.replace('"endpoint"','"singleton"'),tools=dict(singleton="unused"))
        invalid=dict(source=source.replace('"evidence-low"','"probe"'),tools=dict(singleton="unused",endpoint="unused"))
        driver,search,events=self.simulate({"implement":[{"split":p} for p in (missing,duplicate,source,invalid)]
                                          +[{"command":"fixed"}],"reproduce":[{"probe":"fail"}]})
        self.assertFalse(any(e["kind"]=="trial_start" for e in events))
        denied=[e for e in events if e["kind"]=="rejected"]
        self.assertEqual(len(denied),4)
        self.assertTrue(all("distinct tool" in e["reason"] for e in denied[:3]))
        self.assertIn("tool job",denied[3]["reason"])
        self.assertEqual((len(search.actors),search.trials),(2,0))
        self.assertEqual(replay(search.path,self.bridge)["plans"],0)

    def test_direct_job_waits_for_report(self):
        source="""(define scout (job "look" (data:vector) (data:vector "evidence") "Diagnose"))
          (define edit (job "edit" (data:vector "look") (data:vector "patch") "Try edit"))
          (define accepted (all-goals (schedule:using edit "apply") scout))
          (define wake-on (data:vector "refutation"))"""
        packet=dict(source=source,tools={"apply":"fixed","unused":"other"})
        driver,search,events=self.simulate({"implement":[{"split":packet}],"reproduce":[{"probe":"fail"}],
                 "implement/look":[{"done":"Ready"}]},worker=SingleExperiment)
        self.assertEqual(len(search.journal.requests),3)
        held=[offer for e in events if e.get("operation")=="dispatch" for offer in e["output"]["deferred"]
              if offer.get("subject")==search.candidate.stem]
        self.assertEqual([(o["role"],o["signal"]["state"]) for o in held],[("implement","settled")])
        self.assertEqual(driver.lab["seeds"],[None])
        self.assertEqual(search.winner,"implement/edit")
        self.assertLess(next(e["seconds"] for e in events if e["kind"]=="yielded" and e["target"]=="implement/look"),
                        next(e["seconds"] for e in events if e["kind"]=="trial_start"))
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)

    def test_direct_job_freezes_before_concurrent_edit(self):
        source="""(define edit (job "edit" (data:vector) (data:vector "patch") "Try edit"))
          (define accepted (schedule:using edit "apply"))"""
        packet=dict(source=source,tools={"apply":"fixed"})
        driver,search,events=self.simulate({"implement":[{"command":"seed"},
            {"alongside":[{"split":packet},{"command":"later"}]},{"probe":"fail"},None],
            "reproduce":[None]},worker=SingleExperiment,transport=AfterEdit)
        self.assertEqual(driver.lab["seeds"],["seed"])
        self.assertEqual(search.winner,"implement/edit")
        self.assertEqual(search.changes[search.actors["implement"].patch][1].read_text(),"later")
        self.assertEqual(replay(search.path,self.bridge)["paired"],1)

    def test_denied_split_creates_no_process(self):
        driver,search,events=self.simulate({
            "solver":[{"split":"invalid source"},{"probe":"fail"},{"command":"fixed"}]},capacity=1)
        self.assertFalse(any(e["kind"]=="planning" for e in events))
        self.assertIn("Outside the available budget",str(driver.calls[1]["messages"]))
        self.assertEqual(len(search.actors),1)

    def test_isolated_planners_are_scoped_to_one_solve(self):
        def start(scope,source=SPLIT):
            self.bridge("start",scope=scope,id="same",source=source)

        def finish(scope):
            deadline=time.monotonic()+55
            while time.monotonic()<deadline:
                ready=self.bridge("poll",scope=scope)["ready"]
                if ready:
                    row,=ready
                    self.assertEqual(row["id"],"same")
                    return row
                time.sleep(.025)
            self.fail("No isolated planner result")

        for scope in ("left","right"):
            limits=self.bridge("seek",scope=scope)["limits"]
            self.assertEqual((limits["planner-idle"],limits["planner-uses"]),(1,4))
        try:
            self.assertFalse(self.bridge("ready")["idle"])
            start("left")
            start("right")
            self.bridge("cancel-one",scope="left",id="same")
            first=finish("right")
            self.assertEqual(first["sandbox-use"],1)
            self.assertIs(first["precompiled"],True)
            self.assertIn("waves",first["result"])
            self.assertEqual(self.bridge("poll",scope="left")["ready"],[])
            # A ready process may retain its library, never the last bindings.
            start("right","(define accepted first-check)")
            second=finish("right")
            self.assertEqual(second["sandbox-use"],2)
            self.assertNotIn("precompiled",second)
            self.assertIn("error",second["result"])
            start("right")
            third=finish("right")
            self.assertEqual(third["sandbox-use"],3)
            self.assertEqual(third["result"],first["result"])
            self.bridge("seek",scope="right")
            start("right")
            restarted=finish("right")
            self.assertEqual(restarted["sandbox-use"],1)
            self.assertIs(restarted["precompiled"],True)
        finally:
            for scope in ("left","right"):
                self.bridge("cancel",scope=scope)

    def test_replay_rejects_an_effect_or_changed_decision(self):
        recorded=[]
        replayed=Decisions(lambda op,**_: recorded.append(op) or dict(answer=True))
        with self.assertRaisesRegex(ValueError,"Unsupported replay"):
            replayed.check(dict(operation="start",inputs={}))
        self.assertEqual(recorded,[])
        with self.assertRaisesRegex(ValueError,"diverged"):
            replayed.check(dict(index=1,operation="seek",inputs={"capacity":None,"reserve":1},output=dict(answer=1)))

    def test_policy_requires_evidence_and_respects_capacity(self):
        offers=[dict(id="blocked",kind="delegate",needs={"first":True}),
                dict(id="other",kind="continue",needs={}),
                dict(id="inspect",kind="trial",needs={}),
                dict(id="test",kind="verify",needs={})]
        def choose(done):
            return self.bridge("dispatch",board=dict(offers=offers,done=done,tools=1,agents=1,
                               alternatives=[],requirements=[],observations=[],inflight=0,
                               **{"pending-tests":0}))
        self.assertEqual(choose({})["agents"][0]["id"],"other")
        self.assertEqual(choose({"first":True})["agents"][0]["id"],"blocked")
        offers[0]["needs"]={"implement/first":True}
        self.assertEqual(choose({"other/first":True})["agents"][0]["id"],"other")
        self.assertEqual(choose({"implement/first":True})["agents"][0]["needs"],offers[0]["needs"])
        self.assertEqual(choose({})["tools"][0]["id"],"test")
        mixed=self.bridge("dispatch",board=dict(offers=offers,done={},tools=2,agents=0,
                          alternatives=[],requirements=[],observations=[],inflight=1,
                          **{"pending-tests":0}))
        self.assertEqual([x["id"] for x in mixed["tools"]],["test","inspect"])

    def test_isolated_priority_controls_dispatch(self):
        plan=(Path(__file__).parent.parent/"fixtures/schedule.lain").read_text()
        driver,search,events=self.simulate({
            "reproduce":[None], "implement":[{"split":plan},None],
            "implement/probe":[{"probe":"fail"}],
            "implement/editor":[{"command":"fixed"},None],
            "implement/mapper":[None]})
        selected=next(e["output"] for e in events if e.get("operation")=="dispatch" and
                      any(o["role"]=="implement/probe" for o in e["output"]["agents"]))
        self.assertEqual([(o["role"],o["rank"]) for o in selected["agents"]],
                         [("implement/probe",0),("implement/editor",1)])
        self.assertEqual(search.winner,"implement/editor")
        graph,_=project_graph(search.path/"events.jsonl")
        self.assertTrue(any(d.get("scheduling")=="selected" and d["owner"]=="implement/probe"
                            and d["rank"]==0 and d["phase"]=="open" for d in graph["details"]))
        self.assertEqual(replay(search.path,self.bridge)["plans"],1)
        # Alter a phase unused at this step. Matching output alone is insufficient.
        offer=next(o for e in events if e.get("operation")=="dispatch"
                   for o in e["inputs"]["board"]["offers"] if o["role"]=="implement/probe")
        offer["priority"]["repair"]=0
        (search.path/"events.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events))
        with self.assertRaisesRegex(ValueError,"Priority differs"):
            replay(search.path,self.bridge)

    def test_ranking_and_deferral(self):
        scope="rank"
        def send(op,**kw):
            return self.bridge(op,scope=scope,**kw)
        tickets={t["role"]:t for t in send("seek")["pending"]}
        offers=[dict(id="new",kind="delegate",needs={},priority=dict(open=0,verify=3,repair=2)),
                dict(id="author",kind="continue",needs={},priority=dict(open=1,verify=0,repair=0),subject="a"),
                dict(id="other",kind="continue",needs={},priority=dict(open=2,verify=1,repair=3),subject="b"),
                dict(id="blocked",kind="delegate",needs={"missing":True},priority=dict(open=0,verify=0,repair=0))]
        board=dict(offers=offers,done={},tools=1,agents=1,inflight=0,
                   alternatives=[],requirements=[dict(id="check")],observations=[],**{"pending-tests":0})
        def expect(phase,choice,held):
            d=send("dispatch",board=board)
            self.assertEqual(d["phase"],phase)
            self.assertEqual([o["id"] for o in d["agents"]],choice)
            self.assertEqual([o["id"] for o in d["deferred"]],held)
        expect("open",["new"],[])
        waiting=dict(board,**{"pending-tests":1,"base-owners":["probe"]},alternatives=["a"])
        held=send("dispatch",board=waiting)
        self.assertEqual(held["checks"],[])
        self.assertEqual([o["id"] for o in held["deferred"]],["author"])
        self.assertEqual([o["id"] for o in held["agents"]],["other"])
        send("resume",ticket=tickets["reproduce"]["ticket"],value=True)
        board["alternatives"]=["a"]
        expect("verify",["other"],["author"])
        extra=[dict(id=k,kind=k,needs={}) for k in ("trial","base","command")]
        mix=send("dispatch",board=dict(board,offers=offers+extra,tools=3))
        self.assertEqual(mix["checks"],[dict(candidate="a",tests=["check"])])
        self.assertEqual([o["id"] for o in mix["tools"]],["base","trial"])
        failed="a"*64
        board["observations"]=[dict(candidate="a",test="check",kind="pending",experiment=failed)]
        expect("verify",["other"],["author"])
        board["observations"][0]["kind"]="failed"
        send("resume",ticket=tickets["implement"]["ticket"],value=False,experiment=failed)
        expect("repair",["author"],[])
        board["observations"].append(dict(candidate="a",test="slow",kind="pending",experiment="b"*64))
        expect("repair",["author"],[])

    def test_only_current_verified_evidence_can_finish(self):
        scope = "evidence"
        def send(op,**kw):
            return self.bridge(op,scope=scope,**kw)
        tickets={t["role"]:t for t in send("seek")["pending"]}
        for kind,observation,verdict,tell in (
                ("probe",False,"accept",True), ("probe",True,"reject",True),
                ("guard",False,"reject",False), ("guard",True,"accept",False),
                ("verify","unknown","unknown",False), ("verify",False,"reject",True),
                ("verify",True,"accept",False)):
            decision=send("judge",event=dict(kind=kind,observed=observation))
            self.assertEqual((decision["decision"],decision["tell"]),(verdict,tell))
        board=dict(offers=[],done={},tools=1,agents=0,inflight=1,alternatives=["x","y"],
                   requirements=[dict(id="regression"),dict(id="guard")],
                   observations=[],**{"pending-tests":0})
        def decide():
            return send("dispatch",board=board)
        self.assertEqual(decide()["checks"],[])
        send("resume",ticket=tickets["reproduce"]["ticket"],value=True)
        self.assertEqual(sum(len(x["tests"]) for x in decide()["checks"]),1)
        def row(candidate,test,kind):
            return dict(candidate=candidate,test=test,kind=kind,experiment="a"*64)
        board["observations"]=[row("x","regression","passed"),row("y","guard","passed")]
        self.assertEqual(decide()["winner"],"none")
        board["observations"].append(row("x","guard","failed"))
        self.assertEqual(decide()["pruned"],[])
        send("resume",ticket=tickets["implement"]["ticket"],value=False,experiment="a"*64)
        self.assertEqual(decide()["pruned"],["x"])
        board["observations"].append(row("y","regression","passed"))
        board["pending-tests"]=1
        self.assertEqual(decide()["winner"],"none")
        board["pending-tests"]=0
        self.assertEqual(decide()["winner"],"y")
        # A supported join takes precedence over a simultaneous helper deadline.
        watch=dict(roles=["implement/slow"],target="implement/slow",since=0,on=["finding"],
                   **{"since-ms":100,"limit-ms":500})
        board.update(offers=[dict(id="parent",kind="continue",role="implement",needs={},watch=watch)],
                     retired=[],inbox=dict(facts=[]),**{"now-ms":600})
        result=decide()
        self.assertEqual(result["winner"],"y")
        self.assertNotIn("withdraw",result)
        board["offers"]=[]
        board["requirements"].append(dict(id="new-guard"))
        self.assertEqual(decide()["winner"],"none")
        self.assertEqual(decide()["checks"],[dict(candidate="y",tests=["new-guard"])])

    def test_remote_arrival_during_reaction(self):
        from types import SimpleNamespace
        available=[dict(id="second",result={})]
        def send(op,**kw):
            self.assertEqual(op,"poll")
            batch=available[:]
            available.clear()
            return dict(ready=batch)
        search=Exploration({},None,None,send,SimpleNamespace(start=time.monotonic()),{})
        for key in ["first","second","still-running"]:
            search.remote[key]=Effect("model",Actor(key,""),({},))
        order=[]
        def receive(actor,result,call):
            order.append(actor.role)
            if actor.role=="second":
                available.append(dict(id="first",result={},**{"queue-ns":1}))
            else:
                self.assertEqual(result["delivery"]["queue_ns"],1)
        search.model=receive
        search.poll()
        self.assertEqual(order,["second","first"])
        self.assertEqual(list(search.remote),["still-running"])

    def test_arrivals_during_feedback_share_the_next_decision(self):
        from concurrent.futures import Future
        search=Exploration({},None,None,None,None,{})
        a=Actor("solver","")
        jobs=[Future() for _ in range(4)]
        for job in jobs:
            search.track(job,Effect("command",a,()))
        received=[]
        def consume(effect,result):
            received.append(result)
            if result==2:
                jobs[1].set_result(1)
        search.consume=consume
        jobs[2].set_result(2)
        jobs[0].set_result(0)
        search.poll()
        self.assertEqual(received,[2,0,1])
        self.assertEqual(list(search.local),[jobs[3]])

    def test_pinned_evidence_across_turns(self):
        actions=[{"probe":"wrong"},{"probe":"fail"}]
        actions.extend({"guard":"keep-"+str(i)} for i in range(5))
        actions.extend({"share":"noise "+str(i)} for i in range(4))
        actions.append({"command":"fixed"})
        driver,search,events=self.simulate({"solver":actions},capacity=1)
        system,issue=driver.calls[-1]["messages"][:2]
        self.assertNotIn('"split"',system["content"])
        self.assertIn('"try"',system["content"])
        board=issue["content"]
        self.assertIn("The regression is established",board)
        self.assertIn("refutation",board)
        self.assertIn("wrong",board)
        self.assertIn("probe fail",board)
        for i in range(5):
            self.assertIn("guard keep-"+str(i),board)
        last=[e["briefing"] for e in events if e["kind"]=="model_request"][-1]
        self.assertEqual(last["checks"],list(search.checks))
        self.assertEqual(last["goals"],["implement"])
        self.assertIn(1,last["items"])
        self.assertEqual(len(last["items"]),8)
        self.assertEqual(len(set(last["items"])),8)
        self.assertEqual(len(driver.lab["checks"]),13)
        graph,_=project_graph(search.path/"events.jsonl")
        ctx=[d for d in graph["details"] if "context" in d][-1]
        packet=ctx["context"]
        self.assertEqual(packet["checks"],6)
        self.assertEqual(packet["open"],["implement"])
        self.assertTrue(all(i<ctx["visibleAfter"] for i in packet["sources"]))
        self.assertEqual([graph["events"][i-1][2] for i in packet["sources"]],["shared"]*8)
        for word in ("noise","wrong","keep-","public check result",last["evidence"]):
            self.assertNotIn(word,json.dumps(graph))
        self.assertEqual(replay(search.path,self.bridge)["briefings"],len(driver.calls))
        with tempfile.TemporaryDirectory() as tmp:
            last["items"].remove(1)
            (Path(tmp)/"events.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Changed or missing model briefing"):
                replay(Path(tmp),self.bridge)

    def test_briefing_selects_each_actors_evidence(self):
        rows=[dict(id=1,kind="refutation",subject="old"),dict(id=2,kind="trial",subject="a"),
              dict(id=3,kind="trial",subject="b")]
        rows.extend(dict(id=i,kind="trial",subject="other") for i in range(4,17))
        offers=[dict(id=name,role=name,needs={},kind="continue",priority={},subject=name,patch="",
                     depth=i,children=False) for i,name in enumerate(["a","b"])]
        board=dict(agents=2,tools=1,done={},offers=offers,alternatives=[],observations=[],
                   inbox=dict(facts=rows,actors=1,trials=1),requirements=[],inflight=0,
                   **{"pending-tests":0})
        dispatch=self.bridge("dispatch",board=board,scope="inbox")
        for i,o in enumerate(dispatch["agents"]):
            packet=o["briefing"]
            ids=[f["id"] for f in packet["items"]]
            self.assertEqual(ids,[2+i,1,16,15,14,13,12,11])
            self.assertEqual(packet["split"],bool(i))
            self.assertEqual(packet.get("timeline",False),bool(i))
            self.assertEqual(packet.get("views",False),bool(i))
            self.assertFalse(packet["fork"])
            guide={s["id"] for s in packet["guide"]}
            self.assertIn("verification",guide)
            self.assertNotIn("trials",guide)
            for name in ("history","tools","worlds","routing","delegation","hedge"):
                self.assertEqual(name in guide,bool(i))
            if i:
                tools=next(s["text"] for s in packet["guide"] if s["id"]=="tools")
                self.assertIn("schedule:hedge",tools)
                self.assertNotIn("ordinary dependencies only",tools)
        board.update(alternatives=["a"],requirements=[dict(id="check")])
        decision=self.bridge("dispatch",board=board,scope="inbox")
        self.assertEqual([x["role"] for x in decision["agents"]],["b"])
        self.assertNotIn("briefing",decision["deferred"][0])
        self.assertIn("in progress",decision["agents"][0]["briefing"]["hint"])

    def test_verdict_time_is_not_serial_check_count(self):
        self.bridge("seek",capacity=1)
        history=[dict(candidate="bad",test=k,kind=v,ms=ms)
                 for k,v,ms in [("pass","passed",2),("fast","failed",3),("slow","failed",100)]]
        def compare(slots,cost=1):
            return self.bridge("compare",event={"checks":["pass","fast","slow"],"slots":slots,
                "current":[],"proposal":[1,2,0],"observations":history,"planning-ms":cost})
        serial=compare(1)
        self.assertEqual((serial["before"],serial["after"],serial["reason"]),(2,1,"incumbent"))
        self.assertEqual(serial["timing"],dict(before=5,after=100,planning=1,slots=1))
        # A later failure overtakes the first one on a different worker.
        parallel=compare(2)
        self.assertEqual(parallel["timing"],dict(before=3,after=5,planning=1,slots=2))
        self.assertFalse(parallel["accepted"])
        self.assertEqual(compare(3)["timing"],dict(before=3,after=3,planning=1,slots=3))
        for row in history:
            row["kind"]="passed"
        self.assertEqual(compare(2)["timing"],dict(before=102,after=100,planning=1,slots=2))
        self.assertTrue(compare(2)["accepted"])
        self.assertEqual(compare(2,2)["reason"],"cost")
        history[1]["kind"]="unknown"
        self.assertEqual(compare(2)["reason"],"insufficient")

    def test_cheap_checks_skip_the_sandbox(self):
        class Cheap(CheckOrderFixture):
            def timed_check(self,command,patch):
                return (*self.check(command,patch),1)
        actions=[{"probe":"fail"},{"guard":"alpha"},{"guard":"beta"},{"guard":"critical"},
                 {"command":"fault-one"},{"revise":"invalid source"},{"command":"fixed"}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=Cheap)
        self.assertFalse(any(e["kind"]=="planning" for e in events))
        self.assertNotIn('"revise"',driver.calls[5]["messages"][0]["content"])
        self.assertIn("No check-order experiment available",str(driver.calls[6]["messages"]))
        self.assertEqual(sorted(cmd for cmd,p in driver.lab["checks"] if p=="fixed"),
                         ["alpha","beta","critical","fail"])
        self.assertEqual(replay(search.path,self.bridge)["comparisons"],0)

    def test_selective_release(self):
        driver,search,events=self.simulate({"solver":[{"probe":"fail"},{"guard":"slow"},
            {"command":"bad"},{"command":"fixed"}]},capacity=1,worker=ReleaseFixture)
        self.assertTrue(driver.lab["repair"].is_set() and driver.lab["comparison"].is_set())
        self.assertEqual(len(driver.calls),4)
        self.assertEqual(search.refutations,1)
        self.assertEqual(sorted(r["kind"] for r in search.results.values()),
                         ["cancelled","failed","passed","passed"])
        self.assertNotIn("late result",str(driver.calls))
        cut,=[e for e in events if e["kind"]=="check_interrupt"]
        end,=[e for e in events if e["kind"]=="check_released"]
        pruned,=[e for e in events if e["kind"]=="pruned" and "sha256" in e]
        self.assertEqual(cut["sha256"],pruned["sha256"])
        self.assertEqual(end["experiment"],cut["experiment"])
        fixed=next(e for e in events if e.get("operation")=="dispatch" and
                   any(g["candidate"]==search.candidate.stem for g in e["output"]["checks"]))
        self.assertLess(events.index(pruned),events.index(cut))
        self.assertLess(events.index(cut),events.index(fixed))
        self.assertLess(events.index(fixed),events.index(end))
        board=fixed["inputs"]["board"]
        self.assertEqual(board["tools"],2)
        self.assertEqual(len(fixed["output"]["checks"][0]["tests"]),2)
        self.assertEqual(replay(search.path,self.bridge)["released"],1)
        path=search.path/"events.jsonl"
        graph,_=project_graph(path)
        releases=[r for r in graph["details"] if "release" in r]
        self.assertEqual([r["release"] for r in releases],["stopping","released"])
        self.assertEqual([graph["events"][r["origin"]-1][2] for r in releases],["pruned","check-interrupt"])
        self.assertTrue(all(r["slot"]==2 and r["candidate"]=="Patch 1" for r in releases))
        self.assertNotIn(cut["experiment"],json.dumps(graph))
        original=path.read_text()
        try:
            for record,field,value,error in [
                (board,"tools",3,"before release"),
                (cut,"sha256",search.candidate.stem,"Mismatched check interruption"),
                (end,"test","unknown","Mismatched check interruption")]:
                saved=record[field]
                record[field]=value
                path.write_text("".join(json.dumps(e)+"\n" for e in events))
                record[field]=saved
                with self.assertRaisesRegex(ValueError,error):
                    replay(search.path,self.bridge)
                if record is not board:
                    reason="Invalid check interruption" if record is cut else "Invalid interruption event"
                    with self.assertRaisesRegex(ValueError,reason):
                        project_graph(path)
            for removed,error in [(cut,"Missing check interruption"),
                                  (end,"Incomplete check interruption|before release")]:
                path.write_text("".join(json.dumps(e)+"\n" for e in events if e is not removed))
                with self.assertRaisesRegex(ValueError,error):
                    replay(search.path,self.bridge)
        finally:
            path.write_text(original)

    def changing_failure(self,adaptive):
        name="retry-order" if adaptive else "check-order"
        policy=(Path(__file__).parent.parent/"fixtures"/(name+".lain")).read_text()
        actions=[{"probe":"fail"},{"guard":"alpha"},{"guard":"beta"},{"guard":"critical"},
                 {"command":"first"},{"revise":policy},{"command":"shift"},
                 {"command":"repeat"},{"command":"fixed"}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=ChangingFailureFixture)
        self.assertEqual(len(driver.calls),9)
        verdict,=[e["output"] for e in events if e.get("operation")=="compare"]
        self.assertTrue(verdict["accepted"])
        self.assertIs(verdict["adaptive"],adaptive)
        self.assertEqual(verdict["prior-slot"],4)
        self.assertEqual(verdict["challenger"],[4,3,2,1])
        self.assertEqual(search.refutations,3)
        self.assertEqual(search.last_failure,1)
        self.assertEqual([a["op"] for a in search.incumbent],["load","rewrite"] if adaptive else ["load"])
        self.assertEqual([len(x) for x in search.ranking["after"]] if adaptive else [],[4]*5 if adaptive else [])
        journal=search.path/"events.jsonl"
        graph,_=project_graph(journal)
        self.assertNotIn("order:retry",json.dumps(graph))
        dispatched={}
        origins={}
        for d in graph["details"]:
            for group in d.get("verification",[]):
                key=group["candidate"]
                dispatched.setdefault(key,[]).extend(group["slots"])
                if "priorSlot" in group:
                    prior=next(p for p in graph["details"] if p.get("evidence")=="check" and
                               p["visibleAfter"]==group["origin"])
                    self.assertLess(prior["visibleAfter"],d["visibleAfter"])
                    self.assertFalse(prior["value"])
                    self.assertEqual(prior["slot"],group["priorSlot"])
                    origins[key]=prior["slot"]
        self.assertEqual(origins,{"Patch 2":4,"Patch 3":1,"Patch 4":1} if adaptive else {})
        self.assertEqual(dispatched["Patch 1"],[1,2,3,4])
        self.assertEqual(dispatched["Patch 2"],[4,3,2,1])
        self.assertEqual(dispatched["Patch 3"],[1,4,3] if adaptive else [4,3,2,1])
        self.assertEqual(dispatched["Patch 4"],[1,4,3,2] if adaptive else [4,3,2,1])
        self.assertCountEqual([c for c,p in driver.lab["checks"] if p=="fixed"],["fail","alpha","beta","critical"])
        if adaptive:
            cancelled=[e for e in events if e["kind"]=="check_interrupt"]
            self.assertEqual(len(cancelled),2)
            self.assertTrue(all(r["kind"]!="cancelled" or "ms" not in r for r in search.results.values()))
        self.assertEqual(replay(search.path,self.bridge)["comparisons"],1)
        if adaptive:
            before=next(e["inputs"]["board"] for e in events if e.get("operation")=="dispatch")
            before["prior-slot"]=4
            original=journal.read_text()
            try:
                journal.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,"Changed dispatch predecessor"):
                    replay(search.path,self.bridge)
                with self.assertRaisesRegex(ValueError,"Invalid check predecessor"):
                    project_graph(journal)
            finally:
                journal.write_text(original)

    def test_fixed_order_after_shift(self):
        self.changing_failure(False)

    def test_adaptive_order_after_shift(self):
        self.changing_failure(True)

    def test_learned_order_changes_later_checks(self):
        fixtures=Path(__file__).parent.parent/"fixtures"
        challenger=(fixtures/"check-order.lain").read_text()
        undo=(fixtures/"restore-order.lain").read_text()
        actions=[{"probe":"fail"},{"guard":"alpha"},{"guard":"beta"},{"guard":"critical"},
                 {"command":"fault-one"},{"revise":challenger},{"revise":undo},{"revise":undo},
                 {"command":"fault-two"},{"command":"fixed"}]
        driver,search,events=self.simulate({"solver":actions},capacity=1,worker=CheckOrderFixture)
        cases=[e for e in events if e.get("operation")=="compare"]
        self.assertEqual([(e["output"]["before"],e["output"]["after"],e["output"]["reason"])
                          for e in cases],[(4,1,"improved"),(1,4,"incumbent")])
        self.assertEqual(len([e for e in events if e["kind"]=="planning"]),2)
        self.assertEqual([e["sandbox_use"] for e in events if e.get("source")],[1,2])
        self.assertTrue(any("already tried" in str(c["messages"]) for c in driver.calls))
        self.assertEqual(search.ranking,[12,11,10,9])
        self.assertEqual([a["op"] for a in search.incumbent],["load"])
        self.assertIn('"revise"',driver.calls[5]["messages"][0]["content"])
        self.assertIn("failed in 1000 ms",driver.calls[5]["messages"][1]["content"])
        self.assertIn("21000 → 1000 ms",str(driver.calls[6]["messages"]))
        self.assertNotIn('"revise"',driver.calls[0]["messages"][0]["content"])
        self.assertTrue(driver.lab["repair"].is_set())
        checks=lambda patch:sorted(k for k,v in driver.lab["checks"] if v==patch)
        self.assertEqual(checks("fault-one"),["alpha","beta","critical","fail"])
        self.assertEqual(checks("fault-two"),["alpha","beta","critical"])
        self.assertEqual(checks("fixed"),checks("fault-one"))
        self.assertEqual(search.refutations,2)
        self.assertEqual(len(search.actors),1)
        self.assertEqual(len(cases[0]["output"]["cases"]),1)
        self.assertEqual(cases[0]["output"]["cases"],cases[1]["output"]["cases"])

        graph,_=project_graph(search.path/"events.jsonl")
        comparisons=[d["comparison"] for d in graph["details"] if "comparison" in d]
        self.assertEqual([d["sandboxUse"] for d in graph["details"] if "sandboxUse" in d],[1,2])
        start=next(e["seconds"] for e in events if e["kind"]=="planning")
        end=next(e["seconds"] for e in events if e["kind"]=="plan" and e.get("revision"))
        self.assertEqual(comparisons[0],dict(before=4,after=1,reason="improved",
            timing=dict(before=21000,after=1000,planning=round((end-start)*1000),slots=3),
            incumbent=[1,2,3,4],challenger=[4,3,2,1],cases=["Patch 1"]))
        self.assertEqual(comparisons[1]["incumbent"],[4,3,2,1])
        actual={}
        for d in graph["details"]:
            for group in d.get("verification",[]):
                actual.setdefault(group["candidate"],[]).extend(group["slots"])
        self.assertEqual(actual,{"Patch 1":[1,2,3,4],"Patch 2":[4,3,2],"Patch 3":[4,3,2,1]})
        self.assertNotIn("reverse-order",json.dumps(graph))
        self.assertEqual(replay(search.path,self.bridge)["comparisons"],2)
        def broken_child(op,**args):
            if op=="replay-plan":
                return {"error":"Isolated planner exited"}
            return self.bridge(op,**args)
        with self.assertRaisesRegex(ValueError,"Isolated strategy replay failed"):
            replay(search.path,broken_child)
        path=search.path/"events.jsonl"
        original=path.read_text()
        try:
            path.write_text("".join(json.dumps(dict(e,sandbox_use=True) if e.get("source") else e)+"\n"
                                    for e in events))
            with self.assertRaisesRegex(ValueError,"Invalid isolated worker"):
                project_graph(path)
        finally:
            path.write_text(original)
        # A ranking must be supported by observations that actually came back.
        for target,field,reason in [(cases[0]["inputs"]["event"],"planning-ms","Changed comparison timing"),
                (next(e for e in events if e["kind"]=="check"),"ms","Changed revision budget|Changed check history")]:
            target[field]+=1
            try:
                path.write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.assertRaisesRegex(ValueError,reason):
                    replay(search.path,self.bridge)
            finally:
                target[field]-=1
                path.write_text(original)
        cases[0]["inputs"]["event"]["observations"][-1]["kind"]="passed"
        try:
            path.write_text("".join(json.dumps(e)+"\n" for e in events))
            with self.assertRaisesRegex(ValueError,"Changed comparison observations"):
                replay(search.path,self.bridge)
        finally:
            path.write_text(original)


if __name__=="__main__":
    unittest.main()
