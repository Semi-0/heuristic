"""Verify the synthetic verifier independently before involving either client."""
from io import BytesIO
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

if find_spec("harbor") is None:
    raise unittest.SkipTest("The binary fixture uses the optional Harbor environment")

from audit_grader import grade
from delivery_control import CLIENTS, INIT, SETUP, clients, inputs, payload
from task_owner import CLIENTS as ORIGINAL


class Delivery(unittest.TestCase):
    def test_child_reconstructs_real_clients(self):
        for parent in clients():
            child = CLIENTS[parent.name](**json.loads(json.dumps(vars(parent))))
            self.assertEqual(vars(parent),vars(child))
            for client in (parent,child):
                self.assertIs(type(client).run,ORIGINAL[client.name].run)
                self.assertEqual(client.initialize, INIT+"\n"+SETUP)
                self.assertNotIn("initialize",vars(client))

    def test_complete_envelope(self):
        tests = inputs()
        with tarfile.open(fileobj=BytesIO(payload(tests,b"committed"))) as tar:
            expected = {"tests/"+k:v for k,v in tests.items()}
            expected["logs/artifacts/model.patch"] = b"committed"
            self.assertEqual({name:tar.extractfile(name).read() for name in tar.getnames()},expected)
            self.assertEqual(tar.getmember("tests/test.sh").mode,0o755)
            subprocess.run(["bash","-n"],input=tests["test.sh"],check=True)

    def test_missing_dirty_and_leaked(self):
        tests = inputs()
        for data,leak,score in [(None,False,0),(b"dirty",False,0),(b"\0*\xff",True,0),(b"\0*\xff",False,1)]:
            with self.subTest(data=data,leak=leak), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root/"app").mkdir()
                if data:
                    (root/"app/result.bin").write_bytes(data)
                if leak:
                    (root/"bridge").mkdir()
                subprocess.run([sys.executable,"-I","-",tmp,tmp],input=tests["grader.py"],check=True)
                result = grade(json.loads(tests["config.json"]),root)
                self.assertEqual(result["reward"],score)
                self.assertEqual(result["p2p_passed"],1-int(leak))
                self.assertEqual(result["f2p_passed"],int(data==b"\0*\xff"))


if __name__=="__main__":
    unittest.main()
