"""Installed portfolio selection stays outside both the task and model API."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pilot import LOG_BYTES, client, settings
from task_adapter import DDB, LEGACY_DIALOGUE, portfolio
import portfolio_source as packages


class AssemblyTest(unittest.TestCase):
    def test_roundtrip(self):
        agent = client("ddb", assembly="foreground")
        request = json.loads(json.dumps(vars(agent)))
        self.assertEqual(vars(DDB(**request)), request)
        self.assertEqual(request["assembly"]["name"], "foreground")
        self.assertNotIn("assembly", vars(client("ddb", assembly=LEGACY_DIALOGUE)))
        self.assertEqual(vars(client("autolith")), vars(client("autolith", assembly="foreground")))
        with self.assertRaises(ValueError):
            portfolio(log_bytes=1000, initial="other", assembly="foreground")

    def test_new_solve_uses_open_portfolio(self):
        explicit = client("ddb", assembly="open")
        for agent in (client("ddb"), client("ddb", assembly=None), portfolio(log_bytes=LOG_BYTES)):
            self.assertEqual(vars(agent), vars(explicit))
            restored = DDB(**json.loads(json.dumps(vars(agent))))
            self.assertEqual(settings(restored), settings(assembly="open"))
        self.assertEqual(settings(), settings(explicit))
        self.assertNotEqual(settings(), settings(assembly=LEGACY_DIALOGUE))
        self.assertNotIn("assembly", vars(portfolio(log_bytes=0, initial="raw")))
        for value in ("", False, "../open"):
            with self.assertRaises(ValueError):
                client("ddb", assembly=value)

    def test_responsive_binding_preserves_old_opening(self):
        baseline = client("ddb", assembly="open")
        entry = client("ddb", assembly="responsive")
        self.assertEqual(entry.assembly["program"], baseline.assembly["program"])
        self.assertEqual(entry.library, client("ddb", assembly="delegated").library)
        self.assertLessEqual(len(entry.library.encode("utf-16-le")), 65536)
        self.assertNotEqual(entry.initial, baseline.initial)
        restored = DDB(**json.loads(json.dumps(vars(entry))))
        self.assertEqual(settings(restored), settings(assembly="responsive"))
        self.assertEqual(settings(entry)["limits"], settings(baseline)["limits"])
        self.assertEqual(vars(client("autolith", assembly="responsive")), vars(client("autolith")))

    def test_reject_drift_before_startup(self):
        agent = client("ddb", assembly="foreground")
        for field in ("author", "initial", "library", "manifest", "program"):
            request = json.loads(json.dumps(vars(agent)))
            if field == "program":
                request["assembly"]["program"].reverse()
            elif field == "manifest":
                request["assembly"][field] = "0"*64
            else:
                request[field] += " "
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "installed resources"):
                DDB(**request)

    def test_no_inherited_selection(self):
        env = {packages.MODULES: "unknown", "OTHER": "keep"}
        selected = packages.installed("foreground")["assembly"]
        new = packages.bind(env, selected)
        self.assertEqual(json.loads(new[packages.MODULES]), selected["program"])
        self.assertEqual(packages.bind(new), {"OTHER": "keep"})
        self.assertEqual(env[packages.MODULES], "unknown")

    def test_package_names(self):
        for name in (None, "/tmp", "../foreground", "", "a"*49, "a/b", "a.toml", "a\n"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "name"):
                packages.installed(name)

    def test_validate_manifest(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/"portfolios").mkdir()
            path = root/"portfolios/test.toml"
            (root/"one.lain").write_text("one")
            (root/"two.lain").write_text("two")
            (root/"prompt.txt").write_text("prompt")
            (root/"link.lain").symlink_to(root/"one.lain")
            valid = ('program=["one.lain"]\nlibrary=["two.lain","one.lain"]\n'
                     'initial="one.lain"\nauthor="prompt.txt"\n')
            path.write_text(valid)
            self.assertEqual(packages.installed("test",root)["library"], "two\none")
            for bad in (valid+"action=1", valid.split("author=")[0],
                        valid.replace('"two.lain",', '"one.lain",'),
                        valid.replace('["one.lain"]', "[]"),
                        *(valid.replace("one.lain", p) for p in
                          ("../one.lain", "/one.lain", "prompt.txt", "link.lain", "absent.lain"))):
                path.write_text(bad)
                with self.subTest(data=bad), self.assertRaises(ValueError):
                    packages.installed("test",root)
