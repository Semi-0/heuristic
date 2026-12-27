"""Offline admission, isolation and child reconstruction for portfolio channels."""
import json
import unittest
from pathlib import Path

import portfolio_ports
import pilot
import task_owner


class Channels(unittest.TestCase):
    def test_explicit_closed_selection(self):
        for bad in (None, [], "registers", ["audience", "audience"], ["order"],
                    ["portfolio_ports.bind"], [["deliveries"]], [42]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                portfolio_ports.validate(bad)
        self.assertEqual(portfolio_ports.validate(["deliveries", "audience", "registers"]),
                         ["registers", "audience", "deliveries"])
        send = object()
        self.assertIs(portfolio_ports.bind(send, None), send)
        self.assertIs(portfolio_ports.bind(send, {"name":"open"}), send)

    def test_per_session_registers(self):
        def send(op, **payload):
            return dict(status="scheduled", brief={"save-due-ms":[900000]}, resample=True)
        spec = {"ports":["deliveries", "audience", "registers"]}
        one, two = (portfolio_ports.bind(send, spec) for _ in range(2))
        def sample(port, **kwargs):
            board = {"roster":{}}
            port("order", observations=board, **kwargs)
            self.assertEqual(board["registers"], 1)
            return board.get("measurements")
        self.assertIsNone(sample(one))
        self.assertIsNone(sample(two))
        self.assertEqual(sample(one), {"save-due-ms":[900000]})
        self.assertIsNone(sample(one, source="another plan"))


@unittest.skipUnless((Path(__file__).resolve().parents[1]/"portfolios"/"milestones.toml").is_file(),
                     "Requires the staged portfolio client")
class RestoredClient(unittest.TestCase):
    def test_installed_policy(self):
        import supervised
        for name in ("milestones", "supervision"):
            with self.subTest(name=name):
                client = pilot.client("ddb", assembly=name)
                cls = task_owner.CLIENTS["ddb"]
                self.assertIs(type(client), cls)
                self.assertIs(type(supervised.client(assembly=name)), cls)
                config = json.loads(json.dumps(vars(client)))
                self.assertEqual(vars(cls(**config)), config)
                self.assertEqual(config["assembly"]["ports"], ["registers", "audience", "deliveries"])
                self.assertLessEqual(len(client.library.encode("utf-16-le")) // 2, 32768)
                with self.assertRaisesRegex(ValueError, "share one port"):
                    cls(**dict(config, measurements={"saved":[1]}))
                config["assembly"]["ports"].pop()
                with self.assertRaisesRegex(ValueError, "differs from installed"):
                    cls(**config)
        self.assertNotIn("ports", pilot.client("ddb", assembly="open").assembly)
