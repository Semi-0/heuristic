"""An admitted author, an effective policy change and a repair are different observations."""
from hashlib import sha256
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_author_context import ARMS, LIMIT, goal, options, participants, program, q, summarize
from render_author_context import known_attempt


class AuthorContext(unittest.TestCase):
    def test_matched_review(self):
        self.assertEqual(LIMIT.calls,5)
        self.assertEqual(len(q.CASES),5)
        self.assertEqual(program("full").replace('(data:vector "worker" "planner")','(data:vector)'),
                         program("compact"))
        for i,(_,tests,choices) in enumerate(q.CASES):
            self.assertIn(q.note(tests),goal(i))
            self.assertEqual(set(options(i).values()),set(q.NAMES))
            valid=[r for r,n in options(i).items() if q.valid(i,q.body(choices[q.NAMES.index(n)][0]))]
            self.assertEqual(len(valid),1)
            self.assertIn(valid[0],("tool","late"))
            left,right=(participants(i,k,None) for k in ARMS)
            for item in (left,right):
                _,actual,extra=item.pop("architect")
                self.assertIsNone(actual)
                self.assertEqual(extra,q.action("yield"))
            self.assertEqual(left,right)

    def test_render_only_known_assignments(self):
        def project(body):
            return known_attempt(sha256(body.encode()).hexdigest())
        text='(define plan (plan:attempt 2 (data:vector "tool" "late" "left")))'
        self.assertEqual(project(text),dict(width=2,workers=["tool","late","left"]))
        self.assertIsNone(project(text+' ;; private'))
        self.assertIsNone(project(text.replace('"tool"','"late"')))
        self.assertIsNone(project(text.replace('"left"','"unknown"')))
        self.assertIsNone(project(text.replace(' 2 ',' 4 ')))

    def test_solved_by_fallback_is_not_an_author_win(self):
        def row(t,patch=None):
            return dict(verified=bool(patch),calls=1,admitted=False,changedFirst=False,
                        authorGrants=False,parallel=False,grants=4,tokens=123,action="truncated",
                        wall=t,proof=t-1 if patch else None,patch=patch,prompt=23,completion=100,
                        reasoning=100,inference=45,policy=6)
        pair=dict(compact=row(61,"abc"),full=row(65,"abc"))
        for second in (row(90),row(90,"other")):
            result=summarize([pair,dict(compact=row(51,"abc"),full=second)])
            self.assertEqual(result["matched"],1)
            self.assertEqual(result["compactGains"]["wall"]["mean"],4)
            self.assertEqual(result["totals"]["compact"]["verified"],2)
            self.assertEqual(result["totals"]["compact"]["admitted"],0)
            self.assertEqual(result["totals"]["compact"]["authorGrants"],0)
            self.assertEqual(result["totals"]["compact"]["truncated"],2)
            self.assertEqual(result["totals"]["compact"]["wall"]["mean"],56)
