"""Protocol and accounting checks for bounded, concurrent repair sessions."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_arrival import ARMS, LIMIT, goal, interval_time, program, q, responses, summarize, worker


class Arrivals(unittest.TestCase):
    def test_only_the_trigger_changes(self):
        self.assertEqual(program("event").replace("plan:delegate-on refuted","plan:delegate"),
                         program("deadline"))
        self.assertEqual(len(q.CASES),5)
        for i,(_,tests,choices) in enumerate(q.CASES):
            self.assertIn(q.note(tests),goal(i))
            valid=[n for n,(expr,_) in zip(q.NAMES,choices,strict=True) if q.valid(i,q.body(expr))]
            self.assertEqual(len(valid),1)
            self.assertNotIn(worker.SIBLING[i],valid)
            for arm in ARMS:
                fixed=responses(i,arm,None)
                self.assertEqual(set(fixed),{"architect","right"})
                self.assertEqual(fixed["right"],[q.action("inspect+submit",command=worker.SIBLING[i]),
                                                 q.action("leave")])
        self.assertLessEqual(LIMIT.output,LIMIT.context)
        self.assertIsNone(worker.choice(0,"late","not-an-edit"))

    def test_concurrent_reservations_are_not_serial_time(self):
        self.assertEqual(interval_time([]),0)
        self.assertEqual(interval_time([(6,11),(0,5),(2,3),(4,7),(15,19)]),15)
        self.assertEqual(interval_time([(1,4),(1,4),(4,7)]),6)
        with self.assertRaises(ValueError):
            interval_time([(2,1)])

    @staticmethod
    def row(wall,proof=None):
        return dict(verified=proof is not None,patch="ok" if proof else None,proof=proof,wall=wall,
                    grants=4,calls=2,tokens=50,reasoning=10,backjumps=1,retired=1,informed=1,
                    early=True,model=1,overlap=0,policy=1,outsideReservations=wall-1,release=0,slots=1)

    def test_unmatched_failures_only_enter_attempt_costs(self):
        one=dict(event=self.row(60,40),deadline=self.row(95))
        result=summarize([one])
        self.assertEqual(result["matched"],0)
        self.assertIsNone(result["times"]["wall"]["gain"])
        both=dict(event=self.row(92,50),deadline=self.row(70,60))
        result=summarize([one,both])
        self.assertEqual(result["matched"],1)
        self.assertEqual(result["times"]["proof"]["gain"]["mean"],10)
        self.assertEqual(result["times"]["wall"]["gain"]["mean"],-22)
        self.assertEqual(result["totals"]["event"]["means"]["wall"],76)
        both["deadline"]["patch"]="different"
        with self.assertRaisesRegex(ValueError,"Different verified edits"):
            summarize([both])
