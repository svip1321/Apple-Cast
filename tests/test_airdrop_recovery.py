from pathlib import Path
from threading import Event, Thread
from unittest.mock import Mock, patch
import tempfile
import time
import unittest

from apple_cast import airdrop as a


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.drop = a.Drop(self.root, self.root, "test", destination=self.root)

    def online(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        self.assertTrue(d.look(True))
        d.commands.get_nowait()
        d.event(dict(event="peer", id="p", name="Phone", targetId="airdrop:phone"))
        return d

    def test_late_progress_cannot_pin_search_after_rebind(self):
        d = self.online()
        d.event(dict(event="incoming", id="r1", done=1, total=10))
        d.event(dict(event="link", up=False))
        d.event(dict(event="incoming", id="r2", done=2, total=10))
        d.event(dict(event="receiving", on=True))
        d.event(dict(event="incoming", id="r1", done=3, total=10))
        d._maintain_search(time.monotonic())
        self.assertEqual(d.dashboard()["tasks"], [])
        self.assertTrue(d.dashboard()["looking"])
        d.event(dict(event="asked", id="r3", files=[dict(name="new")]))
        self.assertEqual(d.snapshot()[1]["filename"], "new")

    def test_capacity_terminal_cleanup(self):
        d = self.online()
        for i in range(9):
            d.event(dict(event="asked", id=str(i), files=[dict(name="test")],
                         address="fe80::1", sender="phone", model="model"))
            self.assertTrue(d.answer(d.snapshot()[1]["token"], True, True))
            d.commands.get_nowait()
            d.event(dict(event="incoming", id=str(i)))
        for i in reversed(range(9)):
            d.event(dict(event="lost", id=str(i)))
        self.assertFalse(d.transfers.approved)
        self.assertFalse(d._discovery_busy())
        self.assertFalse(d.offer_deadlines)

    def test_service_teardown_rejects_sends_and_answers(self):
        d = self.online()
        d.event(dict(event="asked", id="r", files=[]))
        token = d.snapshot()[1]["token"]
        def fail(radio):
            radio.manage_service = True
            raise BrokenPipeError()
        def shutdown(start):
            self.assertFalse(start)
            self.assertFalse(d.send_files("airdrop:phone", ["unused"]))
            self.assertFalse(d.answer(token, True))
            self.assertFalse(d.dashboard()["peers"])
            d.stop()
        with patch.object(d, "_session", fail), patch.object(a, "control_service", shutdown):
            d.run()
        self.assertTrue(d.finished.is_set())

    def test_child_teardown_clears_state_before_wait(self):
        d = self.online()
        d.folder.mkdir(parents=True)
        install = self.root / "Apple Cast AirDrop"
        install.mkdir()
        for folder in (d.folder, install):
            (folder / "nekodrop-engine.exe").touch()
        def check_closing(*args, **kwargs):
            self.assertFalse(d.send_files("airdrop:phone", ["unused"]))
            self.assertNotEqual(d.state, "listening")
        child = Mock()
        child.poll.return_value = None
        child.wait.side_effect = check_closing
        with patch.dict(a.os.environ, {"ProgramFiles": str(self.root)}), \
             patch.object(a, "probe", return_value="ready:card"), \
             patch.object(a, "_spawn", return_value=child), \
             patch.object(a, "ReceiverJob"), patch.object(a, "_send"), \
             patch.object(d, "_listen", side_effect=BrokenPipeError()):
            with self.assertRaises(BrokenPipeError):
                d._session(Mock())
        child.wait.assert_called()

    def test_end_of_transfer_does_not_accept_late_progress(self):
        d = self.online()
        d.event(dict(event="incoming", id="r"))
        d.event(dict(event="stored", id="r", names=["received.txt"]))
        d.event(dict(event="incoming", id="r", done=1))
        self.assertFalse(d._discovery_busy())
        self.assertEqual(d.snapshot()[2]["filename"], "received.txt")

    def test_folder_change_unblocks_at_engine_exit(self):
        d = self.online()
        result = []
        worker = Thread(target=lambda: result.append(d.set_folder(self.root / "other")))
        worker.start()
        self.assertEqual(d.commands.get(timeout=1)["do"], "set")
        d._end_session()
        worker.join(1)
        self.assertFalse(worker.is_alive())
        self.assertEqual(result, [False])
        self.assertEqual(d.destination, self.root)
        self.assertFalse(d.cancel.is_set())

    def test_adapter_reappearing_only_on_managed_recovery(self):
        d = self.drop
        d.folder.mkdir(parents=True)
        install = self.root / "Apple Cast AirDrop"
        install.mkdir()
        for folder in (d.folder, install):
            (folder / "nekodrop-engine.exe").touch()
        for recovering, states in ((False, ["blocked"]), (True, ["wifi"]),
                                   (True, ["blocked", "blocked", "ready:card"])):
            with self.subTest(recovering=recovering, states=states):
                d._recovering = recovering
                radio = Mock()
                radio.start.return_value = False
                with patch.dict(a.os.environ, {"ProgramFiles": str(self.root)}), \
                     patch.object(a, "probe", side_effect=states) as probe, \
                     patch.object(d.cancel, "wait", return_value=False):
                    d._session(radio)
                self.assertEqual(probe.call_count, len(states))
                self.assertEqual(radio.start.call_count, int(states[-1].startswith("ready:")))

    def test_rebind_while_cancelled_does_not_repeat_probe(self):
        d = self.drop
        d._recovering = True
        d.folder.mkdir(parents=True)
        install = self.root / "Apple Cast AirDrop"
        install.mkdir()
        for folder in (d.folder, install):
            (folder / "nekodrop-engine.exe").touch()
        radio = Mock()
        with patch.dict(a.os.environ, {"ProgramFiles": str(self.root)}), \
             patch.object(a, "probe", return_value="blocked") as probe, \
             patch.object(d.cancel, "wait", return_value=True):
            d._session(radio)
        probe.assert_called_once()
        radio.start.assert_not_called()

    def test_reserve_drop_while_receiver_busy(self):
        from apple_cast.receiver import Receiver
        receiver = Receiver(self.root)
        reserved = Event()
        def reserve():
            receiver._begin_drop_selection()
            reserved.set()
        with receiver._lock:
            worker = Thread(target=reserve)
            worker.start()
            self.assertTrue(reserved.wait(1))
        worker.join(1)

    def test_missing_destination_waits_without_starting_service(self):
        d = self.drop
        d.destination = self.root / "removed"
        install = self.root / "Apple Cast AirDrop"
        for folder in (d.folder, install):
            folder.mkdir(parents=True)
            (folder / "nekodrop-engine.exe").touch()
        with patch.dict(a.os.environ, {"ProgramFiles": str(self.root)}), \
             patch.object(a, "probe", return_value="wifi") as probe, \
             patch.object(a, "control_service") as control:
            worker = Thread(target=d.run, daemon=True)
            worker.start()
            try:
                deadline = time.monotonic() + 2
                while d.state != "folder" and time.monotonic() < deadline:
                    time.sleep(.005)
                self.assertEqual(d.state, "folder")
                probe.assert_not_called()
                control.assert_not_called()
                self.assertTrue(d.set_folder(self.root))
                self.assertTrue(d.finished.wait(2))
                probe.assert_called_once()
                self.assertEqual(d.state, "wifi")
                self.assertEqual(d.destination, self.root)
                control.assert_not_called()
            finally:
                d.stop()
                worker.join(2)

    def test_stop_wakes_folder_wait(self):
        d = self.drop
        d.destination = self.root / "removed"
        install = self.root / "Apple Cast AirDrop"
        for folder in (d.folder, install):
            folder.mkdir(parents=True)
            (folder / "nekodrop-engine.exe").touch()
        with patch.dict(a.os.environ, {"ProgramFiles": str(self.root)}), \
             patch.object(a, "probe") as probe, patch.object(a, "control_service") as control:
            worker = Thread(target=d.run, daemon=True)
            worker.start()
            deadline = time.monotonic() + 2
            while d.state != "folder" and time.monotonic() < deadline:
                time.sleep(.005)
            d.stop()
            worker.join(1)
            self.assertFalse(worker.is_alive())
            probe.assert_not_called()
            control.assert_not_called()

    def test_engine_name_compatibility(self):
        d = a.Drop(self.root, self.root, "Office: 1/2*?", destination=self.root)
        self.assertEqual(d.name, "Office- 1-2--")
        self.assertEqual(a.Drop(self.root, self.root, "电脑 1").name, "电脑 1")

    def test_folder_ack_uses_windows_path_semantics(self):
        d = self.online()
        dest = self.root / "Example"
        ack = Event()
        d.setting = (dest, ack)
        d.event(dict(event="settings", refused={}, folder=str(self.root / "EXAMPLE")))
        self.assertTrue(ack.is_set())
        self.assertEqual(d.destination, dest)
        d.setting = (self.root, Event())
        d.event(dict(event="settings", refused={}, folder=str(self.root / "other")))
        self.assertEqual(d.destination, dest)

    def test_user_commands_do_not_cancel_listener_on_full_queue(self):
        d = self.online()
        while not d.commands.full():
            d.send(dict(do="look", on=True))
        self.assertFalse(d.send_files("airdrop:phone", ["file"]))
        self.assertFalse(d.set_folder(self.root))
        d.event(dict(event="asked", id="r1", files=[dict(name="photo")]))
        token = d.snapshot()[1]["token"]
        self.assertFalse(d.answer(token, True))
        self.assertFalse(d.cancel.is_set())
        self.assertEqual(d.snapshot()[1]["token"], token)
        d.commands.get_nowait()
        self.assertTrue(d.answer(token, True))
        self.assertIsNone(d.snapshot()[1])
