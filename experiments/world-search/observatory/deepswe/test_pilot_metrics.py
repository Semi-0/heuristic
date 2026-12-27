"""Offline accounting and comparison controls. No solver or provider."""
from pathlib import Path
import json
import tempfile
import unittest

from pilot_metrics import LIMITS, activity, comparison, journal, occupancy, repositories, reservations
from meter import Meter


class Clocks(unittest.TestCase):
    def test_intervals(self):
        self.assertEqual(occupancy([(1,4),(2,3),(3,6),(7,8)]),
                         dict(count=4,peak=2,union=6,overlap=2,total=8))
        self.assertEqual(occupancy([])["peak"],0)
        with self.assertRaises(ValueError):
            occupancy([(2,1)])

    def test_reservations(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"meter.jsonl"
            m = Meter(path,LIMITS)
            m.begin("refused")
            m.reject("refused","validation")
            for uid in ("a","b"):
                m.begin(uid)
                m.reserve(uid,100)
            m.cancel("a")
            usage = dict(prompt_tokens=100,completion_tokens=2,total_tokens=102)
            m.settle("b",usage,"stop")
            m.stop()
            m.settle("a",usage,"stop")
            rows = journal(path)
            result,spans = reservations(rows,LIMITS,m.status())
            self.assertEqual([result[k] for k in ("peak","count","calls","refused","cancelled","tokens")],
                             [2,2,3,1,1,204])
            self.assertEqual(spans[-1][1],rows[-1]["seconds"])
            with self.assertRaises(ValueError):
                reservations(rows[:-1],LIMITS,m.status())
            rows[5]["held"] = 0
            with self.assertRaises(ValueError):
                reservations(rows,LIMITS,m.status())

    def test_stop_with_inflight_turns(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"meter.jsonl"
            m = Meter(path,LIMITS)
            for uid in ("a","b"):
                m.begin(uid)
                m.reserve(uid,100)
            m.stop()
            usage = dict(prompt_tokens=100,completion_tokens=2,total_tokens=102)
            for uid in ("b","a"):
                m.settle(uid,usage,"stop")
            rows = journal(path)
            result,spans = reservations(rows,LIMITS,m.status())
            self.assertEqual(result["cancelled"],2)
            self.assertEqual(spans[-1][1],rows[-1]["seconds"])
            rows[6]["closed"] = False
            with self.assertRaises(ValueError):
                reservations(rows,LIMITS,m.status())

    def test_solver_and_author(self):
        log = []
        def add(kind,role,**fields):
            log.append(dict(kind=kind,role=role,seconds=len(log),**fields))
        add("model_request","architect",id="a")
        add("model_request","left",id="l")
        add("model_reply","architect",request="a")
        add("model_reply","left",request="l")
        add("output","left",ref="one")
        add("model_request","right",id="r")
        add("context","right",request="r",projection={"ids":["one"]},elapsed=0.1)
        add("model_request","left",id="l2")
        add("context","left",request="l2",projection={"ids":["one"]},elapsed=0.2)
        add("model_reply","right",request="r")
        add("retired","left",request="l2")
        result = activity(log,4)
        self.assertEqual(result["first_dispatch"],4)
        self.assertEqual(result["solvers"]["overlap"],2)
        self.assertEqual(result["architect"]["total"],2)
        self.assertEqual(result["selected_output_delays"],[3])
        self.assertEqual(activity(log[:4],0)["solvers"]["peak"],1)
        with self.assertRaises(ValueError):
            activity(log[:-1],0)

    def test_matched(self):
        def graded(seconds,reward=1):
            return dict(status="graded",reward=reward,submitted=seconds,
                        through_grade=seconds+9,wall=seconds+10)
        pairs = [dict(ddb=graded(3600),autolith=graded(7200)),
                 dict(ddb=graded(9000),autolith=graded(5000)),
                 dict(ddb=graded(300,0),autolith=graded(400)),
                 dict(ddb={"status":"timeout"},autolith={"status":"pending"})]
        early = comparison(pairs,7200)
        self.assertEqual(early["passed"],dict(ddb=1,autolith=3))
        self.assertEqual(early["planned"],4)
        self.assertEqual(early["both_graded"],3)
        self.assertEqual(len(early["matched"]),1)
        self.assertAlmostEqual(early["autolith_over_ddb"]["submitted"]["geomean"],2)
        self.assertAlmostEqual(early["matched"][0]["wall"],7210/3610)
        self.assertEqual(len(comparison(pairs,10800)["matched"]),2)
        self.assertIsNone(comparison(pairs[2:],10800)["autolith_over_ddb"])

    def test_deadlines_and_mixed_outcomes(self):
        on_time = dict(status="graded", reward=1, submitted=7200, through_grade=7220, wall=7221)
        late = dict(on_time, submitted=7201)
        early = dict(on_time, submitted=7150, through_grade=7200)
        pairs = [dict(ddb=on_time, autolith=early), dict(ddb=late, autolith=dict(early, reward=0)),
                 dict(ddb=dict(status="interrupted"), autolith=dict(status="pending"))]
        result = comparison(pairs, 7200)
        self.assertEqual(result["passed"], {"ddb": 1, "autolith": 1})
        self.assertEqual(result["through_grade_within"], {"ddb": 0, "autolith": 1})
        self.assertEqual(result["statuses"]["ddb"], {"graded": 2, "interrupted": 1})
        self.assertEqual(result["autolith_over_ddb"]["wall"]["ties"], 1)
        self.assertEqual(result["autolith_over_ddb"]["through_grade"]["autolith_faster"], 1)
        self.assertEqual(comparison(pairs, 10800)["passed"]["ddb"], 2)

    def test_repository_sensitivity(self):
        plan = json.loads(Path(__file__).with_name("pairs.json").read_text())
        frozen = dict(revision=plan["revision"], pairs=[
            dict(order=item["order"], task=dict(pair=n, task=item["task"], base=item["base"]))
            for n, item in enumerate(plan["pairs"], 1)])
        repos = repositories(frozen)
        def result(t):
            return dict(status="graded", reward=1, submitted=t, through_grade=t+1, wall=t+2)
        pairs = [dict(repo=repo, ddb=result(i), autolith=result(2)) for i, repo in enumerate(repos, 1)]
        summary = comparison(pairs, 7200)
        self.assertEqual(len(summary["leave_one_repository_out"]), 9)
        omitted = next(r for r in summary["leave_one_repository_out"] if r["excluded"].endswith("/httpx"))
        self.assertEqual(omitted["omitted_pairs"], [2, 4])
        self.assertEqual(omitted["planned"], 8)
        self.assertEqual([r["pair"] for r in omitted["matched"]], [1, 3, 5, 6, 7, 8, 9, 10])
        clock = omitted["autolith_over_ddb"]["submitted"]
        self.assertEqual(clock["seconds"], dict(ddb=49, autolith=16))
        self.assertAlmostEqual(clock["ratio_of_sums"], 16/49)
        self.assertEqual(clock["ddb_faster"], 1)
        self.assertEqual(clock["autolith_faster"], 7)
        self.assertNotAlmostEqual(clock["geomean"], clock["ratio_of_sums"])
        for field in ("base", "task", "pair"):
            task = frozen["pairs"][0]["task"]
            original, task[field] = task[field], "changed"
            with self.assertRaises(ValueError):
                repositories(frozen)
            task[field] = original
        frozen["pairs"][0]["order"].reverse()
        with self.assertRaises(ValueError):
            repositories(frozen)

    def test_no_invented_outcome_or_speed(self):
        pair = dict(repo="a", ddb=dict(status="interrupted", wall=3400),
                    autolith=dict(status="pending"))
        result = comparison([pair], 7200)
        self.assertEqual(result["both_graded"], 0)
        self.assertEqual(result["matched"], [])
        self.assertIsNone(result["autolith_over_ddb"])
        self.assertIsNone(result["leave_one_repository_out"][0]["autolith_over_ddb"])
        good = dict(status="graded", reward=1, submitted=1, through_grade=2, wall=3)
        for change in (dict(submitted=0), dict(submitted=float("nan")), dict(wall=float("inf")),
                       dict(through_grade=0.1), dict(wall=1), dict(reward=True), dict(status="unknown")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                comparison([dict(ddb=good, autolith=dict(good, **change))], 7200)
