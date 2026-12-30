"""Offline discovery and inbound recovery tests. No worker, network or real clock."""
import unittest
from pathlib import Path
from unittest.mock import patch

from apple_cast.airdrop import Drop


LOOK = {"do": "look", "on": True}


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        for module in ("airdrop", "drop_transfers"):
            clock = patch(f"apple_cast.{module}.monotonic", lambda: self.now)
            clock.start()
            self.addCleanup(clock.stop)
        root = Path("offline")
        self.drop = Drop(root, root, "test", destination=root)
        self.connect()

    def connect(self):
        self.drop.event(dict(event="receiving", on=True))
        self.tick(0)
        self.assertEqual(self.commands(), [LOOK])
        self.drop.event(dict(event="looking", on=True, beacon=True))

    def tick(self, seconds):
        self.now += seconds
        self.drop._maintain_search(self.now)

    def commands(self):
        queue = self.drop.commands
        return [queue.get_nowait() for _ in range(queue.qsize())]

    def peer(self, key):
        self.drop.event(dict(event="peer", id=key, name=key, targetId="airdrop:" + key))

    def contact(self):
        self.drop._contact_hint(b"", b" INFO connection from [fe80::1]:1234", self.now)

    def test_background_and_foreground_renewal(self):
        for _ in range(3):
            self.tick(5)
            self.assertEqual(self.commands(), [LOOK])
        # Opening just after a background renewal must shorten the next wait.
        self.now += 0.1
        self.assertTrue(self.drop.look(True))
        self.assertIn(self.commands(), ([], [LOOK]))
        for _ in range(10):
            self.tick(3)
            self.assertEqual(self.commands(), [LOOK])

    def test_contact_with_other_peer_is_prompt_bounded_and_not_a_target(self):
        self.peer("mac")
        previous = self.drop.dashboard()["peers"]
        self.now += 1
        for _ in range(100):
            self.contact()
            self.tick(0.005)
        self.assertEqual(self.commands(), [LOOK])
        self.assertEqual(self.drop.dashboard()["peers"], previous)
        self.assertFalse(self.drop.send_files("fe80::1", ["unused"]))
        self.assertFalse(self.drop.cancel.is_set())
        self.tick(2)
        self.assertEqual(self.commands(), [LOOK])
        self.peer("phone")
        self.tick(5)
        self.assertEqual(self.commands(), [])

    def test_real_peer_loss_prompts_recheck_even_with_another_peer(self):
        self.peer("mac")
        self.peer("phone")
        self.drop.event(dict(event="peer_gone", id="unknown"))
        self.tick(2)
        self.assertEqual(self.commands(), [])
        self.drop.event(dict(event="peer_gone", id="phone"))
        self.tick(2)
        self.assertEqual(self.commands(), [LOOK])
        self.assertEqual([p["target"] for p in self.drop.dashboard()["peers"]], ["airdrop:mac"])

    def test_split_logs_dont_replay_old_hints_or_busy_the_refresh_button(self):
        self.now += 2
        tail = self.drop._contact_hint(b"", b" INFO connection from [", self.now)
        self.tick(0)
        self.assertEqual(self.commands(), [LOOK])
        self.assertTrue(self.drop.dashboard()["canRefresh"])
        self.drop._contact_hint(tail, b"xx", self.now + 1)
        self.assertEqual(self.drop.contact_until, self.now + 20)
        tail = self.drop._contact_hint(b"", b"Bluetooth beacon re-p", self.now)
        self.drop._contact_hint(tail, b"ulsed (no_answer)", self.now)
        self.tick(1)
        self.contact()
        self.tick(13.9)
        self.assertEqual(self.commands(), [])
        self.tick(.2)
        self.assertEqual(self.commands(), [LOOK])

    def test_repeated_silent_receives_do_not_exhaust_capacity(self):
        d = self.drop
        for i in range(64):
            d.event(dict(event="incoming", id=str(i), done=1))
            self.tick(181)
            self.tick(4)
            self.assertEqual(self.commands(), [LOOK])
            self.assertFalse(d.dashboard()["tasks"])
        self.assertLessEqual(len(d.transfers.paused), 8)
        self.start_receive()
        d.event(dict(event="stored", id="r", names=["photo.jpg"]))
        self.assertEqual(d.snapshot()[2]["filename"], "photo.jpg")

    def test_link_down_discards_pending_wake_and_contact(self):
        self.peer("previous")
        self.contact()
        self.drop.event(dict(event="link", up=False))
        self.assertEqual(self.commands(), [dict(do="look", on=False)])
        self.connect()
        self.assertFalse(self.drop.dashboard()["inboundContact"])
        self.peer("new")
        self.tick(6)
        self.assertEqual(self.commands(), [])

    def test_no_renewals_while_sending_or_receiving(self):
        self.peer("phone")
        self.assertTrue(self.drop.send_files("airdrop:phone", ["unused"]))
        send, = self.commands()
        self.assertEqual(send["do"], "send")
        self.drop.event(dict(event="send", id=send["id"], state="sending", done=20))
        for outgoing in (True, False):
            if not outgoing:
                self.drop.event(dict(event="send", id=send["id"], state="sent"))
                self.drop.event(dict(event="incoming", id="r", done=1, total=10))
            self.contact()
            self.assertTrue(self.drop.look(True))
            self.tick(10)
            self.assertFalse(self.drop.refresh_search())
            self.assertEqual(self.commands(), [])
            self.assertTrue(self.drop.look(False))

    def start_receive(self):
        self.drop.event(dict(event="asked", id="r", sender="phone", model="iPhone",
                             address="fe80::1", files=[dict(name="photo.jpg")]))
        offer = self.drop.dashboard()["offer"]
        self.assertTrue(offer["rememberable"])
        self.assertTrue(self.drop.answer(offer["token"], True, remember=True))
        self.assertEqual(self.commands(), [dict(do="answer", id="r", accept=True)])
        self.drop.event(dict(event="incoming", id="r", done=1, total=10))

    def pause_receive(self):
        self.start_receive()
        self.tick(181)
        self.assertFalse(self.drop.dashboard()["canRefresh"])
        self.assertEqual(self.commands(), [])
        self.tick(4)
        status = self.drop.dashboard()
        self.assertFalse(status["tasks"])
        self.assertFalse(status["completed"])
        self.assertFalse(status["trusted"])
        self.assertIsNone(self.drop.snapshot()[2])
        self.assertEqual(self.commands(), [LOOK])
        self.tick(1)
        self.assertTrue(self.drop.dashboard()["canRefresh"])
        self.assertFalse(self.drop.cancel.is_set())

    def test_repeat_progress_in_grace_period_keeps_long_upload_alive(self):
        self.start_receive()
        for _ in range(8):
            self.tick(181)
            self.drop.event(dict(event="incoming", id="r", done=1, total=10))
            self.tick(4)
            self.assertEqual(self.drop.dashboard()["tasks"][0]["id"], "r")
            self.assertEqual(self.commands(), [])
        self.drop.event(dict(event="stored", id="r", names=["photo.jpg"]))
        self.assertEqual(self.drop.dashboard()["trusted"], "phone")

    def test_late_receipt_keeps_original_folder_without_remembering(self):
        self.pause_receive()
        original = self.drop.destination
        self.drop.destination = original / "new"
        self.drop.event(dict(event="stored", id="r", names=["photo.jpg"]))
        self.assertEqual(self.drop.snapshot()[2]["folder"], str(original))
        self.assertFalse(self.drop.dashboard()["trusted"])
        self.drop.event(dict(event="incoming", id="r", done=9, total=10))
        self.assertFalse(self.drop.dashboard()["tasks"])

    def test_late_progress_resumes_then_lost_releases_task(self):
        self.pause_receive()
        self.drop.event(dict(event="incoming", id="r", done=8, total=10))
        self.assertEqual(self.drop.dashboard()["tasks"][0]["progress"], 80)
        self.assertFalse(self.drop.dashboard()["canRefresh"])
        self.drop.event(dict(event="lost", id="r"))
        self.assertFalse(self.drop.dashboard()["tasks"])
        self.assertTrue(self.drop.dashboard()["canRefresh"])
        self.assertFalse(self.drop.dashboard()["trusted"])

    def test_paused_progress_cannot_leak_across_rebind(self):
        self.pause_receive()
        self.drop.event(dict(event="link", up=False))
        self.assertEqual(self.commands(), [dict(do="look", on=False)])
        self.connect()
        self.drop.event(dict(event="incoming", id="r", done=9, total=10))
        self.assertFalse(self.drop.dashboard()["tasks"])
