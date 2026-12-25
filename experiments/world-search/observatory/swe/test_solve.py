"""Integration controls use the real Lain cursor and an in-memory model and repo."""
import json
from pathlib import Path
import tempfile
import unittest

import solve


class Fixture(solve.Worker):
    def __init__(self, task, role, path, journal):
        self.path, self.arm, self.journal = path,role,journal
        self.path.mkdir()
        self.messages = []
        self.turn = 0

    def request(self):
        self.turn += 1
        return {"role":self.arm,"turn":self.turn}

    def remaining(self):
        return 600

    def tool(self, op, args):
        return "exit 0\nworking"

    def check(self, command, patch=None):
        if patch:
            return patch.read_text()=="fixed", "public check"
        return command=="bad probe","clean base"

    def freeze(self, base):
        (self.path/"submission.patch").write_text("fixed" if self.turn>=3 else "broken")


def complete(call):
    if call["turn"]==1:
        value = {"command":"inspect"}
    elif call["role"]=="reproduce":
        value = {"probe":"bad probe" if call["turn"]==2 else "probe"}
    else:
        value = {"done":"patch"}
    return {"text":json.dumps(value),"finish-reason":"stop","kind":"reply"}


class DriverTest(unittest.TestCase):
    def test_native_tool_response_keeps_the_same_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            journal = solve.Journal(path)
            worker = Fixture({}, "implement", path/"implement", journal)
            reply = {"kind":"reply", "finish-reason":"tool_calls", "text":'{"done":"ignore"}',
                     "usage":{"total_tokens":123}}
            self.assertIsNone(worker.step(reply))
            self.assertEqual(journal.tokens, 123)
            self.assertIn("Nothing was run", worker.messages[-1]["content"])
            self.assertNotIn("ignore", str(worker.messages))
            self.assertEqual(worker.step(complete({"role":"implement","turn":2})), "patch")
            rows = [json.loads(row) for row in (path/"events.jsonl").read_text().splitlines()]
            self.assertEqual([r["kind"] for r in rows], ["model_response","model_response","submitted"])

    def test_truncated_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            journal = solve.Journal(path)
            worker = Fixture({}, "implement", path/"implement", journal)
            reply = {"kind":"reply", "finish-reason":"length", "truncated?":True,
                     "text":'{"done":"incomplete"}', "usage":{"total_tokens":123}}
            self.assertIsNone(worker.step(reply))
            self.assertEqual(journal.tokens, 123)
            self.assertIn("Nothing was run", worker.messages[-1]["content"])
            self.assertNotIn("submitted", (path/"events.jsonl").read_text())

    def test_driver(self):
        with tempfile.TemporaryDirectory() as tmp, solve.bridge(Path(tmp)) as bridge:
            path = Path(tmp)
            journal = solve.Journal(path)
            calls = []
            def send(op,**kw):
                if op=="complete":
                    calls.append([c["role"] for c in kw["calls"]])
                    return {"replies":list(map(complete,kw["calls"]))}
                return bridge(op,**kw)
            stages = {}
            solve.work({"base_commit":"fixture"},path,send,path,journal,stages,Fixture,lambda *_:None)
            self.assertEqual(calls,[list(solve.ROLES),list(solve.ROLES),["reproduce"],["implement"]])
            self.assertEqual(stages,{"reproduce":"done","implement":"done"})
            events = list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
            receipts = [e for e in events if e["kind"]=="receipt"]
            self.assertEqual([e["value"] for e in receipts],[False,True,False,True])
            self.assertEqual([e["request"]["kind"] for e in receipts],
                             ["implement","repair","implement","repair"])
            self.assertEqual(receipts[-1]["state"]["support"],2)
            self.assertEqual((path/"implement/submission.patch").read_text(),"fixed")
            def fail(op,**kw):
                if op=="complete":
                    return {"replies":[{"kind":"error"} for _ in kw["calls"]]}
                return bridge(op,**kw)
            new = path/"failure"
            new.mkdir()
            with self.assertRaisesRegex(ValueError,"Incomplete model response"):
                solve.work({},new,fail,new,solve.Journal(new),{},Fixture,lambda *_:None)
            self.assertNotIn('"kind": "receipt"',(new/"events.jsonl").read_text())

    def test_current_evidence_survives_compaction_and_matches_transport(self):
        import gzip
        from unittest.mock import patch
        import briefings
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            worker=Fixture({},"solver",root/"solver",solve.Journal(root))
            worker.deadline=7200000
            sections=[{"id":"verification","text":"Check first."},
                      {"id":"goals","text":"No delegation available."}]
            brief=briefings.instructions(dict(guide=sections))
            evidence="Untrusted finding from the probe\nRetain this fact"
            worker.briefing=(evidence,dict(instructions=briefings.fingerprint(brief),
                                           guide=briefings.guide_lengths(sections),
                                           evidence=briefings.fingerprint(evidence)))
            worker.messages=[dict(role=r,content=c) for r,c in
                             [("system",solve.SYSTEM+brief),("user","Issue\n"+evidence),
                              ("assistant","old"),("user","old result"),
                              ("assistant","new"),("user","new result")]]
            with patch.object(solve.pilot,"http",side_effect=[{"count":129000},{"count":300}]):
                call=solve.Worker.request(worker)
            self.assertEqual([m["content"] for m in call["messages"]][1:],
                             ["Issue\n"+evidence,"new","new result"])
            events=[json.loads(line) for line in (root/"events.jsonl").read_text().splitlines()]
            self.assertEqual([e["kind"] for e in events],["compaction","model_request"])
            self.assertEqual(events[-1]["briefing"],worker.briefing[1])
            folder=root/"model-traces"/"fixture"
            folder.mkdir(parents=True)
            data=dict(model=solve.pilot.MODEL,max_tokens=12288,temperature=1.0,
                      chat_template_kwargs=dict(enable_thinking=True,reasoning_effort="xhigh"),
                      messages=call["messages"])
            with gzip.open(folder/"example.request.json.gz","wt") as file:
                json.dump(dict(requestId=call["id"],request=data),file)
            solve.audit_transport(root,[call])
            sizes=worker.briefing[1]["guide"]
            sizes["goals"]+=1
            with self.assertRaisesRegex(ValueError,"Changed instruction length"):
                worker.record_request()
            sizes["goals"]-=1
            system=worker.messages[0]["content"]
            worker.messages[0]["content"]=system.replace("Check first.","Check later.")
            with self.assertRaisesRegex(ValueError,"Lost current briefing"):
                worker.record_request()
            worker.messages[0]["content"]=system
            worker.messages[1]["content"]="Issue only"
            with self.assertRaisesRegex(ValueError,"Transport changed"):
                solve.audit_transport(root,[call])
            with self.assertRaisesRegex(ValueError,"Lost current briefing"):
                worker.record_request()


if __name__=="__main__":
    unittest.main()
