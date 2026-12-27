"""Check the offline launcher and time accounting without starting an interpreter."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import audit_startup as audit
import pilot_replay
from startup_control import transport


class StartupTest(unittest.TestCase):
    def test_pilot_replay_requires_a_terminal_for_each_arm(self):
        complete = dict(events=[dict(k="terminal")],pair=1,client="ddb")
        with tempfile.TemporaryDirectory() as work:
            p = Path(work)
            (p/"frozen.json").write_text(json.dumps(dict(settings=dict(limits=dict(tokens=131072))))+"\n")
            with patch.object(pilot_replay,"snapshot") as project:
                for arms in ([],[complete,dict(events=[])],[dict(events=[dict(k="request")])]):
                    project.return_value = dict(arms=arms)
                    with self.assertRaises(ValueError):
                        pilot_replay.render(p)
                project.return_value = dict(arms=[complete])
                self.assertIn('id="ds-recorded"',pilot_replay.render(p))
                (p/"01/ddb/attempt").mkdir(parents=True)
                (p/"01/ddb/attempt/meter.jsonl").write_text("")
                with self.assertRaises(ValueError):
                    pilot_replay.render(p)

    def test_only_the_scripted_host_receives_the_override(self):
        env = dict(JDK_JAVA_OPTIONS="ambient",JAVA_TOOL_OPTIONS="ambient",_JAVA_OPTIONS="ambient",
                   OBS_COUNTED_TURNS="1")
        with patch("startup_control.bridge_session.interpreter") as launch:
            transport("first")(Path("/fixture"),environment=env)
            first = launch.call_args
            transport("standard")(Path("/fixture"),environment=env)
            standard = launch.call_args
            with self.assertRaises(KeyError):
                transport("other")
        self.assertEqual(launch.call_count,2)
        self.assertEqual(standard.args,first.args)
        self.assertEqual(standard.args[1][-2].name,"startup_transport.clj")
        self.assertEqual(standard.kwargs["environment"],dict(OBS_COUNTED_TURNS="1"))
        self.assertEqual(first.kwargs["environment"],dict(OBS_COUNTED_TURNS="1",
                         JDK_JAVA_OPTIONS="-XX:TieredStopAtLevel=1"))
        self.assertEqual(env["JDK_JAVA_OPTIONS"],"ambient")

    def test_host_settings_must_match_the_recording(self):
        flags = dict(TieredCompilation="true",TieredStopAtLevel="4",UseG1GC="true",
                     MaxHeapSize="939524096",ActiveProcessorCount="2")
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            def write(options):
                data = {"flags":options,"java":"jdk","compiler-bytes":100}
                (folder/"host.json").write_text(json.dumps(data))
            write(flags)
            self.assertEqual(audit.host(folder,"standard"),("jdk",100))
            with self.assertRaises(ValueError):
                audit.host(folder,"first")
            for key in flags:
                write(dict(flags,**{key:"changed"}))
                with self.assertRaises(ValueError):
                    audit.host(folder,"standard")

    def test_completed_costs_match_the_projection(self):
        rows = [dict(kind="receipt",seconds=t,op="order",elapsed=.125) for t in (1,1.5)]
        details = dict(order=[2,250000,125000])
        self.assertEqual(audit.returns(rows,[dict(resumes=details)]),details)
        for field in range(3):
            values = list(details["order"])
            values[field] += 1
            with self.assertRaises(ValueError):
                audit.returns(rows,[dict(resumes=dict(order=values))])
        with self.assertRaises(ValueError):
            audit.returns([rows[0],dict(rows[1],seconds=1.1)],[dict(resumes=details)])
        with self.assertRaises(ValueError):
            audit.returns(rows,[])
