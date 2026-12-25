"""Accounting checks for the three historical rows and one candidate arm."""
import unittest
from unittest.mock import Mock
from pathlib import Path
from tempfile import TemporaryDirectory
import observe
import score
from score import comparison, project


class ScoreTest(unittest.TestCase):
    def test_local_source_boundary(self):
        data={"issues":[],"privateSource":True,"sample":"</script><img src=x>"}
        html,payload=score.render(data)
        for text in (html,payload):
            self.assertNotIn(data["sample"],text)
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"Private planner code"):
                score.publish(Path(tmp)/"index.html",data)
            self.assertEqual(list(Path(tmp).iterdir()),[])
        host="127.0.0.1:8743"
        handler=observe.handler(8743,"",lambda:None,private_source=True)
        request=Mock(path="/index.json",headers={"Host":host,"Sec-Fetch-Site":"same-origin"})
        self.assertTrue(handler.allowed(request))
        for header,value in (("Host","other"),("Sec-Fetch-Site","cross-site"),
                             ("Origin","https://example.org"),("Origin","null")):
            request.headers={"Host":host,header:value}
            self.assertFalse(handler.allowed(request))
        request.headers={"Host":host}
        request.path="/"
        self.assertTrue(handler.allowed(request))
        request.path="/events.jsonl"
        self.assertFalse(handler.allowed(request))
        request.path="/index.json"
        request.headers["Origin"]="https://example.org"
        self.assertTrue(observe.handler(8743,"https://example.org",lambda:None).allowed(request))
        self.assertFalse(observe.handler(8743,"https://example.org",lambda:None,private_source=True).allowed(request))

    def test_matched_time(self):
        def row(seconds, outcome):
            return dict(status="graded", seconds=seconds, resolved=outcome, requests=[0.1], tokens=42)
        data = {"issues":[dict(id="first",heuristic=row(30,True),lain=row(20,True)),
                          dict(id="second",heuristic=row(10,False),lain=row(7300,True)),
                          dict(id="third",heuristic=row(60,True),lain=row(1,False))]}
        result = comparison(data)
        self.assertEqual(result["matchedRatio"],1.5)
        self.assertEqual(result["shared"],["first"])
        self.assertEqual(result["lain"]["solvedWithin2h"],1)
        self.assertEqual(result["lain"]["solved"],2)
        self.assertEqual(result["lain"]["finishedSeconds"],7321)
        self.assertEqual(result["heuristic"]["finishedSeconds"],100)
        data["issues"][0]["lain"]=dict(status="running",seconds=0.1,resolved=None)
        result = comparison(data)
        self.assertIsNone(result["matchedRatio"])
        self.assertEqual(result["lain"]["graded"],2)

    def test_frozen_baseline(self):
        data=project()
        result=comparison(data)
        self.assertEqual(result["heuristic"]["solved"],2)
        self.assertEqual(result["heuristic"]["finishedSeconds"],3437.54)
        self.assertEqual(result["heuristic"]["calls"],22)
        self.assertEqual(result["heuristic"]["tokens"],292906)


if __name__=="__main__":
    unittest.main()
