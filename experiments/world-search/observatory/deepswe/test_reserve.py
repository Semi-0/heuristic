"""Profile separation, controlled arrivals and scoped denial evidence."""
import json
import unittest
from unittest.mock import Mock

from pilot import client, settings
from reserve_control import PROGRAM, reject, scripts
from task_adapter import DDB


class ReserveTest(unittest.TestCase):
    def test_isolated_profile(self):
        agent=client("ddb",assembly="reserve")
        self.assertEqual(vars(agent),vars(DDB(**json.loads(json.dumps(vars(agent))))))
        base=settings(assembly="incremental")
        active=settings(agent)
        self.assertEqual({k for k in active if active[k]!=base[k]},{"assembly","policy"})
        self.assertEqual(active["assembly"]["program"],base["assembly"]["program"])
        self.assertEqual(active["policy"]["initial"],base["policy"]["initial"])
        self.assertNotIn("plan:reserve",client("ddb",assembly="incremental").library)
        self.assertIn("(define plan:reserve",agent.library)
        self.assertIn(PROGRAM.splitlines()[-1],agent.author)

    def test_actions_are_independent_of_freshness(self):
        for first in ("left","right"):
            peer="right" if first=="left" else "left"
            script=scripts(first)
            self.assertEqual(script["architect"],[dict(text=PROGRAM)])
            self.assertEqual(script[first][0]["text"],script[peer][0]["text"])
            self.assertEqual(script[first][1:],script[peer][1:])
            self.assertEqual(script[peer][0]["wait"],"first-shared")
            self.assertEqual(script[first][1]["wait"],"both-shared")
            actions=[json.loads(r["text"])["action"] for r in script[first]]
            self.assertEqual(actions,["share","inspect","submit"])

    def test_rejection_names_only_the_digest(self):
        port=Mock()
        reject(port,"left",Mock(digest="digest",patch=b"private"),["left","right"])
        port.remember.assert_called_once_with("digest","refutation","candidate",
            "Public product check failed for patch digest",["left","right"])
