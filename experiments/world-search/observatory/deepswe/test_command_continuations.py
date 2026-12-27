"""Protocol and permission checks for worker-selected shell continuations."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from dialogue import parse
from observe_pilot import project
from task_adapter import rejected


def reply(name, **fields):
    return {"text": json.dumps({"action":name, **fields}), "truncated?":False}


class CommandTest(unittest.TestCase):
    def test_only_installed_names_and_one_complete_command(self):
        for name in ("inspect+submit", "share+submit", "inspect+diagnose"):
            with self.subTest(name=name):
                allow = ["inspect","share",name,"signal"]
                good = reply(name,command="test",label="probe")
                self.assertEqual(parse(good,allow),json.loads(good["text"]))
                self.assertEqual(parse(good,["inspect","submit"]),{"action":"invalid"})
                report = reply(name,command="test",signal=dict(name="ready"))
                self.assertEqual(parse(report,allow),{"action":"invalid"})
                self.assertEqual(parse(report,allow,reports={name:"@"+name}),json.loads(report["text"]))
                for bad in (reply(name),reply(name,command=""),reply(name,command="test",readers=["x"]),
                            reply(name,command="test",source="not a revision"),
                            reply(name,output="turn-1",stream="memory",offset=0),
                            dict(good,**{"truncated?":True})):
                    self.assertEqual(parse(bad,allow),{"action":"invalid"})

    def test_only_bounded_names_in_public_view(self):
        for name,expected in [("share+submit","share+submit"),("inspect+submit","inspect+submit"),
                              ("inspect+private-rule","inspect+custom")]:
            events = [dict(kind="intent",role="left",seconds=0,action=name),
                      dict(kind="launched",role="left",seconds=1,command="private-test")]
            rows = project(events,0)
            self.assertEqual((rows[0]["action"],rows[1]["intent"]),(expected,0))
            self.assertNotIn("private",json.dumps(rows))

    def test_rejection_retains_actual_sender(self):
        solve = Mock()
        rejected(solve,"left",SimpleNamespace(digest="a"*64),["right","left"])
        solve.refute.assert_called_once_with("a"*64,"candidate","left",
            "Committed diff does not apply to the clean base.",["right","left"])

    def test_disconnected_console(self):
        # Close both pipe readers before the child can write a progress
        # message. Exercise the actual order print and an inherited stderr.
        with tempfile.TemporaryDirectory() as folder:
            program = """
import subprocess,sys
from pathlib import Path
from worker_control import own_log,q
root = Path(sys.argv[1])
own_log(root)
q.control.Record(root).event("goal","order",decision={"status":"scheduled"},elapsed=0)
subprocess.run([sys.executable,"-c","import sys; print('child',file=sys.stderr)"],check=True)
print("complete",flush=True)
"""
            here=Path(__file__).resolve().parent
            read,write=os.pipe()
            os.close(read)
            try:
                subprocess.run([sys.executable,"-B","-c",program,folder],cwd=here,
                               env=dict(os.environ,PYTHONPATH=os.pathsep.join(map(str,(here,here.parent)))),
                               stdout=write,stderr=write,check=True,timeout=20)
            finally:
                os.close(write)
            self.assertEqual((Path(folder)/"console.log").read_text().splitlines(),
                             ["order goal scheduled [] 0 ","child","complete"])
