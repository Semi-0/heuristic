"""Real isolated Lain plans and DDB, synthetic agent replies and in-memory public checks."""
from pathlib import Path
import json
import tempfile
import unittest

from graph_solve import Search
import solve
from projection import project_graph

PLAN = """(define leaf (network [name port]
 (job name (data:vector) (data:vector port) "Check behavior")))
(define first-check (leaf "bad-input" "probe"))
(define other (leaf "existing" "guard"))
(define solution (job "correct" (data:vector "existing" "bad-input") (data:vector "patch") "Fix"))
(define accepted (all-goals (all-goals first-check other) solution))"""
CHILD = '(define accepted (job "read" (data:vector) (data:vector "evidence") "inspect"))'


class Fixture(solve.Worker):
    def __init__(self,task,role,path,journal,brief,context):
        self.path,self.arm,self.journal=path,role,journal
        path.mkdir(parents=True)
        self.messages=[{"content":context}]
        self.turn=0
        self.record(event="start", deadline=7200000)

    def remaining(self):
        return 600

    def request(self):
        self.turn+=1
        self.record(event="model_request")
        return {"role":self.arm,"turn":self.turn,"context":self.messages[0]["content"]}

    def check(self,command,patch=None):
        self.record(event="tool_response",output="exit 0\nPRIVATE")
        if patch:
            return patch.read_text()=="fixed", "public check"
        return command!="fail", "exit 0\nrecorded evidence"

    def freeze(self,base):
        (self.path/"submission.patch").write_text("fixed" if self.turn==2 else "bad")


def reply(call):
    key,n=call["role"],call["turn"]
    if key=="architect":
        action={"plan": PLAN if n==2 else PLAN.replace('"existing" "bad-input"', '"correct" "bad-input"')}
    elif key=="bad-input":
        action={"probe":"fail" if n==2 else "wrong"}
    elif key=="existing":
        action={"split":CHILD} if n==1 else {"probe":"pass"}
    elif key=="existing/read":
        action={"probe":"collect"}
    else:
        action={"done":"patch"}
    return dict(kind="reply",text=json.dumps(action),**{"finish-reason":"stop"})


def simulate(root):
    path=root/"runs"/"fixture-lain"
    path.mkdir(parents=True)
    calls=[]
    with solve.bridge(root) as bridge:
        def send(op,**kw):
            if op!="complete":
                return bridge(op,**kw)
            calls.append(kw["calls"])
            return {"replies":list(map(reply,kw["calls"]))}
        search=Search({"base_commit":"base"},root,path,send,solve.Journal(path),{},Fixture,lambda *_:None)
        search.run(search.plan())
    return calls,search,path


class GraphTest(unittest.TestCase):
    def test_graph(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls,search,path=simulate(Path(tmp))
            events=list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
            self.assertEqual([sorted(r["role"] for r in c) for c in calls],
                             [["architect"],["architect"],["bad-input","existing"],["existing/read"],
                              ["bad-input","existing"],["correct"],["correct"]])
            self.assertEqual([e["target"] for e in events if e["kind"]=="receipt" and not e["value"]],
                             ["architect","bad-input","correct"])
            self.assertEqual([e["support"] for e in events if e["kind"]=="join"],[1,3])
            self.assertIn("fail",calls[-1][0]["context"])
            self.assertIn("pass",calls[-1][0]["context"])
            self.assertEqual(search.candidate.read_text(),"fixed")
            self.assertEqual(search.stages["existing/read"],"done")
            graph,_=project_graph(path/"events.jsonl")
            self.assertEqual(len(graph["nodes"]),5)
            self.assertEqual([n["needs"] for n in graph["nodes"] if n["id"]=="existing/read"],[["existing"]])
            self.assertEqual(sum(e[2]=="backjump" for e in graph["events"]),3)
            self.assertEqual(len(graph["flows"]),2)
            self.assertIn("(delegate ",graph["flows"][0]["controller"])
            self.assertNotIn("PRIVATE", json.dumps(graph))
            self.assertNotIn("Check behavior", json.dumps(graph))


if __name__=="__main__":
    unittest.main()
