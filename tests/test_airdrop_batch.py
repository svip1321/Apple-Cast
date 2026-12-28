"""Offline AirDrop batch selection and delayed validation regression tests."""
from pathlib import Path
from threading import Event, Thread
import unittest
from unittest.mock import Mock, patch

from apple_cast.receiver import Receiver


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.first = Path(__file__).resolve()
        self.second = self.first.with_name("test_airdrop.py")
        self.r = Receiver(self.first.parent)
        self.r._state = "running"
        self.r._drop = Mock()

    def test_rejected_replacement_revokes_previous_token(self):
        for bad in ([], [self.first.parent], [self.first] * 101,
                    [self.first, self.second.with_name("missing-file")], [None]):
            with self.subTest(count=len(bad)):
                old = self.r._stage_files([self.first])
                self.assertIsNone(self.r._stage_files(bad))
                self.assertFalse(self.r.send_airdrop("target", old["token"]))
        self.r._drop.send_files.assert_not_called()

    def test_older_worker_cannot_replace_newer_batch_or_revive_a_failure(self):
        for valid in (True, False):
            with self.subTest(valid=valid):
                earlier = self.r._begin_drop_selection()
                latest = self.r._begin_drop_selection()
                batch = self.r._stage_files([self.second] if valid else [], latest)
                self.assertIsNone(self.r._stage_files([self.first], earlier))
                if valid:
                    self.assertTrue(self.r.send_airdrop("target", batch["token"]))
                    self.r._drop.send_files.assert_called_once_with("target", [str(self.second)])
                else:
                    self.assertIsNone(self.r._drop_selection)

    def test_slow_validation_does_not_hold_lock_or_overwrite_files(self):
        r = self.r
        old = r._stage_files([self.first])
        started, resume = Event(), Event()
        third = self.first.parents[1] / "apple_cast" / "app.py"
        result = []
        original = Path.is_file

        def delayed(path):
            if path == self.first:
                started.set()
                resume.wait(3)
            return original(path)

        with patch.object(Path, "is_file", delayed):
            worker = Thread(target=lambda: result.append(r._stage_files([self.first])))
            worker.start()
            try:
                self.assertTrue(started.wait(2))
                self.assertFalse(r.send_airdrop("target", old["token"]))
                selected = r._stage_files([self.second, third])
            finally:
                resume.set()
                worker.join(3)
        self.assertEqual(result, [None])
        r.discard_airdrop_files(old["token"])
        self.assertTrue(r.send_airdrop("target", selected["token"]))
        r._drop.send_files.assert_called_once_with("target", [str(self.second), str(third)])
        self.assertFalse(r.send_airdrop("target", selected["token"]))
