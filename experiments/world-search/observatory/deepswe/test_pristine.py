"""Storage contracts without Docker, FUSE, a solver or model."""
from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import task_adapter  # Install the Observatory module path.
from pristine import Seed, admitted
import scratch
from volumes import MIB, volume, Volume

IMAGE = "sha256:"+"b"*64
OTHER = "sha256:"+"a"*64


class Pristine(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.file = self.root/"base"
        with self.file.open("xb") as file:
            file.write(b"base")
            file.seek(32*MIB-4)
            file.write(b"tail")
        self.file.chmod(0o400)
        self.seed = Seed(self.file,IMAGE,32,Seed.measure(self.file))
        self.target = self.root/"target"

    def test_choice(self):
        take = dict(method="fork",source=IMAGE)
        self.assertIs(admitted(take,IMAGE,self.seed),self.seed)
        self.assertIsNone(admitted({"method":"copy"},IMAGE,self.seed))
        for choice,source,seed in [(take,IMAGE,None),(take,OTHER,self.seed),
                                   (take,IMAGE,replace(self.seed,image=OTHER)),
                                   (dict(take,extra=True),IMAGE,self.seed)]:
            with self.assertRaises(ValueError):
                admitted(choice,source,seed)

    def test_private_sparse_storage(self):
        self.seed.fork(self.target,32)
        self.assertLess(self.target.stat().st_blocks*512,MIB)
        with self.target.open("r+b") as f:
            self.assertEqual(f.read(6),b"base\0\0")
            f.seek(-4,os.SEEK_END)
            self.assertEqual(f.read(4),b"tail")
            f.seek(0)
            f.write(b"edit")
        self.assertEqual(self.seed.digest,Seed.measure(self.file))
        with self.assertRaises(FileExistsError):
            self.seed.fork(self.target,32)
        with self.target.open("rb") as f:
            self.assertEqual(f.read(4),b"edit")

    def test_no_aliases_or_tampering(self):
        alias = self.root/"alias"
        alias.symlink_to(self.file)
        with self.assertRaises(OSError):
            replace(self.seed,path=alias).fork(self.target,32)
        alias.unlink()
        os.link(self.file,alias)
        with self.assertRaises(ValueError):
            self.seed.fork(self.target,32)
        alias.unlink()
        self.file.chmod(0o600)
        with self.assertRaises(ValueError):
            self.seed.fork(self.target,32)
        with self.file.open("r+b") as f:
            f.write(b"edit")
        self.file.chmod(0o400)
        with self.assertRaisesRegex(ValueError,"Changed baseline"):
            self.seed.fork(self.target,32)
        self.assertFalse(self.target.exists())

    def test_expansion_failure_has_no_usable_target(self):
        with self.assertRaises(ValueError):
            self.seed.fork(self.target,31)
        with patch("pristine.subprocess.run",side_effect=[None,TimeoutError]) as run:
            with self.assertRaises(TimeoutError):
                self.seed.fork(self.target,64)
        self.assertEqual([c.args[0][0] for c in run.call_args_list],["e2fsck","resize2fs"])
        self.assertTrue(all(c.args[0][-1]==self.target for c in run.call_args_list))
        self.assertFalse(self.target.exists())
        self.assertEqual(self.seed.digest,Seed.measure(self.file))

    def test_mount_precedes_use_and_only_success_seals(self):
        exe = self.root/"usr/bin/fuse2fs"
        exe.parent.mkdir(parents=True)
        exe.touch()
        (self.root/"lib"/(os.uname().machine+"-linux-gnu")).mkdir(parents=True)
        proc = Mock()
        proc.poll.return_value = None
        proc.wait.return_value = 0
        with patch("volumes.subprocess.Popen",return_value=proc), patch("volumes.subprocess.run"), \
             patch("volumes.os.statvfs",return_value=Mock(f_blocks=8192,f_frsize=4096)), \
             patch("volumes.Volume.verify"), patch.object(Path,"is_mount",side_effect=[True,True,True,False]*2):
            with self.assertRaises(TimeoutError):
                with volume(self.root,self.root,32,save=self.target):
                    raise TimeoutError
            self.assertFalse(self.target.exists())
            with volume(self.root,self.root,32,save=self.target):
                self.assertFalse(self.target.exists())
            self.assertEqual(self.target.stat().st_mode & 0o777,0o400)
        self.assertFalse(list(self.root.glob("volume-*")))
        with self.assertRaises(ValueError):
            with volume(self.root,self.root,32,seed=self.seed,save=self.target):
                self.fail()

    def test_mount_for_another_image(self):
        disk = Volume("/private/volume-id/export",1,32*MIB,32,IMAGE)
        docker = Mock(return_value=b"{}")
        with patch("scratch.validate"),self.assertRaisesRegex(ValueError,"Wrong workspace baseline"):
            scratch.check(docker,"cid",{"Image":OTHER},{},disk)
        self.assertEqual(docker.call_count,1)
