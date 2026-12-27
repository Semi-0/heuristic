"""Peer identity and dispatch checks with a scripted allocation port."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from solve_session import SolveSession


class ReviewGrants(unittest.TestCase):
    def setUp(self):
        self.send = Mock(return_value={"opened":True, "counted":True})
        self.emit = Mock(return_value="review1")
        self.peers = {"a":"x","b":"y"}
        self.offers = [("a1",dict(reviewer="x",limit=13000)), ("b1",dict(reviewer="y",limit=14000))]

    def session(self):
        session = SolveSession(self.send,None,self.emit,["a","b"],6,"policy",
                               counted=True,reviewers=self.peers)
        session.active = {"a1":[1,"a"],"b1":[1,"b"]}
        self.send.reset_mock()
        return session

    def test_require_distinct_known_readers_before_open(self):
        for counted, peers in [(False,self.peers),(True,{"c":"x"}),(True,{"a":"b"}),
                               (True,{"a":"x","b":"x"}),(True,{"b":""})]:
            with self.assertRaises(ValueError):
                SolveSession(self.send,None,self.emit,["a","b"],6,"policy",counted=counted,reviewers=peers)
        self.send.assert_not_called()

    def test_invalid_or_duplicate_invitation_cannot_order(self):
        port = self.session()
        a,b = self.offers
        for items in ([a,a], [("closed",b[1])], [("a1",b[1])]):
            with self.assertRaises(ValueError):
                port.offer_reviews(items,{})
        self.assertEqual(port.offer_reviews([],{}),0)
        self.send.assert_not_called()

    def test_declined_without_spending_another_turn(self):
        for decision in [dict(status="consume"),dict(status="exhausted"),
                         dict(status="scheduled",issued=[],remaining=6,cancel=[])]:
            port = self.session()
            self.send.return_value = decision
            self.assertEqual(port.offer_reviews(self.offers,{}),0)
            self.send.assert_called_once()
            self.assertEqual(port.remaining,6)
            self.assertEqual(set(port.active),{"a1","b1"})
            self.send.return_value = {"opened":True, "counted":True}

    def test_policy_can_pick_second_without_replacing_either_owner(self):
        port = self.session()
        self.send.side_effect = [
            dict(status="scheduled",issued=[dict(role="y",request=[2,"y"])],remaining=5,cancel=[]),
            dict(started="review1",context={"status":"ready"})]
        board = {"tokens-free":30000}
        self.assertEqual(port.offer_reviews(self.offers,board),1)
        order,start = self.send.call_args_list
        self.assertEqual(order.kwargs["ready"],["x","y"])
        self.assertEqual(order.kwargs["protected"],["a","b"])
        self.assertEqual(order.kwargs["observations"]["review-window"],14000)
        self.assertEqual(board,{"tokens-free":30000})
        self.assertEqual(start.kwargs["call"],dict(id="review1",review=[1,"b"]))
        self.assertEqual(port.active,{"a1":[1,"a"],"b1":[1,"b"],"review1":[2,"y"]})
        self.assertFalse(port.pending)
        self.assertEqual(port.remaining,5)
