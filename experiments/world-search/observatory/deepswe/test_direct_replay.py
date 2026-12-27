"""Replay reads complete private fixtures and never consumes a growing journal."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import direct_replay


class RecordingTest(unittest.TestCase):
    def test_incomplete_arm_stops_before_bridge_or_journal_read(self):
        with tempfile.TemporaryDirectory() as work, patch.object(direct_replay,"bridge") as launch:
            p = Path(work)
            (p/"events.jsonl").write_text('{"unfinished"')
            with self.assertRaisesRegex(ValueError,"No terminal result"):
                direct_replay.main(p,["."])
            launch.assert_not_called()

    def test_terminal_patch_and_proof_must_agree(self):
        with tempfile.TemporaryDirectory() as work:
            p = Path(work)
            (p/"result.json").write_text(json.dumps(dict(patch=sha256(b"ok").hexdigest())))
            (p/"model.patch").write_bytes(b"ok")
            row = dict(kind="verified",seconds=3)
            log = p/"events.jsonl"
            log.write_text(json.dumps(row)+"\n")
            self.assertEqual(direct_replay.completed(p),[row])
            (p/"model.patch").write_bytes(b"other")
            with self.assertRaisesRegex(ValueError,"mismatched patch"):
                direct_replay.completed(p)
            (p/"model.patch").write_bytes(b"ok")
            log.write_text(json.dumps(dict(row,kind="opening"))+"\n")
            with self.assertRaisesRegex(ValueError,"Missing proof event"):
                direct_replay.completed(p)
