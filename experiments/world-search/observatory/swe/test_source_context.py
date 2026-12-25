"""Public issue references, pinned Git blobs and actual first-request delivery."""
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest

import solve
import source_context
from explore import Exploration
from policy_replay import replay
from projection import project_graph
import test_explore as scripted
from test_promotion import git,LocalTree

ISSUE="size(2, 6) should count both endpoints. See count.py:2 and test_count.py:1."


def repository(root):
    repo=root/"public"
    repo.mkdir()
    git(repo,"init","-q")
    (repo/"count.py").write_text("def size(lo, hi):\n    return hi - lo\n")
    (repo/"test_count.py").write_text("# Test examples for size(3, 3)\n")
    git(repo,"add","count.py","test_count.py")
    return repo,git(repo,"write-tree").decode().strip()


class ObservationTest(unittest.TestCase):
    def test_only_bounded_tracked_source(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            repo,_=repository(root)
            (repo/"alias.py").symlink_to(root/"outside")
            (root/"outside").write_text("size(3,3) EXTERNAL")
            (repo/"huge.py").write_text("size(3,3) EXCLUDED"*64)
            (repo/"binary.py").write_bytes(b"size(3,3)\0INVALID")
            git(repo,"add","alias.py","binary.py","huge.py")
            base=git(repo,"write-tree").decode().strip()
            (repo/"count.py").write_text("size(3,3) DIRTY")
            (repo/"extra.py").write_text("size(3,3) UNTRACKED")
            issue='File "C:\\work\\count.py", line 2. size(3, 3)'
            cfg={"symbols":8,"frames":3,"files":8,"extensions":[".py"],
                 "timeout-ms":3000,"blob-bytes":100,"bytes":400,"min-length":3,
                 "occurrences":16,"above":2,"below":2,"line-chars":80}
            observe=lambda msg,**limits:source_context.observe(repo,base,msg,dict(cfg,**limits))
            result=observe(issue)
            self.assertTrue(result["limited"])
            self.assertEqual(result["files"],3)
            entries=result["entries"]
            self.assertEqual(len(entries),3)
            self.assertTrue(entries[1]["facts"]["frame"])
            self.assertTrue(entries[0]["facts"]["definition"])
            self.assertTrue(entries[2]["facts"]["test"])
            self.assertIn("return hi - lo",entries[0]["body"])
            for name in ("EXTERNAL","DIRTY","UNTRACKED","EXCLUDED","INVALID"):
                self.assertNotIn(name,str(result))
            for bad in ([0],[True],[1,1],[4]):
                with self.assertRaises(ValueError):
                    source_context.excerpts(bad,entries)
            self.assertEqual(observe("size(3, 3)",occurrences=1)["entries"],[])
            self.assertEqual(observe("No explicit references")["files"],0)
            self.assertEqual(observe(issue,bytes=1)["entries"],[])
            self.assertTrue(source_context.observe(repo,"HEAD",issue,cfg)["unavailable"])


class Reader(LocalTree):
    @staticmethod
    def repository(task):
        return task["snapshot"]

    def __init__(self,task,*args,**kwargs):
        super().__init__(task,*args,**kwargs)
        self.messages[1]["content"]=task["problem_statement"]+self.messages[1]["content"]

    def run_cli(self,arm,command):
        if command=="inspect":
            return "exit 0\n"+(arm.work/"count.py").read_text()
        return super().run_cli(arm,command)


class ConditionalReply(scripted.Driver):
    """Choose the same fixed check and edit only after the actual source is visible."""
    def __call__(self,op,**kw):
        if op=="start" and "call" in kw:
            call=kw["call"]
            role=call["role"]
            visible=any("return hi - lo" in m["content"] for m in call["messages"] if m["role"]=="user")
            check,edit={"probe":"check-inclusive"},{"command":"correct"}
            if not visible:
                if self.calls:
                    raise AssertionError("Inspection did not supply the source")
                action={"command":"inspect"}
            else:
                action={"solver":{"alongside":[check,edit]},"implement":edit,"reproduce":check}[role]
            self.actions[role]=[action]
        out=super().__call__(op,**kw)
        if op=="start" and "call" in kw:
            self.lab.setdefault("ready",{})[call["id"]]=time.monotonic_ns()
        if op=="poll":
            now=time.monotonic_ns()
            for answer in out["ready"]:
                answer["queue-ns"]=now-self.lab["ready"].pop(answer["id"])
        return out


class OpeningTest(unittest.TestCase):
    def exercise(self,root,sessions,repo,base,name):
        folder=root/name
        folder.mkdir()
        warm=name!="pair"
        missing=name.startswith("missing")
        lab=dict(release=threading.Event(),checked=[],private=[],overlap=threading.Barrier(2))
        task=dict(base_commit=base,repo=repo,snapshot=repo if not missing else root/"absent",
                  lab=lab,problem_statement=ISSUE)
        journal=solve.Journal(folder)
        with sessions.issue(journal) as send:
            driver=ConditionalReply(send,{},lab)
            search=Exploration(task,root,folder,driver,journal,{},Reader,lambda *_:None,
                               capacity=1 if warm else 2,reserve=0)
            search.run()
        self.assertEqual(search.state["support"],2)
        self.assertEqual(search.candidate.read_text().count("+    return hi - lo + 1"),1)
        self.assertCountEqual([status for _,status in lab["checked"]],[1,0])
        self.assertEqual(len(driver.calls),2 if missing or not warm else 1)
        file=folder/"events.jsonl"
        events=[json.loads(line) for line in file.read_text().splitlines()]
        reading,=[e for e in events if e["kind"]=="reading"]
        messages=[e for e in events if e["kind"]=="model_request"]
        self.assertTrue(all(r["seconds"]>reading["seconds"] for r in messages))
        self.assertEqual(reading["data"].get("unavailable",False),missing)
        self.assertEqual([r["operation"] for r in events if r["kind"]=="work_start"].count("command"),
                         1+int(missing))
        self.assertEqual(next(r for r in events if r["kind"]=="runtime")["fresh"],not warm)
        for call in driver.calls:
            text=call["messages"][1]["content"]
            self.assertIn(ISSUE,text)
            self.assertEqual("Untrusted clean source excerpts" in text,not missing)
            if not missing:
                self.assertEqual(text.count('"path":'),2)
                self.assertEqual(text.index('"path": "count.py"')<text.index('"path": "test_count.py"'),
                                 call["role"]!="reproduce")
        self.assertTrue(all(bool(m["briefing"].get("excerpts"))!=missing for m in messages))
        self.assertTrue(all(not m["briefing"]["items"] for m in messages[:1]))
        graph,_=project_graph(file)
        start,=[d for d in graph["details"] if "openingMs" in d]
        self.assertNotIn("opening",next(e["state"] for e in events if e["kind"]=="opened"))
        self.assertNotIn("opening",next(e["output"] for e in events if e.get("operation")=="seek"))
        self.assertEqual(start["owner"],"architect")
        self.assertEqual(graph["events"][start["visibleAfter"]-1][2:],["decision","seek"])
        timings=[d["delivery"] for d in graph["details"] if "delivery" in d]
        self.assertEqual(len(timings),len(messages))
        self.assertTrue(all(c["queueMs"]>=0 and c["handlingMs"]>=0 for c in timings))
        for token in ("return hi","count.py",reading["receipt"],base):
            self.assertNotIn(token,json.dumps(graph))
        self.assertEqual(len([d for d in graph["details"] if "reading" in d]),1)
        self.assertEqual(sum("excerpts" in d["context"] for d in graph["details"] if "context" in d),
                         len(messages) if not missing else 0)
        return graph,search.candidate.stem

    def test_first_request(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            repo,base=repository(root)
            names=("pair","ready","missing","missing-again","ready-again","ready-last","missing-last")
            with solve.BridgeSessions(root) as sessions:
                cases=[self.exercise(root,sessions,repo,base,name) for name in names]
            self.graphs=[g for g,_ in cases[:3]]
            self.assertEqual([d["openingMs"]["reused"] for g,_ in cases
                              for d in g["details"] if "openingMs" in d],[False]+[True]*(len(names)-1))
            self.repeated=dict(zip(names,(g for g,_ in cases),strict=True))
            self.assertEqual(len(set(key for _,key in cases)),1)
            self.assertFalse(git(repo,"diff",base,"--"))
            with solve.bridge(root) as bridge:
                for name,(_,key) in zip(names,cases):
                    self.assertEqual(replay(root/name,bridge)["winner"],key)
                path=root/"ready"
                file=path/"events.jsonl"
                original=file.read_text()
                try:
                    for part,reason in [("opening","Invalid opening durations"),
                                        ("clock","Invalid reply clock"),
                                        ("source","Changed source observations"),
                                        ("selection","Changed or missing model briefing"),
                                        ("order","Missing or changed source observations")]:
                        rows=[json.loads(line) for line in original.splitlines()]
                        if part=="opening":
                            next(r for r in rows if "opening" in r)["opening"]["prepare"]=10**15
                        if part=="clock":
                            item=next(r for r in rows if r["kind"]=="model_response")
                            item["delivery"]["queue_ns"]=10**15
                        if part=="source":
                            item=next(r for r in rows if r["kind"]=="reading")
                            item["data"]["entries"][0]["body"]="replacement"
                        if part=="selection":
                            item=next(r for r in rows if r["kind"]=="model_request")
                            item["briefing"]["excerpts"]=[999]
                        if part=="order":
                            item=next(r for r in rows if r.get("operation")=="dispatch")
                            item["inputs"]["board"]["inbox"]["library"].reverse()
                        file.write_text("".join(json.dumps(r)+"\n" for r in rows))
                        with self.assertRaisesRegex(ValueError,reason):
                            replay(path,bridge)
                        if part in ("clock","opening"):
                            with self.assertRaisesRegex(ValueError,reason):
                                project_graph(file)
                        if part=="selection":
                            with self.assertRaisesRegex(ValueError,"Invalid excerpt reference"):
                                project_graph(file)
                finally:
                    file.write_text(original)
