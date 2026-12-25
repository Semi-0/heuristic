"""Verify an evidence worker's early candidate with a real, local Git diff."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

import solve
import test_explore as scripted
from explore import Exploration
from policy_replay import CURRENT_EDITION, replay
from projection import project_graph


def git(work,*args):
    return subprocess.check_output(["git","-c","core.hooksPath=/dev/null",*args],cwd=work)


class ProbeAfterEdit(scripted.Driver):
    """Release the regression only after the owner has seen a frozen edit."""
    delayed=None

    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role")=="reproduce":
            key=kw["call"]["id"]
            self.delayed=key,self.pending.pop(key)
        if op=="dispatch" and self.delayed and kw["board"]["alternatives"]:
            key,reply=self.delayed
            self.pending[key]=reply
            self.delayed=None
        return response


class ParallelDiagnoses(scripted.Driver):
    """Make both requests active before releasing the quick diagnosis."""
    deadline=None
    mapper=None
    counter=None
    delivered=False

    def __call__(self,op,**kw):
        response=super().__call__(op,**kw)
        if op=="start" and kw.get("call",{}).get("role") in ("implement/mapper","implement/counter"):
            call=kw["call"]
            key=call["id"]
            setattr(self,call["role"].split("/")[-1],dict(id=key,result=self.pending.pop(key)))
            if self.mapper and self.counter:
                self.deadline=time.monotonic()+5
        if op=="poll" and self.deadline is not None:
            if self.counter:
                response["ready"].append(self.counter)
                self.counter=None
            if self.mapper and time.monotonic()>=self.deadline:
                response["ready"].append(self.mapper)
                self.mapper=None
                self.delivered=True
        return response


class LocalTree(scripted.Fixture):
    """Use the ordinary edit and verification paths with fixed local operations."""
    edit=solve.Worker.edit
    check=solve.Worker.check

    def __init__(self,task,role,path,journal,brief,context):
        super().__init__(task,role,path,journal,brief,context)
        solve.pilot.Arm.__init__(self,path,role,task["repo"],"unused",True)
        self.task=task
        self.start=journal.start
        shutil.copytree(self.repo,self.work)

    def freeze(self,base):
        # This fixture edits a tracked file only. The live exporter uses Docker.
        patch=git(self.work,"diff","--binary","--full-index",base,"--")
        (self.path/"submission.patch").write_bytes(patch)

    def run_cli(self,arm,command):
        if command=="correct":
            (arm.work/"count.py").write_text("def size(lo, hi):\n    return hi - lo + 1\n")
            return "exit 0\n"
        if command=="git apply --whitespace=nowarn /candidate.patch":
            source=arm.docker_args()[-1].removesuffix(":/candidate.patch:ro")
            git(arm.work,"apply","--whitespace=nowarn",source)
            return "exit 0\n"
        if command!="check-inclusive":
            raise AssertionError("Unexpected local action")
        # Both independent checkouts must exist before either result is returned.
        if arm is not self:
            self.lab["overlap"].wait(timeout=12)
        case="import runpy\nsize=runpy.run_path('count.py')['size']\nassert size(3,3)==1 and size(2,6)==5"
        result=subprocess.run([sys.executable,"-I","-B","-c",case],cwd=arm.work,
                              capture_output=True,timeout=10)
        self.lab["private" if arm is self else "checked"].append((arm.work,result.returncode))
        return f"exit {result.returncode}\n"


class InspectTrees(LocalTree):
    """Run the same two investigations through model jobs or tool jobs."""
    def run_cli(self,arm,command):
        if command not in ("check-singleton","check-endpoint"):
            return super().run_cli(arm,command)
        self.lab["readers"].append((arm.work,command))
        self.lab["together"].wait(timeout=20)
        if command=="check-singleton" and not self.lab["release"].wait(timeout=30):
            raise AssertionError("The dependent job waited for the other provider")
        pair="(3,3)" if command=="check-singleton" else "(2,6)"
        program="import runpy;print(runpy.run_path('count.py')['size']"+pair+")"
        result=subprocess.check_output([sys.executable,"-I","-B","-c",program],cwd=arm.work,timeout=10)
        return "exit 0\nPRIVATE size"+pair+" returned "+result.decode().strip()

    def experiment(self,role,command,patch):
        with self.checkout(patch,role) as child:
            result=self.run_cli(child,command)
            return result,git(child.work,"diff","--binary","--full-index",self.task["base_commit"],"--")


class CompetingTrees(LocalTree):
    def experiment(self,role,command,patch):
        with self.checkout(patch,role) as child:
            self.lab["edits"].wait(timeout=20)
            delta={"inclusive":1,"overcount":2}[command]
            (child.work/"count.py").write_text(f"def size(lo, hi):\n    return hi - lo + {delta}\n")
            return "tracked edit",git(child.work,"diff","--binary","--full-index",self.task["base_commit"],"--")

    def check(self,command,patch=None):
        # All three checkouts must meet at the assertion in LocalTree.
        result=super().check(command,patch)
        if not patch and not self.lab["editing"].wait(timeout=20):
            raise AssertionError("The original-code check waited for two patch results")
        if patch and not result[0] and not self.lab["first"].wait(timeout=20):
            raise AssertionError("The passing result did not reach the owner")
        return result


class RepairTrees(CompetingTrees):
    """Expose the incorrect diff first. Both verifiers run on distinct Git copies."""
    def experiment(self,role,command,patch):
        result=super().experiment(role,command,patch)
        if command=="inclusive" and not self.lab["first"].wait(timeout=12):
            raise AssertionError("The first candidate was not observed")
        return result

    def check(self,command,patch=None):
        result=LocalTree.check(self,command,patch)
        if patch and result[0]:
            if not self.lab["editing"].wait(timeout=12):
                raise AssertionError("The failed verification was never published")
            # Same delay from publication in both policies, even if dispatch
            # or a model response is still in progress.
            time.sleep(.65)
        return result


class SelectedPolicy(scripted.Decisions):
    """Select a trusted catalog entry for the comparison, including in replay."""
    def __init__(self,prior,edition):
        super().__init__(prior.transport,prior.journal)
        self.edition=edition

    def __call__(self,op,**args):
        if op=="seek":
            args["edition"]=self.edition
        return super().__call__(op,**args)


class PromotionTest(unittest.TestCase):
    def inspect_issue(self,root,sessions,name,direct):
        repo=root/(name+"-base")
        repo.mkdir()
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        path=root/name
        path.mkdir()
        lab=dict(release=threading.Event(),readers=[],checked=[],private=[],
                 together=threading.Barrier(2),overlap=threading.Barrier(1))
        journal=solve.Journal(path)
        source=(Path(__file__).parent.parent/"fixtures/inspect.lain").read_text()
        body=(dict(source=source,tools=dict(singleton="check-singleton",endpoint="check-endpoint"))
              if direct else source.replace("(race schedule:using)","(race (network [task label] task))"))
        diagnosis="PRIVATE size(2,6) returned 4"
        actions={"reproduce":[{"probe":"check-inclusive"}],"implement":[{"split":body}],
                 "implement/fix":[{"command":"correct"}]}
        if not direct:
            actions.update({"implement/lower":[{"command":"check-singleton"}],
                            "implement/upper":[{"command":"check-endpoint"},{"done":diagnosis}]})
        with sessions.issue(journal) as bridge:
            driver=scripted.Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},InspectTrees,lambda *_:None,capacity=3,reserve=0)
            search.run()
        self.assertEqual(len(driver.calls),3 if direct else 6)
        self.assertEqual(search.trials,2 if direct else 0)
        self.assertEqual(search.winner,"implement/fix")
        self.assertEqual(search.state["support"],2)
        self.assertCountEqual([status for _,status in lab["checked"]],[1,0])
        self.assertCountEqual([c for _,c in lab["readers"]],["check-singleton","check-endpoint"])
        self.assertEqual(len({folder for folder,_ in lab["readers"]}),2)
        if direct:
            self.assertTrue(all(not folder.exists() for folder,_ in lab["readers"]))
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        fix,=[c for c in driver.calls if c["role"]==search.winner]
        self.assertIn(diagnosis,fix["messages"][1]["content"])
        self.assertIn("from implement/upper ("+("trial" if direct else "finding")+")",fix["messages"][1]["content"])
        log=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        join,=[e for e in log if e["kind"]=="join"]
        self.assertLess(join["seconds"],lab["released_at"]-journal.start)
        self.assertEqual(replay(path,sessions.channel)["winner"],search.candidate.stem)
        graph,_=project_graph(path/"events.jsonl")
        for value in ("PRIVATE","check-singleton","check-endpoint","check-inclusive",search.candidate.stem):
            self.assertNotIn(value,json.dumps(graph))
        return graph,search.candidate.stem

    def test_direct_jobs(self):
        with tempfile.TemporaryDirectory() as tmp, solve.BridgeSessions(Path(tmp)) as sessions:
            before,prior=self.inspect_issue(Path(tmp),sessions,"model",False)
            after,current=self.inspect_issue(Path(tmp),sessions,"tool",True)
            self.assertEqual(current,prior)
            self.inspections=[before,after]

    def repair_issue(self,root,sessions,name,edition):
        repo=root/(name+"-base")
        repo.mkdir()
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        path=root/name
        path.mkdir()
        lab=dict(release=threading.Event(),editing=threading.Event(),first=threading.Event(),checked=[],private=[],
                 edits=threading.Barrier(2),overlap=threading.Barrier(3))
        journal=scripted.RivalJournal(path)
        journal.lab=lab
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},
                                          {"try":{"first":"overcount","second":"inclusive"}}]},None]}
        with sessions.issue(journal) as bridge:
            driver=scripted.Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},RepairTrees,lambda *_:None,capacity=1)
            search.send=SelectedPolicy(search.send,edition)
            search.run()
        rows=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
        checks=[r for r in rows if r["kind"]=="check"]
        self.assertEqual([(r["target"],r["value"]) for r in checks],[("solver/first",False),("solver/second",True)])
        self.assertEqual(search.winner,"solver/second")
        self.assertEqual(search.refutations,1)
        self.assertEqual(search.state["support"],2)
        self.assertCountEqual([status for _,status in lab["checked"]],[1,1,0])
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),3)
        self.assertTrue(all(not folder.exists() for folder,_ in lab["checked"]))
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertIn(b"+    return hi - lo + 1",search.candidate.read_bytes())
        self.assertEqual(replay(path,sessions.channel)["winner"],search.candidate.stem)
        graph,_=project_graph(path/"events.jsonl")
        self.assertEqual(any(r.get("output",{}).get("pauses") for r in rows if r["kind"]=="policy"),edition>=9)
        if edition>=9:
            self.assertEqual(len(driver.calls),1)
            self.assertEqual(len(journal.requests),1)
        self.assertNotIn("check-inclusive",json.dumps(graph))
        self.assertNotIn(search.candidate.stem,json.dumps(graph))
        return graph,search.candidate.stem,len(driver.calls)

    def test_repair_while_verifying_a_rival(self):
        with tempfile.TemporaryDirectory() as tmp, solve.BridgeSessions(Path(tmp)) as sessions:
            first,old,_=self.repair_issue(Path(tmp),sessions,"immediate",8)
            second,new,_=self.repair_issue(Path(tmp),sessions,"bounded",CURRENT_EDITION)
            self.assertEqual(old,new)
            self.repairs=[first,second]

    def handoff_issue(self,root,sessions,name,paired,*,either=None):
        repo=root/(name+"-base")
        repo.mkdir()
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        path=root/name
        path.mkdir()
        lab=dict(release=threading.Event(),checked=[],private=[],overlap=threading.Barrier(2))
        source=(Path(__file__).parent.parent/"fixtures/upon-finding.lain").read_text()
        note="PRIVATE diagnosis in count.py. Include the high endpoint."
        steps=[{"share":note},{"probe":"check-inclusive"}]
        actions={"reproduce":[None],"implement":[{"split":source}],
                 "implement/mapper":[{"alongside":steps}] if paired else steps,
                 "implement/editor":[{"command":"correct"}]}
        transport=scripted.Driver
        if either is not None:
            self.assertTrue(paired)
            source=scripted.provider_plan(single=not either)
            transport=ParallelDiagnoses
            actions["implement"]=[{"split":source}]
            actions["implement/counter"]=actions["implement/mapper"]
            actions["implement/mapper"]=[{"done":"PRIVATE scope confirmed"}]
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=transport(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},LocalTree,lambda *_:None,capacity=3,reserve=0)
            search.run()
        self.assertEqual(len(driver.calls),4 if paired and either is None else 5)
        self.assertEqual(search.winner,"implement/editor")
        self.assertEqual(search.state["support"],2)
        mapper=[c for c in driver.calls if c["role"]=="implement/mapper"]
        self.assertEqual(len(mapper),1 if paired else 2)
        self.assertIn("Share a finding immediately",mapper[0]["messages"][0]["content"])
        editor,=[c for c in driver.calls if c["role"]==search.winner]
        supplier="implement/counter" if either else "implement/mapper"
        self.assertIn(f"from {supplier} (finding)",editor["messages"][1]["content"])
        self.assertIn(note,editor["messages"][1]["content"])
        self.assertCountEqual([status for _,status in lab["checked"]],[1,0])
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),2)
        self.assertTrue(all(not folder.exists() for folder,_ in lab["checked"]))
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertIn(b"+    return hi - lo + 1",search.candidate.read_bytes())
        file=path/"events.jsonl"
        log=list(map(json.loads,file.read_text().splitlines()))
        plan,=[r for r in log if r["kind"]=="plan" and "source" in r]
        self.assertEqual(plan["source"],source)
        fact,=[r for r in log if r["kind"]=="shared" and r["finding"]==note]
        self.assertEqual(fact.get("alongside"),"probe" if paired else None)
        start,=[r for r in log if r["kind"]=="work_start" and r["operation"]=="probe"]
        finish,=[r for r in log if r["kind"]=="work_finish" and r["operation"]=="probe"]
        delivered,=[r for r in log if r["kind"]=="model_request" and r["role"]==search.winner]
        trigger=fact
        if either is not None:
            self.assertEqual(driver.delivered,not either)
            parent,=[c for c in driver.calls if c["role"]=="implement"]
            self.assertIn("schedule:upon-any",parent["messages"][0]["content"])
            requests={r["role"]:r for r in log if r["kind"]=="model_request"}
            self.assertLess(log.index(requests["implement/mapper"]),log.index(fact))
            self.assertLess(log.index(requests["implement/counter"]),log.index(fact))
            if not either:
                trigger,=[r for r in log if r["kind"]=="shared" and r["target"]=="implement/mapper"]
                self.assertGreaterEqual(trigger["seconds"]-requests["implement/mapper"]["seconds"],5)
            self.assertEqual("PRIVATE scope confirmed" in editor["messages"][1]["content"],not either)
        self.assertEqual(delivered["briefing"]["items"][0],trigger["fact"]["id"])
        self.assertLess(log.index(fact),log.index(delivered))
        self.assertLess(log.index(delivered),log.index(finish))
        if paired:
            self.assertLess(log.index(start),log.index(delivered))
            self.assertFalse(any(r["kind"]=="receipt" for r in log[:log.index(delivered)]))
        audit=replay(path,sessions.channel)
        self.assertEqual((audit["plans"],audit["handoffs"],audit["winner"]),(1,int(paired),search.candidate.stem))
        self.assertTrue(sessions.channel("ready")["idle"])
        graph,_=project_graph(file)
        published=[d for d in graph["details"] if "handoff" in d]
        self.assertEqual(len(published),int(paired))
        if paired:
            peer,=[d for d in graph["details"] if d["owner"]==search.winner and "context" in d]
            self.assertIn(published[0]["visibleAfter"],peer["context"]["sources"])
            signal,=[d["wake"] for d in graph["details"] if d.get("wake",{}).get("initial")
                     and d["scheduling"]=="selected"]
            self.assertEqual(peer["context"]["sources"][0],signal["origin"])
            self.assertEqual(signal["origin"]==published[0]["visibleAfter"],either is not False)
            self.assertEqual(graph["events"][published[0]["origin"]-1][2:],["decision","react"])
            self.assertEqual(published[0]["handoff"],"probe")
        for token in ("PRIVATE","count.py","check-inclusive","return hi",search.candidate.stem):
            self.assertNotIn(token,json.dumps(graph))
        return graph,search.candidate.stem

    def test_either_diagnosis(self):
        with tempfile.TemporaryDirectory() as tmp, solve.BridgeSessions(Path(tmp)) as sessions:
            cases=[self.handoff_issue(Path(tmp),sessions,name,True,either=either)
                   for name,either in [("single",False),("either",True)]]
            self.assertEqual(cases[0][1],cases[1][1])
            self.providers=[graph for graph,_ in cases]

    def test_share_while_checking(self):
        with tempfile.TemporaryDirectory() as tmp, solve.BridgeSessions(Path(tmp)) as sessions:
            cases=[self.handoff_issue(Path(tmp),sessions,name,paired)
                   for name,paired in [("together",True),("separate",False)]]
            self.assertEqual(cases[0][1],cases[1][1])
            self.handoffs=[graph for graph,_ in cases]

    def competing_issue(self,root,sessions):
        repo=root/"original"
        repo.mkdir()
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        path=root/"race"
        path.mkdir()
        lab=dict(release=threading.Event(),editing=threading.Event(),first=threading.Event(),checked=[],private=[],
                 edits=threading.Barrier(2),overlap=threading.Barrier(3))
        journal=scripted.CompetingJournal(path)
        journal.lab=lab
        actions={"solver":[{"alongside":[{"probe":"check-inclusive"},
                                          {"try":{"inclusive":"inclusive","endpoints":"overcount"}}]}]}
        with sessions.issue(journal) as bridge:
            driver=scripted.Driver(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},CompetingTrees,lambda *_:None,capacity=1)
            search.run()
        self.assertEqual(len(driver.calls),1)
        self.assertEqual(search.winner,"solver/inclusive")
        self.assertEqual(search.refutations,0)
        self.assertEqual(search.state["support"],2)
        self.assertEqual(len(search.results),2)
        self.assertCountEqual([code for _,code in lab["checked"]],[1,1,0])
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),3)
        self.assertTrue(all(not folder.exists() for folder,_ in lab["checked"]))
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertIn(b"+    return hi - lo + 1",search.candidate.read_bytes())
        audit=replay(path,sessions.channel)
        self.assertEqual((audit["previews"],audit["winner"]),(2,search.candidate.stem))
        self.assertEqual(audit["superseded"],1)
        entries=[json.loads(line) for line in (path/"events.jsonl").read_text().splitlines()]
        check,=[r for r in entries if r["kind"]=="check"]
        self.assertEqual((check["target"],check["value"]),("solver/inclusive",True))
        verdict,final=[r for r in entries[entries.index(check):] if r["kind"]=="policy"]
        self.assertEqual((verdict["operation"],verdict["output"]["winner"],final["operation"]),
                         ("judge",search.candidate.stem,"resume"))
        unused,=[r for r in entries if r["kind"]=="check_superseded"]
        self.assertEqual((unused["target"],unused["held"]),("solver/endpoints",True))
        self.assertFalse(search.held)
        graph,_=project_graph(path/"events.jsonl")
        self.assertEqual([d["preview"] for d in graph["details"] if d.get("preview")],
                         ["start","start","held","held","admit","admit"])
        self.assertEqual([d["slot"] for d in graph["details"] if d.get("preview")=="admit"],[1,1])
        self.assertEqual([e[1] for e in graph["events"] if e[2]=="winner"],["solver/inclusive"])
        self.assertNotIn("check-inclusive",json.dumps(graph))
        self.assertNotIn("return hi",json.dumps(graph))
        return graph

    def test_competing_patches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with solve.BridgeSessions(root) as sessions:
                self.graphs=[self.competing_issue(root,sessions)]

    def run_issue(self,root,sessions,name,*,solo=False,recall=False,upon=False):
        repo=root/(name+"-base")
        repo.mkdir()
        git(repo,"init","-q")
        (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
        git(repo,"add","count.py")
        base=git(repo,"write-tree").decode().strip()
        path=root/name
        path.mkdir()
        lab=dict(release=threading.Event(),checked=[],private=[],overlap=threading.Barrier(2))
        source=scripted.SPLIT
        if solo:
            actions={"solver":[{"alongside":[{"probe":{"from":1} if recall else "check-inclusive"},
                                             {"command":"correct"}]}]}
            if recall:
                actions["solver"].insert(0,{"command":"check-inclusive"})
        elif upon:
            source=(Path(__file__).parent.parent/"fixtures/upon-proposal.lain").read_text()
            actions={"reproduce":[None],"implement":[{"split":source}],
                     "implement/author":[{"command":"correct"}],
                     "implement/reviewer":[{"probe":"check-inclusive"}]}
        else:
            actions={"reproduce":[{"probe":"check-inclusive"}],
                     "implement":[{"split":scripted.SPLIT},None],
                     "implement/mapper":[{"command":"correct"},None]}
        journal=solve.Journal(path)
        with sessions.issue(journal) as bridge:
            driver=(scripted.Driver if solo or upon else ProbeAfterEdit)(bridge,actions,lab)
            search=Exploration(dict(base_commit=base,repo=repo,lab=lab),root,path,driver,
                               journal,{},LocalTree,lambda *_:None,capacity=1 if solo else 2 if upon else None)
            search.run()
        winner="solver" if solo else "implement/author" if upon else "implement/mapper"
        self.assertEqual(search.winner,winner)
        self.assertEqual(len(driver.calls),1+int(recall) if solo else 4)
        self.assertEqual(sum(c["role"]==winner for c in driver.calls),1+int(recall))
        self.assertNotIn("implement/next",[c["role"] for c in driver.calls])
        self.assertCountEqual([code for _,code in lab["checked"]],[1,0])
        self.assertEqual(len({folder for folder,_ in lab["checked"]}),2)
        self.assertTrue(all(not folder.exists() for folder,_ in lab["checked"]))
        self.assertEqual([code for _,code in lab["private"]],[1] if recall else [])
        self.assertEqual(git(repo,"diff",base,"--"),b"")
        self.assertIn(b"+    return hi - lo + 1",search.candidate.read_bytes())
        journal=path/"events.jsonl"
        records=[json.loads(line) for line in journal.read_text().splitlines()]
        patch,=[r for r in records if r["kind"]=="candidate"]
        probe,=[r for r in records if r["kind"]=="work_start" and r["operation"]=="probe"]
        waits=[r["output"] for r in records if r.get("operation")=="dispatch" and r["output"]["alarm-ms"]]
        if solo:
            self.assertFalse(waits)
            self.assertLess(probe["seconds"],patch["seconds"])
            self.assertIn('"alongside"',driver.calls[0]["messages"][0]["content"])
            if recall:
                self.assertIn('{"probe":{"from":1}}',driver.calls[1]["messages"][1]["content"])
                self.assertEqual([r["submission"] for r in records if r.get("action")=="alongside"],
                                 [[{"probe":{"from":1}},{"command":"correct"}]])
                self.assertFalse(any(r["kind"]=="receipt" and r["seconds"]<probe["seconds"] for r in records))
        else:
            waiting,=waits
            held,=[o for o in waiting["deferred"] if o["role"]==winner]
            self.assertEqual(held["delay"]["provider"],"reproduce")
            self.assertEqual(waiting["alarm-ms"],int(patch["seconds"]*1000)+2000)
            self.assertLess(patch["seconds"],probe["seconds"])
        if upon:
            reviewer,=[c for c in driver.calls if c["role"]=="implement/reviewer"]
            issue=reviewer["messages"][1]["content"]
            self.assertIn("from implement/author (proposal)",issue)
            self.assertIn("+    return hi - lo + 1",issue)
            self.assertEqual(probe["target"],"implement/reviewer")
            self.assertFalse(any(r["kind"]=="yielded" and r["target"]==winner for r in records))
            self.assertFalse(any(r["kind"]=="model_response" and r["role"]=="reproduce" for r in records))
        check,=[r for r in records if r["kind"]=="check"]
        start,=[r for r in records if r["kind"]=="preview" and r["phase"]=="start"]
        release,=[r for r in records if r["kind"]=="preview" and r["phase"]=="admit"]
        self.assertEqual(start["experiment"],check["experiment"])
        self.assertLess(start["seconds"],release["seconds"])
        self.assertLess(release["seconds"],check["seconds"])
        join,=[r for r in records if r["kind"]=="join"]
        self.assertLess(patch["seconds"],start["seconds"])
        self.assertLess(probe["seconds"],check["seconds"])
        self.assertLess(check["seconds"],join["seconds"])
        self.assertEqual([r["sha256"] for r in (check,join)],[patch["sha256"]]*2)
        self.assertEqual(join["support"],2)
        graph,_=project_graph(journal)
        self.assertEqual([d["slot"] for d in graph["details"] if d.get("preview")=="admit"],[1])
        self.assertEqual([d["delay"]["state"] for d in graph["details"] if "delay" in d],[] if solo else ["waiting"])
        self.assertEqual([e[1] for e in graph["events"] if e[2]=="winner"],[winner])
        self.assertNotIn("return hi",json.dumps(graph))
        self.assertNotIn("check-inclusive",json.dumps(graph))
        if recall:
            origin,=[d["visibleAfter"] for d in graph["details"] if d.get("evidence")=="private"]
            self.assertEqual([d["origin"] for d in graph["details"] if d.get("evidence")=="reuse"],[origin])
        opened,=[r["state"] for r in records if r["kind"]=="opened"]
        self.assertEqual(opened["support"],0)
        plans=[r for r in records if r.get("source")]
        self.assertEqual([(r["sandbox_use"],r["source"]) for r in plans],[] if solo else [(1,source)])
        runtime,=[r for r in records if r["kind"]=="runtime"]
        seek,=[r for r in records if r.get("operation")=="seek"]
        self.assertLessEqual(runtime["seconds"],seek["seconds"])
        self.assertLessEqual(runtime["elapsed"],seek["elapsed"])
        ready,=[e for e in graph["events"] if e[2]=="runtime-ready"]
        self.assertEqual(ready[3],"fresh" if runtime["fresh"] else "reused")
        self.assertEqual([d["runtimeMs"] for d in graph["details"] if "runtimeMs" in d],
                         [round(1000*runtime["elapsed"],2)])
        for ticket in opened["pending"]:
            self.assertNotIn(ticket["checkpoint"],json.dumps(graph))
            self.assertNotIn(ticket["ticket"],json.dumps(graph))
        return dict(fresh=runtime["fresh"],pending=opened["pending"],patch=patch["sha256"],graph=graph)

    def test_verifier_starts_on_proposal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with solve.BridgeSessions(root) as sessions:
                tested=self.run_issue(root,sessions,"upon",upon=True)
            graph=tested["graph"]
            signal,=[d for d in graph["details"] if d.get("wake",{}).get("initial")
                     and d["scheduling"]=="selected"]
            proposal,=[d for d in graph["details"] if d.get("fact")=="proposal"]
            self.assertEqual(signal["wake"]["origin"],proposal["visibleAfter"])
            self.assertEqual(signal["owner"],"implement/reviewer")
            with solve.bridge(root) as bridge:
                self.assertEqual(replay(root/"upon",bridge)["winner"],tested["patch"])
            self.graphs=(graph,)

    def test_mapper_patch_before_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with solve.BridgeSessions(root) as sessions:
                first=self.run_issue(root,sessions,"first")
                second=self.run_issue(root,sessions,"second")
                direct=self.run_issue(root,sessions,"direct",solo=True)
                reused=self.run_issue(root,sessions,"reused",solo=True,recall=True)
            cases=(first,second,direct,reused)
            self.assertEqual([case["fresh"] for case in cases],[True,False,False,False])
            for key in ("checkpoint","ticket"):
                ids=set()
                for case in cases:
                    current={t[key] for t in case["pending"]}
                    self.assertTrue(ids.isdisjoint(current))
                    ids.update(current)
            self.assertEqual({case["patch"] for case in cases},{first["patch"]})
            with solve.bridge(root) as bridge:
                for path in (root/"first",root/"second",root/"direct",root/"reused"):
                    self.assertEqual(replay(path,bridge)["winner"],first["patch"])
                journal=root/"second"/"events.jsonl"
                rows=[json.loads(line) for line in journal.read_text().splitlines()]
                runtime,=[r for r in rows if r["kind"]=="runtime"]
                runtime["elapsed"]=runtime["seconds"]+1
                journal.write_text("".join(json.dumps(r)+"\n" for r in rows))
                with self.assertRaisesRegex(ValueError,"interpreter startup"):
                    replay(root/"second",bridge)
                with self.assertRaisesRegex(ValueError,"interpreter startup"):
                    project_graph(journal)
            self.graphs=tuple(case["graph"] for case in cases)
