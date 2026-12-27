"""A measurement is an observation and cannot confer a grant or modify a plan."""
from unittest.mock import Mock
import unittest

from solve_session import SolveSession, measurement_columns
from task_adapter import portfolio
from measured_opening import costs, other


class MeasurementTests(unittest.TestCase):
    def test_both_repairs_are_held_out(self):
        for i in range(5):
            reference=[{"history":dict(decision=j,feedbackToGrant=j+1),
                        "skip":dict(feedbackToGrant=j+2,proof=j+3,wall=j+4,patch="private")}
                       for j in range(5)]
            reference[i]=reference[other(i)]=None
            data=measurement_columns(costs(reference,i))
            self.assertEqual(data["planner-ms"],[1000*j for j in range(5) if j not in (i,other(i))])
            self.assertEqual(set(data),{"planner-ms","with-review-ms","autonomous-ms","proof-ms","wall-ms"})

    def test_numeric_columns_only(self):
        for bad in [{},[],{"x":[]},{"x":[1],"y":[2,3]},{"x/y":[1]},{"x\n":[1]},
                    {"x) (define plan 0)":[1]},{"t":list(range(17))},
                    {"x"+str(i):[1] for i in range(13)},{"x"*41:[0]},
                    *[{"x":[x]} for x in [None,True,False,"1",1.0,{},[],2**53,-1]]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                measurement_columns(bad)
        self.assertIsNone(measurement_columns(None))
        good={"x"+str(i):[2**53-1]*16 for i in range(12)}
        self.assertEqual(measurement_columns(good),good)

    def test_costs_are_nested_and_scoped(self):
        values={"capacity":[1,2],"tool-ms":[3,4]}
        owner=portfolio(log_bytes=1000,assembly="delegated",measurements=values)
        values["capacity"][0]=100
        self.assertEqual(owner.measurements["capacity"][0],1)
        send=Mock(return_value=dict(opened=True,counted=True))
        session=SolveSession(send,None,Mock(),["architect"],3,owner.initial,owner.library,
                             counted=True,measurements=owner.measurements)
        owner.measurements["capacity"].pop()
        original=dict(capacity=4)
        send.return_value=dict(status="scheduled",issued=[dict(role="architect",request=[1,"architect"])],
                               remaining=2,cancel=[])
        session.order(["architect"],original)
        sent=send.call_args.kwargs
        self.assertEqual(sent["source"],[owner.library,owner.initial])
        board=sent["observations"]
        self.assertEqual(board["capacity"],4)
        self.assertEqual(board["measurements"]["capacity"],[1,2])
        board["measurements"]["capacity"].pop()
        session.author_brief("architect",original)
        self.assertEqual(send.call_args.kwargs["board"]["measurements"]["capacity"],[1,2])
        self.assertEqual(original,dict(capacity=4))
        with self.assertRaises(ValueError):
            session.author_brief("architect",dict(measurements=values))

    def test_effect_policy_and_no_measurements(self):
        for columns in (None,{"ms":[1]}):
            send=Mock(return_value=dict(opened=True))
            s=SolveSession(send,None,Mock(),["one"],3,"base",measurements=columns)
            cursor=s.policy("policy")
            send.return_value=dict(plan={"go":1},continuation=True)
            cursor.sample({"turn":1})
            self.assertEqual(cursor.history,[dict(turn=1,measurements=columns) if columns else dict(turn=1)])
            self.assertEqual(cursor.history[0],send.call_args.kwargs["observations"])
