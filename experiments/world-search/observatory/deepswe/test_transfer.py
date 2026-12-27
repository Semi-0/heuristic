"""Control verdict tests. No provider, prompt or grading input is required."""
import unittest
from unittest.mock import patch

from transfer_control import BUDGET, scenario


class TransferTest(unittest.TestCase):
    def replay(self, *, change=None, answers=("written","second_key","first_key")):
        frames = [
            dict(author=True,observed=["first"]),
            dict(author=False,review="retain",observed=["second"],ids=["second"],version=1),
            dict(author=False,review="covered",observed=["first"],ids=["first"],version=1,trials=[]),
        ]
        if change:
            index, options = change
            frames[index].update(options)
        markers = []
        def emit(*args):
            markers.append(args)
        delivered = []
        def ask():
            i = len(delivered)
            delivered.append(len(markers))
            return frames[i],answers[i]
        with patch("transfer_control.marker",side_effect=["first_key","second_key"]):
            result = scenario(emit,ask,lambda item:emit("withdraw",item))
        self.assertEqual(delivered,[2,4,6])
        self.assertEqual(markers,[("first","Decision first_key",7),("noise","Successful packaging",0),
                                  ("second","Decision second_key",9),("later","Successful build",0),
                                  ("withdraw","second"),("finish","Successful cleanup",0)])
        self.assertEqual(len(delivered),BUDGET.calls)
        return result

    def test_exact(self):
        self.assertTrue(self.replay()["correct"])

    def test_guesses_do_not_certify_reuse(self):
        for i,k,v in [(1,"version",0),(1,"author",True),(1,"ids",["later"]),
                      (1,"review","invalid"),(2,"trials",["retain"]),(2,"observed",["second"]),
                      (2,"version",2),(2,"review","restore"),(2,"ids",["second"]),(2,"author",True)]:
            with self.subTest(i=i,k=k):
                self.assertFalse(self.replay(change=(i,{k:v}))["correct"])

    def test_answers_need_both_cursors(self):
        for words in [("a","first_key","first_key"), ("a","second_key","second_key")]:
            result = self.replay(answers=words)
            self.assertTrue(result["reused"])
            self.assertFalse(result["correct"])


if __name__=="__main__":
    unittest.main()
