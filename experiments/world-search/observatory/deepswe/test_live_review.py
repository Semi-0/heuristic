"""Distinguish a retired review from an adopted change and an unused slot."""
from collections import Counter
import unittest
from unittest.mock import patch
from audit_live_review import confirm_retirement, summarize
from live_review import ARMS, ORDERS, program
from overlap_review import program as control


class ReviewTests(unittest.TestCase):
    def test_comparison(self):
        self.assertEqual(len(set(ORDERS)),5)
        for row in ORDERS:
            self.assertCountEqual(row,ARMS)
        for column in zip(*ORDERS):
            self.assertEqual(sorted(Counter(column).values()),[1,2,2])
        self.assertEqual(program("during"),control("concurrent"))
        self.assertEqual(program("wait"),control("serial"))
        self.assertEqual(program("skip"),program("during").replace("consult-once trigger","consult-once (plan:always false)"))
        self.assertNotEqual(program("skip"),program("during"))

    def test_matched_proofs_and_walls(self):
        def row(t,p,patch):
            return dict(calls=1,admitted=False,authorGrants=False,grants=4,tokens=123,
                        proofPending=bool(p and p<t-1),retiredByProof=bool(p and p<t-1),
                        finish="length",verified=bool(patch),wall=t,proof=p,patch=patch)
        group=dict(during=row(102,30,"a"),wait=row(106,105,"a"),skip=row(28,27,"a"))
        summary=summarize([group,dict(group,wait=row(123,None,None)),dict(group,wait=row(110,109,"b"))])
        self.assertEqual(summary["differences"]["duringMinusSkip"]["matched"],3)
        pair=summary["differences"]["waitMinusDuring"]
        self.assertEqual(pair["matched"],1)
        self.assertEqual(pair["proof"]["mean"],75)
        self.assertEqual(pair["wall"]["mean"],4)
        self.assertEqual(summary["totals"]["during"]["retiredByProof"],3)
        self.assertEqual(summary["totals"]["wait"]["verified"],2)
        self.assertEqual(summary["totals"]["during"]["authorGrants"],0)

    def test_retirement_requires_physical_receipt(self):
        lease=[8,"A"]
        req=[dict(seconds=2,purpose="author"),dict(seconds=8,purpose="consult")]
        book=[dict(issued=[[2,"A"],lease],cancel=[]),
              dict(issued=[],action="verified",seq=3,sealed=True,draining=[lease],cancel=[lease]),
              dict(issued=[],action="retired",seq=4,receipt=lease,busy=[],cancel=[])]
        def get(kind,*args):
            return req if kind=="model_request" else []
        review=dict(request=8,action="retired",response=19)
        with patch("audit_live_review.rows",return_value=book):
            self.assertTrue(confirm_retirement(None,get,review,12))
            for mutation in (dict(action="accepted"),dict(busy=[lease]),dict(seq=1)):
                with patch.dict(book[-1],mutation), self.assertRaises(ValueError):
                    confirm_retirement(None,get,review,12)
