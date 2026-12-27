"""Simulated timing and offline inspection of the pinned endpoint. No client process."""
import argparse
from contextlib import contextmanager, nullcontext, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
import time
import unittest
from unittest.mock import patch

import pilot
import invoke
from check_grader import require


class Timing(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.home/"fixture"
        seed = SimpleNamespace(image="layer", digest="digest")
        self.config = dict(storage=dict(plan=dict(roles=["one"]),branch={},native={}),
                           settings=pilot.settings(),pairs=[dict(solver="layer",task=dict(task="sample"))])
        sample = self.config, {"sample":({}, None)}, {"layer":seed}
        self.enterContext(patch("pilot.catalog", return_value=sample))
        self.provision = self.enterContext(patch("pilot.provision", return_value=nullcontext({})))
        self.assign = self.enterContext(patch("pilot.assignment", side_effect=self.fixture))

    @staticmethod
    def fixture(*args, started, **kwargs):
        now = time.monotonic()-started
        return dict(start=started, submitted=now, wall=now, status="graded", reward=0,
                    task=dict(task="sample"))

    def invoke(self, arm="ddb", frozen=None):
        config = self.config if frozen is None else frozen
        return pilot.one(self.path, self.home, config, 1, arm, SimpleNamespace(slots=4), 1)

    def test_matched_time_origin(self):
        for arm in ("ddb", "autolith"):
            self.path = self.home/arm
            row = self.invoke(arm)
            self.assertEqual(self.assign.call_args.args[4].name, arm)
            self.assertEqual(self.assign.call_args.args[6], pilot.LIMITS)
            self.assertEqual(self.provision.call_args.args[3], ["one"] if arm=="ddb" else [])
            self.assertEqual(row["start"], self.assign.call_args.kwargs["started"])
            self.assertEqual(row["reward"], 0)
            clocks = [row[k] for k in ("admission","setup","submitted","through_grade","wall")]
            self.assertEqual(clocks, sorted(clocks))

    def test_frozen_caller_preserves_order_profile_and_single_use(self):
        config = self.config
        config["pairs"][0].update(task=dict(pair=1,task="sample"), order=["autolith","ddb"])
        config["settings"] = pilot.settings(assembly="responsive", output=32768)
        self.assign.side_effect = lambda *a, **kw: dict(self.fixture(*a, **kw), task=config["pairs"][0]["task"])
        folder = self.home.resolve()
        invoke.Supply.create(folder/"supply", 4)
        pilot.write(folder/"frozen.json", config)
        files = [Path(invoke.__file__).resolve(), folder/"frozen.json"]
        (folder/"frozen.sha256").write_text("".join(
            f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in files))
        self.enterContext(patch("invoke.watchdog_unit", return_value="fixture"))
        provider = self.enterContext(patch("invoke.health", return_value={}))
        with redirect_stdout(StringIO()):
            with self.assertRaisesRegex(ValueError, "Missing preceding"):
                invoke.invoke(folder, 1, "ddb")
            for name in ("autolith","ddb"):
                result = invoke.invoke(folder, 1, name)
                self.assertEqual(result["status"], "graded")
                args = self.assign.call_args.args
                self.assertEqual((args[4].name, args[6].output), (name, 32768))
                if name == "ddb":
                    self.assertEqual(args[4].assembly["name"], "responsive")
                else:
                    self.assertFalse(hasattr(args[4], "assembly"))
                with self.assertRaisesRegex(ValueError, "Already attempted"):
                    invoke.invoke(folder, 1, name)
            (folder/"CANCELLED.md").touch()
            with self.assertRaisesRegex(ValueError, "Stopped campaign"):
                invoke.invoke(folder, 1, "ddb")
        self.assertEqual(provider.call_count, 2)
        self.assertEqual(self.assign.call_count, 2)
        config["settings"]["policy"]["author"] = "stale"
        with self.assertRaisesRegex(ValueError, "Changed frozen"):
            pilot.frozen_profile(config)

    def test_configuration_drift_stops_before_provisioning(self):
        with self.assertRaises(ValueError):
            self.invoke(frozen=dict(self.config,settings={}))
        self.provision.assert_not_called()
        self.assign.assert_not_called()

    def test_old_profile_stops_both_arms_before_provisioning(self):
        for arm in ("ddb", "autolith"):
            for old in (pilot.LEGACY_DIALOGUE, "foreground"):
                self.path = self.home/(arm + str(old is pilot.LEGACY_DIALOGUE))
                frozen = dict(self.config, settings=pilot.settings(assembly=old))
                with self.assertRaisesRegex(ValueError, "Changed pilot inputs"):
                    self.invoke(arm, frozen)
                self.assertEqual(pilot.read(self.path/"terminal.json")["status"], "interrupted")
        self.provision.assert_not_called()
        self.assign.assert_not_called()

    def test_failed_release_does_not_count_a_grade(self):
        @contextmanager
        def fail():
            yield {}
            raise OSError("unmount")
        self.provision.return_value = fail()
        with self.assertRaises(OSError):
            self.invoke()
        row = pilot.read(self.path/"terminal.json")
        self.assertEqual(row["status"], "interrupted")
        self.assertNotIn("reward", row)
        with self.assertRaises(FileExistsError):
            self.invoke()
        self.assign.assert_called_once()

    def test_both_arms_require_the_same_explicit_output(self):
        self.config["settings"] = pilot.settings(output=32768)
        with self.assertRaisesRegex(ValueError, "Changed pilot inputs"):
            self.invoke()
        self.provision.assert_not_called()
        for arm in ("autolith","ddb"):
            pilot.one(self.home/arm, self.home, self.config, 1, arm,
                      SimpleNamespace(slots=4), 1, output=32768)
            self.assertEqual(self.assign.call_args.args[6].output, 32768)
        for invalid in (0, 131072, True):
            with self.assertRaises(ValueError):
                pilot.settings(output=invalid)

    def test_interruption_does_not_resubmit(self):
        self.assign.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.invoke()
        self.assign.assert_called_once()
        self.provision.return_value = nullcontext({})
        self.assertEqual(pilot.read(self.path/"terminal.json")["reason"], "TimeoutError")


def inspect(root, *, assembly=None, frozen=None, output=pilot.LIMITS.output):
    """Stop at the solver boundary after reusing one audited input snapshot."""
    snapshot = pilot.catalog(root, assembly=assembly, output=output)
    if frozen is None:
        frozen = snapshot[0]
    require(frozen == snapshot[0], "Pilot settings differ")
    # Check the experimental inputs against the original preparation even when
    # a new Lain package or runner intentionally has different source hashes.
    original = pilot.read(root/"toolchains/pilot.json")
    require(original["settings"]["limits"] == vars(pilot.LIMITS), "Changed baseline limits")
    original["settings"]["limits"]["output"] = output
    def common(record):
        shared = {k:v for k,v in record["settings"].items()
                  if k not in ("policy", "runner", "assembly", "topology")}
        return dict(record, settings=shared)
    require(common(frozen) == common(original), "Changed task, budget or storage")
    rows = []

    class Stop(Exception):
        pass

    def stop(path, task, client, store, limits, upstream, grade, *, layer, started, abortable):
        require(abortable is False, "Unexpected provider abort mode for this pilot")
        pair = frozen["pairs"][task.number-1]
        if client.name == "ddb":
            require(pilot.settings(client, output=output) == frozen["settings"], "Wrong portfolio binding")
        else:
            require(not hasattr(client,"assembly"), "Leaked portfolio to native")
        require(task.identity() == pair["task"] and layer["image"] == pair["solver"]
                and vars(limits) == original["settings"]["limits"] and started <= time.monotonic(), "Changed endpoint")
        with patch("submission.verify_committed") as verify:
            grade(path)
            require(verify.call_args.args[0] == task, "Grader binding changed")
        rows.append(dict(pair=task.number, arm=client.name, goal=task.identity()["goal_sha256"]))
        raise Stop

    def layout(path, tools, policy, roles, emit, *, seed):
        require(bool(roles) == ("worker" in policy), "Wrong storage profile")
        return nullcontext(policy)

    with tempfile.TemporaryDirectory() as tmp, patch("pilot.catalog", return_value=snapshot), \
            patch("pilot.provision", side_effect=layout), patch("task_owner.once", side_effect=stop):
        for i, pair in enumerate(frozen["pairs"], 1):
            for name in pair["order"]:
                try:
                    pilot.one(Path(tmp)/f"{i}-{name}", root, frozen, i, name, SimpleNamespace(slots=4), 1,
                              assembly=assembly, output=output)
                except Stop:
                    continue
                raise AssertionError("Unexpected client launch")
    require(len(rows) == 20 and all(a["pair"] == b["pair"] and a["goal"] == b["goal"]
            and {a["arm"], b["arm"]} == {"ddb","autolith"} for a,b in zip(rows[::2],rows[1::2])),
            "Incomplete comparison")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--frozen", type=Path, help="Require every field to match this saved configuration")
    pilot.selection(parser)
    args = parser.parse_args()
    print(json.dumps(inspect(args.root.resolve(), assembly=args.assembly, output=args.output,
                             frozen=pilot.read(args.frozen) if args.frozen else None), indent=2))
