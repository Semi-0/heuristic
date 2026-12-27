"""Run with python3 -m unittest test_probe in this directory. No Docker required."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from probe import CHECK, verify_image


class ProbeChecks(unittest.TestCase):
    def test_only_a_clean_negative_search_passes(self):
        # Exercise the actual shell checks without requiring an ARM container.
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)

            def git(*args):
                return subprocess.check_output(["git", "-C", root, *args], text=True).strip()

            git("init", "--quiet")
            git("config", "core.hooksPath", "/dev/null")
            git("-c", "user.name=Probe", "-c", "user.email=probe@example.invalid",
                "commit", "--allow-empty", "--no-gpg-sign", "-m", "root")
            (root / ".git" / "tmp").mkdir()
            script = """
uname() { echo aarch64; }
ls() { echo lo; }
grep() { return "$status"; }
"""
            script += CHECK.replace("= /app", '= "$PWD"').replace("/tmp/", ".git/tmp/")
            for status in (1, 0, 2, 139):
                with self.subTest(status=status):
                    run = subprocess.run(["bash", "-c", f"status={status}\n" + script,
                                          "fixture", git("rev-parse", "HEAD"), "disabled"],
                                         cwd=root, capture_output=True, text=True)
                    self.assertEqual(run.returncode == 0, status == 1, run.stderr)

    def test_image_metadata(self):
        base = {"RootFS": {"Layers": ["base"]}}
        image = dict(Id="id", Os="linux", Architecture="arm64", RootFS={"Layers": ["base", "app"]},
                     Config={"WorkingDir": "/app"})
        verify_image("id", base, image)
        for change in (dict(Id="other"), dict(Architecture="amd64"), dict(Os="other"),
                       dict(RootFS={"Layers": ["other", "app"]}), dict(Config={"WorkingDir": "/"}),
                       dict(Config={"WorkingDir": "/app", "Volumes": {"/tmp": {}}})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_image("id", base, dict(image, **change))
