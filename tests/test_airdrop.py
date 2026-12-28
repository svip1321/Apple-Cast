"""Offline AirDrop failure isolation tests. No wireless device or service required."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch, Mock

from apple_cast import airdrop as a
from apple_cast.receiver import Receiver


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.drop = a.Drop(self.root, self.root, "Test")
        self.receiver = Receiver(self.root)
        self.receiver._drop = self.drop

    def test_only_successfully_stored_sender_is_remembered(self):
        d = self.drop
        offer = dict(event="asked", address="fe80::a", sender="手机", model="iPhone",
                     files=[dict(name="file.jpg")])
        d.event(dict(offer, id="a"))
        self.assertTrue(d.snapshot()[1]["rememberable"])
        self.assertTrue(self.receiver.remember_airdrop(d.snapshot()[1]["token"]))
        d.commands.get_nowait()
        self.assertFalse(d.dashboard()["trusted"])
        d.event(dict(event="lost", id="a"))
        self.assertFalse(d.dashboard()["trusted"])
        d.event(dict(offer, id="b"))
        self.receiver.remember_airdrop(d.snapshot()[1]["token"])
        d.commands.get_nowait()
        d.event(dict(event="stored", id="b", names=["file.jpg"]))
        self.assertEqual(d.dashboard()["trusted"], "手机")
        d.event(dict(offer, id="c"))
        self.assertIsNone(d.snapshot()[1])
        self.assertEqual(d.commands.get_nowait(), dict(do="answer", id="c", accept=True))
        for diff in [dict(address="fe80::b"), dict(model="other"), dict(sender="other"),
                     dict(links=1), dict(address="::1"), dict(address=None), dict(files=[])]:
            d.event(dict(offer, id="x", **diff))
            self.assertTrue(d.answer(d.snapshot()[1]["token"], False))
            self.assertFalse(d.commands.get_nowait()["accept"])
        d.event(dict(event="link", up=False))
        self.assertFalse(d.dashboard()["trusted"])
        d.event(dict(event="receiving", on=True))
        d.event(dict(offer, id="d"))
        self.assertIsNotNone(d.snapshot()[1])

    def test_revoke_pending_trust_and_send_only_selected_files(self):
        d, r = self.drop, self.receiver
        d.event(dict(event="receiving", on=True))
        d.event(dict(event="asked", id="a", address="fe80::e", sender="A",
                     model="iPhone", files=[dict(name="file")]))
        r.remember_airdrop(d.snapshot()[1]["token"])
        r.forget_airdrop()
        d.event(dict(event="stored", id="a", names=["file"]))
        self.assertFalse(d.dashboard()["trusted"])
        r._state = "running"
        f = self.root / "测试.txt"
        f.write_bytes(b"123")
        self.assertIsNone(r._stage_files([self.root]))
        self.assertIsNone(r._stage_files([f] * 101))
        token = r._stage_files([f])["token"]
        target = "airdrop:xy"
        self.assertTrue(r.look_airdrop(True))
        d.event(dict(event="peer", id="ep", targetId=target, name="Phone", model="iPhone"))
        self.assertFalse(r.send_airdrop("unknown", token))
        self.assertFalse(r.send_airdrop(target, "unknown"))
        self.assertTrue(r.send_airdrop(target, token))
        self.assertFalse(r.send_airdrop(target, token))
        key = d.dashboard()["tasks"][0]["id"]
        d.event(dict(event="send", id=key, done=1, total=3, state="sending"))
        self.assertEqual(d.dashboard()["tasks"][0]["progress"], 33)
        d.event(dict(event="send", id=key, done=3, total=3, state="finishing"))
        self.assertEqual(d.dashboard()["tasks"][0]["progress"], 99)
        d.event(dict(event="send", id=key, state="sent"))
        self.assertEqual(d.dashboard()["completed"]["progress"], 100)
        self.assertFalse(d.dashboard()["tasks"])
        d.event(dict(event="peer_gone", id="ep"))
        self.assertFalse(d.dashboard()["peers"])

    def test_folder_settings_and_defaults(self):
        from apple_cast.drop_transfers import Preferences
        with patch("apple_cast.drop_transfers.desktop", return_value=self.root):
            options = Preferences(self.root)
            self.assertEqual(options.folder, self.root)
            dest = self.root / "收件"
            dest.mkdir()
            options.save(dest)
            self.assertEqual(Preferences(self.root).folder, dest)
            with self.assertRaises(ValueError):
                options.save(self.root / "unknown")
            self.assertEqual(options.folder, dest)

    def test_discovery_distinguishes_bluetooth_from_peer_visibility(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        self.assertTrue(d.look(True))
        self.assertEqual(d.dashboard()["discovery"], "starting")
        d.event(dict(event="looking", on=True, beacon=False, waiting=True))
        self.assertEqual(d.dashboard()["discovery"], "waiting")
        d.event(dict(event="looking", on=True, beacon=False, waiting=False, why="radio error"))
        self.assertEqual(d.dashboard()["discovery"], "unavailable")
        d.event(dict(event="unwilling", count=1))
        self.assertEqual(d.dashboard()["discovery"], "unwilling")
        d.event(dict(event="unwilling", count=0))
        self.assertEqual(d.dashboard()["discovery"], "unavailable")
        # mDNS and /Discover can succeed independently of the local BLE beacon.
        d.event(dict(event="peer", id="p", targetId="airdrop:phone", name="iPhone"))
        self.assertEqual(d.dashboard()["discovery"], "found")
        d.event(dict(event="looking", on=True, beacon=True))
        self.assertEqual(d.dashboard()["discovery"], "found")
        d.event(dict(event="peer_gone", id="p"))
        self.assertEqual(d.dashboard()["discovery"], "ready")
        d.transfers.search_since -= 11
        self.assertEqual(d.dashboard()["discovery"], "empty")
        self.assertTrue(d.look(False))
        self.assertFalse(d.dashboard()["panelOpen"])
        self.assertTrue(d.dashboard()["looking"])
        d._maintain_search(time.monotonic() + 3600)
        self.assertTrue(d.dashboard()["looking"])
        self.assertEqual(d.dashboard()["discovery"], "empty")
        self.assertEqual(d.dashboard()["peers"], [])

    def test_incoming_connection_is_only_a_wake_hint(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        now = time.monotonic()
        tail = d._contact_hint(b"", b"x" * 65500 + b" INFO conne", now)
        self.assertLess(len(tail), 32)
        self.assertFalse(d.dashboard()["inboundContact"])
        d._contact_hint(tail, b"ction from [fe80::2]:51515", now)
        d._maintain_search(now)
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        self.assertTrue(d.dashboard()["inboundContact"])
        self.assertEqual(d.dashboard()["peers"], [])
        self.assertFalse(d.send_files("fe80::2", ["test"]))
        self.assertTrue(d.commands.empty())
        d.event(dict(event="link", up=False))
        self.assertFalse(d.dashboard()["inboundContact"])

    def test_continuous_discovery_while_closed(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        now = time.monotonic()
        d._maintain_search(now)
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        for i in range(100):
            d._maintain_search(now + i * 3600)
            d.event(dict(event="peer", id="p", name="Phone", targetId="airdrop:p"))
            self.assertEqual(len(d.dashboard()["peers"]), 1)
            d.event(dict(event="peer_gone", id="p"))
            self.assertFalse(d.dashboard()["peers"])
        self.assertTrue(d.commands.empty())
        d.event(dict(event="link", up=False))
        self.assertFalse(d.dashboard()["looking"])
        d.event(dict(event="receiving", on=True))
        d._maintain_search(time.monotonic())
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))

    def test_reverse_discovery_and_radio_recovery(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        d._maintain_search(time.monotonic())
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        self.assertFalse(d.dashboard()["panelOpen"])
        d.event(dict(event="looking", on=True, beacon=False,
                     why="status BluetoothLEAdvertisementPublisherStatus(5) (error BluetoothError(1)) after 3 tries"))
        self.assertEqual(d.dashboard()["discovery"], "radio_unavailable")
        self.assertEqual(d.dashboard()["radioError"], 1)
        # An advertised peer wins even if no BLE beacon could be published.
        d.event(dict(event="peer", id="ep", name="Phone", targetId="airdrop:phone"))
        self.assertEqual(d.dashboard()["discovery"], "found")
        self.assertTrue(d.look(True))
        self.assertTrue(d.look(False))
        self.assertEqual(len(d.dashboard()["peers"]), 1)
        self.assertTrue(d.commands.empty())
        d.event(dict(event="looking", on=True, beacon=True))
        self.assertIsNone(d.dashboard()["radioError"])
        self.assertTrue(d.send_files("airdrop:phone", ["chosen.txt"]))
        key = d.commands.get_nowait()["id"]
        d._maintain_search(time.monotonic())
        self.assertTrue(d.dashboard()["looking"])
        d.event(dict(event="send", id=key, state="failed", reason="unconfirmed"))
        self.assertEqual(d.dashboard()["completed"]["reason"], "unconfirmed")
        d._maintain_search(time.monotonic() + 3600)
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        self.assertFalse(d.send_files("airdrop:phone", ["chosen.txt"]))
        self.assertEqual(d.state, "listening")
        d.event(dict(event="stored", id="r1", names=["upload.bin"]))
        d._maintain_search(time.monotonic())
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        self.assertEqual(d.dashboard()["peers"], [])
        d.event(dict(event="link", up=False))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        d._maintain_search(time.monotonic())
        self.assertTrue(d.commands.empty())

    def begin_send(self):
        d = self.drop
        if d.state != "listening":
            d.event(dict(event="receiving", on=True))
            self.assertTrue(d.look(True))
            self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        d.event(dict(event="peer", id="p", name="Phone", targetId="airdrop:phone"))
        self.assertTrue(d.send_files("airdrop:phone", ["sample.txt"]))
        return d.commands.get_nowait()["id"]

    def assert_rescan(self):
        d = self.drop
        d._maintain_search(time.monotonic())
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        d.event(dict(event="peer", id="p", targetId="airdrop:stale", name="old"))
        self.assertFalse(d.dashboard()["peers"])
        d.event(dict(event="looking", on=False))
        d.event(dict(event="looking", on=True, beacon=True))
        d._maintain_search(time.monotonic())
        self.assertTrue(d.commands.empty())
        self.assertFalse(d.cancel.is_set())
        self.assertEqual(d.state, "listening")

    def test_repeated_declines_late_events_and_same_target(self):
        d = self.drop
        prev = ""
        for i in range(1000):
            if i == 0:
                key = self.begin_send()
            else:
                self.assertTrue(d.send_files("airdrop:phone", ["new.txt"]))
                key = d.commands.get_nowait()["id"]
            self.assertNotEqual(key, prev)
            self.assertFalse(self.receiver.cancel_airdrop_send(prev))
            d.event(dict(event="send", id=prev, state="cancelled"))
            self.assertEqual(d.dashboard()["tasks"][0]["id"], key)
            d.event(dict(event="send", id=key, state="declined" if i % 2 else "refused"))
            self.assertFalse(d.dashboard()["tasks"])
            d._maintain_search(time.monotonic())
            self.assertTrue(d.commands.empty())
            self.assertEqual(d.dashboard()["peers"][0]["target"], "airdrop:phone")
            self.assertFalse(d.transfers.needs_rescan)
            prev = key

    def test_cancel_exact_outgoing_and_defer_rescan_during_inbound(self):
        r, d = self.receiver, self.drop
        key = self.begin_send()
        d.event(dict(event="incoming", id="inbound", done=1, total=3))
        self.assertFalse(r.cancel_airdrop_send("inbound"))
        self.assertTrue(r.cancel_airdrop_send(key))
        self.assertTrue(r.cancel_airdrop_send(key))
        self.assertEqual(d.commands.get_nowait(), dict(do="cancel", id=key))
        d.event(dict(event="send", id=key, state="cancelled"))
        d._maintain_search(time.monotonic())
        self.assertEqual(d.dashboard()["completed"]["state"], "cancelled")
        self.assertTrue(d.commands.empty())
        self.assertEqual(d.dashboard()["tasks"][0]["id"], "inbound")
        d.event(dict(event="stored", id="inbound", names=["other.txt"]))
        self.assert_rescan()
        self.assertEqual(d.snapshot()[2]["filename"], "other.txt")

    def test_expired_offer_and_missing_cancel_reply(self):
        d = self.drop
        key = self.begin_send()
        self.assertEqual(d.dashboard()["tasks"][0]["state"], "connecting")
        d.event(dict(event="send", id=key, state="asking", phase="connect"))
        self.assertEqual(d.dashboard()["tasks"][0]["state"], "waiting")
        d.event(dict(event="peer_gone", id="p"))
        d._maintain_search(d.transfers._deadline + .1)
        self.assertEqual(d.commands.get_nowait(), dict(do="cancel", id=key))
        self.assertEqual(d.dashboard()["tasks"][0]["state"], "cancelling")
        d._maintain_search(d.transfers._deadline + .1)
        self.assertFalse(d.dashboard()["tasks"])
        self.assertEqual(d.dashboard()["completed"]["reason"], "unconfirmed")
        self.assert_rescan()
        new_key = self.begin_send()
        d.event(dict(event="send", id=key, state="sent"))
        self.assertEqual(d.dashboard()["tasks"][0]["id"], new_key)
        d._maintain_search(d.transfers._deadline + .1)
        self.assertEqual(d.commands.get_nowait(), dict(do="cancel", id=new_key))
        d.event(dict(event="send", id=new_key, state="cancelled"))
        self.assertEqual(d.dashboard()["completed"]["reason"], "no_answer")
        self.assert_rescan()

    def test_progress_uses_bytes_and_receipt_has_separate_deadline(self):
        d = self.drop
        key = self.begin_send()
        with patch("apple_cast.drop_transfers.monotonic", return_value=1000):
            d.event(dict(event="send", id=key, state="sending", done=0, total=10**9))
        self.assertEqual(d.dashboard()["tasks"][0]["state"], "sending")
        for i in range(1, 10):
            now = 1000 + 30*i
            with patch("apple_cast.drop_transfers.monotonic", return_value=now):
                d._maintain_search(now)
                d.event(dict(event="send", id=key, state="sending", done=i, total=10**9))
            self.assertTrue(d.commands.empty())
        before = d.transfers._deadline
        d.event(dict(event="send", id=key, state="sending", done=9, total=10**9))
        self.assertEqual(d.transfers._deadline, before)
        d.event(dict(event="send", id=key, state="finishing", done=10**9, total=10**9))
        self.assertGreater(d.transfers._deadline, time.monotonic()+120)
        d._maintain_search(d.transfers._deadline + .1)
        self.assertEqual(d.commands.get_nowait(), dict(do="cancel", id=key))
        d.event(dict(event="send", id=key, state="sent", confirmed=True))
        self.assertEqual(d.dashboard()["completed"]["state"], "sent")
        self.assertFalse(d.transfers.needs_rescan)

    def test_cancel_queue_pressure_and_link_loss(self):
        d = self.drop
        key = self.begin_send()
        while not d.commands.full():
            d.commands.put_nowait(dict(do="look", on=True))
        d._maintain_search(d.transfers._deadline + 1)
        self.assertFalse(d.cancel.is_set())
        while not d.commands.empty():
            d.commands.get_nowait()
        d._maintain_search(d.transfers._deadline + 1)
        self.assertEqual(d.commands.get_nowait(), dict(do="cancel", id=key))
        d.event(dict(event="link", up=False))
        self.assertFalse(d.dashboard()["tasks"])
        self.assertFalse(d.cancel_send(key))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        d._maintain_search(time.monotonic()+500)
        self.assertTrue(d.commands.empty())

    def test_refresh_does_not_interrupt_healthy_empty_search(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        d.look(True)
        d.commands.get_nowait()
        d.event(dict(event="looking", on=True, beacon=True))
        d.refresh_after = 0
        self.assertTrue(d.refresh_search())
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        self.assertTrue(d.commands.empty())

    def test_discovery_refresh_is_bounded_and_preserves_receiver(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        self.assertTrue(d.look(True))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        d.transfers.search_since -= 23
        self.assertEqual(d.dashboard()["discovery"], "unconfirmed")
        d.refresh_after = 0
        self.assertTrue(self.receiver.refresh_airdrop())
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        d.event(dict(event="looking", on=False))
        self.assertEqual(d.dashboard()["discovery"], "starting")
        for _ in range(100):
            self.assertFalse(self.receiver.refresh_airdrop())
        self.assertTrue(d.commands.empty())
        d.refresh_after = 0
        d.event(dict(event="peer", id="p", targetId="airdrop:one", name="Phone"))
        self.assertTrue(d.refresh_search())
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        self.assertEqual(d.dashboard()["peers"][0]["name"], "Phone")
        d.refresh_after = 0
        d.event(dict(event="asked", id="r", files=[{"name":"a.txt"}]))
        self.assertFalse(d.refresh_search())
        self.assertTrue(d.answer(d.snapshot()[1]["token"], True))
        self.assertFalse(d.refresh_search())
        d.event(dict(event="incoming", id="r", done=1, total=4))
        self.assertFalse(d.refresh_search())
        self.assertFalse(d.cancel.is_set())
        self.assertEqual(d.snapshot()[0], "listening")
        self.assertEqual(d.dashboard()["tasks"][0]["progress"], 25)

    def test_link_rebind_does_not_leave_engine_search_running(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        d.look(True)
        d.commands.get_nowait()
        d.event(dict(event="receiving", on=False))
        d.event(dict(event="link", up=False))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        self.assertTrue(d.commands.empty())
        self.assertFalse(d.dashboard()["looking"])
        d.event(dict(event="receiving", on=True))
        self.assertTrue(d.look(True))
        d.event(dict(event="looking", on=True, beacon=True))
        self.assertEqual(d.dashboard()["discovery"], "ready")

    def test_pressure(self):
        with patch.object(self.drop, "send", return_value=True) as send:
            for i in range(1000):
                self.drop.event(dict(event="asked", id=str(i), files=["file"]))
                token = self.drop.snapshot()[1]["token"]
                self.assertFalse(self.receiver.answer_airdrop("unknown", True))
                self.assertTrue(self.receiver.answer_airdrop(token, i % 2 == 0))
                self.assertFalse(self.receiver.answer_airdrop(token, True))
                self.assertEqual(send.call_args.args[0]["id"], str(i))

    def test_receipt_uses_final_names_without_changing_listener(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        d.event(dict(event="asked", id="r1", files=[{"name":"draft.txt"}]))
        self.assertEqual(d.snapshot()[1]["filename"], "draft.txt")
        d.event(dict(event="incoming", id="r1"))
        self.assertIsNone(self.receiver.status()["drop_receipt"])
        d.event(dict(event="stored", id="r1", names=["draft (2).txt", "image.png"]))
        receipt = self.receiver.status()["drop_receipt"]
        self.assertEqual(receipt["filename"], "draft (2).txt")
        self.assertEqual(receipt["count"], 2)
        self.assertEqual(d.snapshot()[0], "listening")
        self.receiver._stop_drop()
        self.assertEqual(receipt, self.receiver.status()["drop_receipt"])

    def test_open_only_fixed_inbox(self):
        self.receiver._drop_options.folder = self.root
        with patch("os.startfile") as shell:
            self.drop.event(dict(event="stored", id="r2", names=["other.exe"], folder="C:/"))
            self.assertTrue(self.receiver.open_airdrop_folder())
            folder = self.root
            self.assertTrue(folder.is_dir())
            shell.assert_called_once_with(str(folder), "explore")
            shell.side_effect = OSError("Access denied")
            self.assertFalse(self.receiver.open_airdrop_folder())

    def test_flood(self):
        for i in range(2000):
            self.drop.event(dict(event="asked", id=str(i), files=[]))
        self.assertTrue(self.drop.cancel.is_set())
        self.assertLessEqual(len(self.drop.pending), 4)
        self.assertLessEqual(self.drop.commands.qsize(), 16)

    def test_cancel_during_probe(self):
        started = threading.Event()
        def unresponsive(radio):
            started.set()
            self.drop.cancel.wait(3)
        with patch.object(self.drop, "_session", unresponsive):
            t = threading.Thread(target=self.drop.run)
            t.start()
            self.assertTrue(started.wait(1))
            self.receiver._stop_drop()
            t.join(1)
            self.assertFalse(t.is_alive())
            self.assertTrue(self.drop.finished.is_set())

    def test_radio_failure(self):
        with patch.object(a.Radio, "close", side_effect=OSError("control disconnected")):
            self.drop.run()
            self.assertTrue(self.drop.finished.is_set())
            self.assertTrue(a._SESSION.acquire(blocking=False))
            a._SESSION.release()

    def test_stalled_child_and_cast_isolation(self):
        code = "import time;time.sleep(60)"
        # A dummy process in a different job represents the independent caster.
        cast = subprocess.Popen([sys.executable, "-c", code], creationflags=subprocess.CREATE_NO_WINDOW)
        self.addCleanup(cast.wait, 3)
        self.addCleanup(cast.terminate)
        cast_job = a.ReceiverJob(cast)
        self.addCleanup(cast_job.close)
        self.receiver._running_settings = self.receiver._settings.copy()
        self.receiver._process = cast
        self.receiver._job = cast_job
        self.receiver._state = "running"
        child = a._spawn([sys.executable, "-c", code], self.root, subprocess.PIPE)
        job = a.ReceiverJob(child)
        self.addCleanup(a._release, child, job)
        self.assertTrue(job.attached)
        handle = child.stdin.fileno()
        begin = time.monotonic()
        with self.assertRaises(TimeoutError):
            a._send(handle, {"payload":"a" * 1048576})
        self.assertLess(time.monotonic()-begin, 2)
        begin = time.monotonic()
        self.drop.event(dict(event="asked", id="stuck", files=[]))
        token = self.receiver.status()["drop_offer"]["token"]
        self.assertTrue(self.receiver.answer_airdrop(token, True))
        self.receiver._stop_drop()
        self.assertLess(time.monotonic()-begin, .5)
        job.close()
        child.wait(2)
        self.assertEqual(self.receiver.status()["state"], "running")
        self.assertIsNone(cast.poll())

    def test_partial_utf8(self):
        wire = json.dumps({"event":"asked","sender":"手机"},ensure_ascii=False).encode()+b"\n"
        reader = a.Messages()
        with patch.object(a, "_read", side_effect=[wire[:-4],wire[-4:]]):
            self.assertEqual(list(reader.poll(None)), [])
            self.assertEqual(next(reader.poll(None))["sender"], "手机")

    def test_excess_data(self):
        reader = a.Messages()
        with patch.object(a, "_read", return_value=b"x" * 65536):
            with self.assertRaises(ValueError):
                for _ in range(5):
                    list(reader.poll(None))

    def test_rapid_restarts(self):
        r = self.receiver
        r._data.mkdir(exist_ok=True)
        workers = []
        def artificial_probe(drop, radio):
            drop.cancel.wait(5)
        with patch.object(a.Drop, "_session", artificial_probe):
            for _ in range(100):
                r._state = "starting"
                r._running_settings = dict(r._settings, native_airdrop=True)
                r._job = Mock()
                p = r._process = Mock()
                p.wait.return_value = 0
                p.stdout = io.StringIO("Apple Cast: discovery registered\n" +
                    "Apple Cast video: 996 x 2160 pixels\n" * 10 +
                    "Apple Cast: stopping reception\n")
                original_stop = r._stop_drop
                with patch.object(r, "_stop_drop") as end:
                    def finish():
                        workers.append(r._drop)
                        original_stop()
                    end.side_effect = finish
                    r._monitor(p, True)
                self.assertIsNone(r._drop)
                self.assertEqual(r._state, "idle")
                self.assertTrue(r._settings.get("native_airdrop") is False)
        self.assertTrue(all(d is not None and d.finished.wait(2) for d in workers))
        self.assertEqual(len(workers), 100)

    def test_duplex_loopback_with_real_engine(self):
        # Two real AirDrop sessions over ::1, with no service, driver or radio.
        exe = Path("runtime/airdrop/nekodrop-engine.exe").resolve()
        if not exe.is_file():
            self.skipTest("No local test engine")

        def wait(condition):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                result = condition()
                if result:
                    return result
                time.sleep(.03)
            self.fail("AirDrop loopback deadline exceeded")

        entries = []
        def launch(name, port, peer_port):
            path = self.root / name
            path.mkdir()
            receiver = Receiver(path)
            receiver._state = "running"
            d = receiver._drop = a.Drop(self.root, path, name, destination=path)
            radio = Mock()
            radio.messages.poll.return_value = ()
            child = a._spawn([str(exe), "airdrop", "--loopback", "--port", str(port),
                              "--peer", f"[::1]:{peer_port}", "--name", name,
                              "--outdir", str(path), "--keys", str(d.keys)], path, subprocess.PIPE)
            worker = threading.Thread(target=d._listen, args=(radio, child), daemon=True)
            entries.append((receiver, d, worker, child))
            worker.start()
            wait(lambda: d.snapshot()[0] == "listening")

        try:
            launch("A", 28776, 28777)
            launch("B", 28777, 28776)
            for r, d, _, _ in entries:
                other = next(b for _, b, _, _ in entries if b is not d)
                peer = wait(lambda: d.dashboard()["peers"])[0]
                self.assertEqual(peer["name"], other.name)
                self.assertTrue(d.look(True))
                f = d.destination / (d.name + "互传测试.bin")
                f.write_bytes(bytes(range(256)) * 257 + d.name.encode())
                for outcome in ("declined", "declined", "cancelled", "declined"):
                    token = r._stage_files([str(f)])["token"]
                    self.assertTrue(r.send_airdrop(peer["target"], token))
                    key = d.dashboard()["tasks"][0]["id"]
                    offer = wait(lambda: other.snapshot()[1])
                    if outcome == "cancelled":
                        self.assertTrue(r.cancel_airdrop_send(key))
                    else:
                        self.assertTrue(other.answer(offer["token"], False))
                    wait(lambda: d.dashboard()["completed"] and d.dashboard()["completed"]["id"] == key)
                    self.assertEqual(d.dashboard()["completed"]["state"], outcome)
                    if other.snapshot()[1]:
                        other.answer(offer["token"], False)
                    self.assertFalse((other.destination / f.name).exists())
                    peer = wait(lambda: d.dashboard()["peers"])[0]
                    self.assertEqual(peer["name"], other.name)
                    self.assertTrue(all(w.is_alive() and p.poll() is None for _, _, w, p in entries))
                token = r._stage_files([str(f)])["token"]
                self.assertTrue(r.send_airdrop(peer["target"], token))
                self.assertTrue(d.look(False))
                offer = wait(lambda: other.snapshot()[1])
                self.assertEqual(offer["sender"], d.name)
                wait(lambda: other.dashboard()["inboundContact"])
                self.assertEqual(offer["filename"], f.name)
                self.assertTrue(other.answer(offer["token"], True))
                wait(lambda: d.dashboard()["completed"] and d.dashboard()["completed"]["state"] == "sent")
                wait(lambda: other.snapshot()[2])
                self.assertEqual((other.destination / f.name).read_bytes(), f.read_bytes())
                import struct, zlib
                def chunk(kind, payload):
                    return (struct.pack(">I", len(payload)) + kind + payload
                            + struct.pack(">I", zlib.crc32(kind + payload)))
                images = []
                for i in range(10):
                    image = d.destination / f"{d.name}-照片-{i}.png"
                    image.write_bytes(b"\x89PNG\r\n\x1a\n"
                        + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                        + chunk(b"IDAT", zlib.compress(bytes([0, i, 32, 255])))
                        + chunk(b"IEND", b""))
                    images.append(image)
                before = set(other.destination.iterdir())
                peer = wait(lambda: d.dashboard()["peers"])[0]
                token = r._stage_files(images)["token"]
                self.assertTrue(r.send_airdrop(peer["target"], token))
                offer = wait(lambda: other.snapshot()[1])
                self.assertEqual(offer["count"], 10)
                self.assertTrue(other.answer(offer["token"], True))
                wait(lambda: all((other.destination / p.name).is_file() for p in images))
                wait(lambda: d.dashboard()["completed"] and d.dashboard()["completed"]["state"] == "sent")
                self.assertEqual(set(other.destination.iterdir()) - before,
                                 {other.destination / p.name for p in images})
                for p in images:
                    self.assertEqual((other.destination / p.name).read_bytes(), p.read_bytes())
        finally:
            for _, d, _, _ in entries:
                d.stop()
            for _, _, worker, child in entries:
                worker.join(2)
                a._release(child, None)
                self.assertFalse(worker.is_alive())

    def test_loopback_restarts(self):
        exe = Path("runtime/airdrop/nekodrop-engine.exe").resolve()
        if not exe.is_file():
            self.skipTest("No local test engine")
        spawn = a._spawn
        def launch(args, cwd, stdin, *, env=None):
            self.assertIsNone(env)
            # Limit the test network to IPv6 localhost. Never contact a radio.
            self.assertEqual(args[2:4], ["--iface", "awdl0"])
            return spawn([str(exe), "airdrop", "--loopback", "--port", "28775", *args[4:]],
                         self.root, stdin)
        def connect(radio, cancel):
            radio.messages = Mock()
            radio.messages.poll.return_value = ()
            return True
        with patch.object(a.Radio, "start", connect), patch.object(a.Radio, "write"), \
             patch.object(a, "probe", return_value="ready"), patch.object(Path, "home", return_value=self.root), \
             patch.object(a, "_spawn", side_effect=launch), patch.dict(a.os.environ, {"ProgramFiles": str(self.root)}):
            target = self.root / "Apple Cast AirDrop"
            target.mkdir()
            (target / exe.name).touch()
            for _ in range(10):
                d = a.Drop(Path.cwd(), self.root, "Loopback", destination=self.root)
                t = threading.Thread(target=d.run, daemon=True)
                t.start()
                try:
                    deadline = time.monotonic()+4
                    while d.snapshot()[0]=="waiting" and time.monotonic()<deadline:
                        time.sleep(.03)
                    self.assertEqual(d.snapshot()[0], "listening")
                finally:
                    d.stop()
                    t.join(2)
                self.assertFalse(t.is_alive())
                self.assertTrue(d.finished.is_set())

    def test_managed_service_stop_and_restart(self):
        calls = []
        def session(drop, radio):
            radio.manage_service = True
            a.control_service(True)
            drop.stop()
        with patch.object(a, "control_service", side_effect=calls.append), patch.object(a.Drop, "_session", session):
            for _ in range(10):
                d = a.Drop(self.root, self.root, "test")
                d.run()
                self.assertTrue(d.finished.is_set())
        self.assertEqual(calls, [True, False] * 10)

    def test_empty_renewal_and_stalled_beacon(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        d.look(True)
        d.commands.get_nowait()
        d.event(dict(event="looking", on=True, beacon=True))
        now = time.monotonic() + 10
        for _ in range(100):
            d._maintain_search(now)
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        self.assertTrue(d.commands.empty())
        d.event(dict(event="looking", on=True, beacon=False))
        d._maintain_search(now+12)
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
        self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
        d.event(dict(event="asked", id="r", files=[{"name":"test"}]))
        d._maintain_search(now+60)
        self.assertTrue(d.commands.empty())

    def test_broken_session_retry(self):
        d = self.drop
        calls = []
        def session(radio):
            radio.manage_service = True
            calls.append(1)
            if len(calls) == 1:
                d.send(dict(do="send"))
                raise BrokenPipeError()
            self.assertTrue(d.commands.empty())
            d.stop()
        with patch.object(d, "_session", session), patch.object(a, "control_service") as control, \
             patch.object(a.Radio, "close", side_effect=[BrokenPipeError(), None]):
            d.run()
        self.assertEqual(len(calls), 2)
        self.assertEqual(control.call_count, 2)

    def test_rebind_discards_stale_requests_under_pressure(self):
        d = self.drop
        for _ in range(100):
            d.event(dict(event="receiving", on=True))
            d._maintain_search(time.monotonic())
            d.send(dict(do="set", folder="saved"))
            while not d.commands.full():
                d.send(dict(do="send", id="old"))
            d.event(dict(event="link", up=False))
            d.event(dict(event="receiving", on=False))
            self.assertFalse(d.cancel.is_set())
            self.assertEqual(d.commands.get_nowait(), dict(do="set", folder="saved"))
            self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
            self.assertTrue(d.commands.empty())

    def test_stop_drop_only_on_receiver_shutdown(self):
        r, d = self.receiver, self.drop
        process = r._process = Mock()
        process.stdout = io.StringIO("Connection closed on socket 21\nApple Cast: stopping reception\n")
        r._state = "running"
        r._job = Mock()
        process.wait.side_effect = lambda: 0 if d.cancel.is_set() else self.fail("late stop")
        with patch.object(r, "_arm_stop_timeout") as timer:
            r._monitor(process, True)
        timer.assert_called_once_with(process)
        self.assertIsNone(r._drop)
        self.assertEqual(r._state, "idle")

    def test_ble_recovery_with_unwilling_or_visible_peer(self):
        for visible in (False, True):
            d = a.Drop(self.root, self.root, "test")
            d.event(dict(event="receiving", on=True))
            d.look(True)
            d.commands.get_nowait()
            d.event(dict(event="looking", on=True, beacon=False, why="BluetoothError(1)"))
            d.event(dict(event="unwilling", count=1))
            if visible:
                d.event(dict(event="peer", id="x", targetId="airdrop:x", name="phone"))
            now = time.monotonic() + 10
            d._maintain_search(now)
            if not visible:
                self.assertEqual(d.commands.get_nowait(), dict(do="look", on=False))
            self.assertEqual(d.commands.get_nowait(), dict(do="look", on=True))
            self.assertEqual(bool(d.transfers.peers), visible)
            d._maintain_search(now+1)
            self.assertTrue(d.commands.empty())

    def test_panel_open_under_backpressure(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        for _ in range(16):
            d.send(dict(do="look", on=True))
        self.assertFalse(d.look(True))
        self.assertFalse(d.cancel.is_set())
        while not d.commands.empty():
            d.commands.get_nowait()
        self.assertTrue(d.look(True))

    def test_busy_service_is_not_stopped(self):
        d = self.drop
        d.destination = self.root
        target = self.root / "Apple Cast AirDrop"
        for folder in (target, d.folder):
            folder.mkdir(parents=True)
            (folder / "nekodrop-engine.exe").touch()
        with patch.dict(a.os.environ, {"ProgramFiles": str(self.root)}), \
             patch.object(a, "probe", return_value="ready:card"), \
             patch.object(a.Radio, "start", return_value=False) as start, \
             patch.object(a, "control_service") as control:
            d.run()
        start.assert_called_once()
        control.assert_not_called()
        self.assertEqual(d.state, "blocked")

    def test_abandoned_inbound_handshakes(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        d.look(True)
        d.commands.get_nowait()
        for n in range(100):
            key = str(n)
            offer = dict(event="asked", id=key, files=[dict(name="file")])
            d.event(offer)
            token = d.snapshot()[1]["token"]
            if n % 2:
                self.assertTrue(d.answer(token, True))
                d.commands.get_nowait()
                d.event(dict(event="answered", id=key, how="accepted"))
                d.event(offer)
                self.assertIsNone(d.snapshot()[1])
            d._maintain_search(d.offer_deadlines[key] + 1)
            if not n % 2:
                self.assertEqual(d.commands.get_nowait(), dict(do="answer", id=key, accept=False))
            self.assertFalse(d.answer(token, True))
            self.assertFalse(d._discovery_busy())
            self.assertFalse(d.offer_deadlines)
            self.assertFalse(d.cancel.is_set())

    def test_handshake_timeout_does_not_cancel_upload(self):
        d = self.drop
        d.event(dict(event="receiving", on=True))
        d.event(dict(event="asked", id="a", files=[dict(name="file")]))
        self.assertTrue(d.answer(d.snapshot()[1]["token"], True))
        d.event(dict(event="incoming", id="a", done=1, total=100))
        d._maintain_search(time.monotonic()+3600)
        self.assertFalse(d.offer_deadlines)
        self.assertEqual(d.dashboard()["tasks"][0]["id"], "a")
        d.event(dict(event="stored", id="a", names=["file"]))
        self.assertFalse(d._discovery_busy())

    def test_invalid_offer_does_not_break_next_request(self):
        d = self.drop
        for bad in (dict(files={1:2}), dict(links="bad")):
            d.event(dict(event="asked", id="bad", **bad))
            self.assertFalse(d.commands.get_nowait()["accept"])
        self.assertFalse(d._discovery_busy())
        d.event(dict(event="asked", id="good", files=[dict(name="next")]))
        self.assertEqual(d.snapshot()[1]["filename"], "next")

    def test_closed_sessions(self):
        for _ in range(100):
            drop = a.Drop(self.root, self.root, "Test")
            drop.stop()
            drop.run()
            self.assertTrue(drop.finished.is_set())

if __name__ == "__main__":
    unittest.main()


