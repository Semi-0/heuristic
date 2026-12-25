"""Exercise the actual checkout boundary with a local tree and scripted tools."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import solve
from explore import Tools


class CheckoutTest(unittest.TestCase):
    def test_selective_tool_stop(self):
        tools=Tools()
        stop,keep,removed,finish=[threading.Event() for _ in range(4)]
        ready=threading.Barrier(3,timeout=5)
        attempts=[]
        def remove(names):
            attempts.append(names)
            # First attempt misses the command while it is starting.
            if len(attempts)==2:
                removed.set()
        tools.remove=remove
        def run(name,done):
            def wait(*args):
                ready.wait()
                self.assertTrue(done.wait(5))
            arm=SimpleNamespace(name=name,tool=wait)
            tools.run(arm,"apply")
            arm.tool=lambda *args: "finished"
            return tools.run(arm,"check")
        with ThreadPoolExecutor(2) as pool:
            bad=pool.submit(tools.check,stop,run,"refuted",removed)
            other=pool.submit(tools.check,keep,run,"independent",finish)
            try:
                ready.wait()
                tools.interrupt(stop)
                with self.assertRaises(solve.pilot.Stop):
                    bad.result(timeout=6)
                self.assertFalse(other.done())
                self.assertEqual(set(attempts),{("refuted",)})
                # The pool thread must have forgotten the previous stop.
                new=SimpleNamespace(name="next",tool=lambda *args:"ready")
                self.assertEqual(pool.submit(tools.run,new,"edit").result(timeout=3),"ready")
                finish.set()
                self.assertEqual(other.result(timeout=3),"finished")
                with self.assertRaises(solve.pilot.Stop):
                    tools.check(stop,self.fail,None,None)
            finally:
                removed.set()
                finish.set()
                tools.close()
        self.assertFalse(tools.active)

    def test_base_does_not_see_concurrent_edits(self):
        for operation in ("edit","adopt","trial"):
            with self.subTest(operation=operation),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                repo=root/"original"
                repo.mkdir()
                (repo/"value").write_text("base")
                worker=solve.Worker.__new__(solve.Worker)
                solve.pilot.Arm.__init__(worker,root,"solver",repo,"unused",True)
                worker.task={"base_commit":"original"}
                worker.journal=solve.Journal(root)
                worker.start=worker.journal.start
                shutil.copytree(repo,worker.work)
                (worker.work/"value").write_text("private")
                saved=root/"saved.patch"
                saved.write_text("changed")
                barrier=threading.Barrier(2,timeout=5)

                def tool(arm,command):
                    path=arm.work/"value"
                    if command=="probe":
                        self.assertNotEqual(arm.name,worker.name)
                        barrier.wait()
                        self.assertEqual(path.read_text(),"base")
                        path.write_text("probe writes")
                        return "exit 1\nregression"
                    if command=="edit":
                        self.assertEqual(path.read_text(),"private" if operation=="edit" else "base")
                        path.write_text("changed")
                    else:
                        self.assertEqual(command,"git apply --whitespace=nowarn /candidate.patch")
                        self.assertIn(str(saved)+":/candidate.patch:ro",arm.docker_args())
                        path.write_text(saved.read_text())
                    barrier.wait()
                    return "exit 0\n"

                def freeze(arm,base):
                    (arm.path/"submission.patch").write_bytes((arm.work/"value").read_bytes())

                worker.run_cli=tool
                with patch.object(solve.pilot.Arm,"freeze",freeze),ThreadPoolExecutor(2) as pool:
                    check=pool.submit(worker.check,"probe")
                    if operation=="adopt":
                        worker.adopt(saved)
                    else:
                        result=worker.edit("edit") if operation=="edit" else worker.experiment("trial","edit",None)
                        self.assertEqual(result[1],b"changed")
                    self.assertEqual(check.result(),(False,"exit 1\nregression"))
                self.assertEqual((repo/"value").read_text(),"base")
                self.assertEqual((worker.work/"value").read_text(),"private" if operation=="trial" else "changed")
                self.assertEqual({p for p in root.iterdir() if p.is_dir()},{repo,worker.work})
