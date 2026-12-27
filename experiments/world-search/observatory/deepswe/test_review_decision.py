"""Inputs, budgets, matching and trace identity for optional review."""
import unittest
from unittest.mock import patch
from audit_review_decision import compare, indexed
from review_decision import ARMS, LIMIT, PRIOR, measurements, order, program, scripts


def examples():
    return [{name:dict(proof=10*i+j+.1234,wall=10*i+j+1,patch="private")
             for j,name in enumerate(("during","wait","skip"))} for i in range(5)]


class DecisionTests(unittest.TestCase):
    def test_holdout(self):
        for i in range(5):
            trials=examples()
            before=measurements(trials,i,"history")
            trials[i]=None
            self.assertEqual(measurements(trials,i,"history"),before)
            self.assertEqual(before["during-proof-ms"],[10000*j+123 for j in range(5) if j!=i])
            self.assertEqual(before["skip-wall-ms"],[10000*j+3000 for j in range(5) if j!=i])
            self.assertNotIn("private",program(before))
            self.assertEqual(measurements(trials,i,"blind"),{"manuals":[]})

    def test_no_source_in_costs(self):
        for value in (True,"(define plan 0)",-1):
            with self.assertRaises(ValueError):
                program({"skip-wall-ms":[value]})

    def test_same_opportunities(self):
        self.assertEqual(LIMIT.calls,6)
        self.assertEqual((LIMIT.slots,LIMIT.output),(PRIOR.slots,PRIOR.output))
        for i in range(5):
            self.assertEqual(order(i),ARMS[::1 if i%2==0 else -1])
            teams=[scripts(i,measurements(examples(),i,a),None,None) for a in ARMS]
            for t in teams:
                self.assertEqual(t["architect"][1:3],[None,None])
                t["architect"].pop(0)
            self.assertEqual(*teams)

    def test_require_matched_patch(self):
        good=dict(verified=True,patch="a",proof=20,wall=48)
        pairs=[dict(a=good,b=row) for row in (dict(good,proof=24,wall=33),
               dict(good,patch="b"),dict(good,verified=False))]
        result=compare(pairs,"a","b")
        self.assertEqual(result["matched"],1)
        self.assertEqual(result["proof"]["mean"],-4)
        self.assertEqual(result["wall"]["median"],15)

    def test_trace_bijection(self):
        from pathlib import Path
        with patch.object(Path,"glob",return_value=[1,2]),patch("audit_review_decision.read",
                side_effect=lambda n:dict(requestId=n)):
            for keys in ([1],[1,1],[1,3]):
                with self.assertRaises(ValueError):
                    indexed(Path("."),[dict(id=k) for k in keys],"request")
            self.assertEqual(set(indexed(Path("."),[dict(id=2),dict(id=1)],"response")),{1,2})
