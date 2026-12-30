"""Local AirDrop preferences and transfer state. All I/O lives outside UI state locks."""
import ctypes
from ipaddress import IPv6Address
import json
import os
import re
from pathlib import Path
from threading import Lock
from time import monotonic
from uuid import uuid4

# Deadlines are checked by the existing IPC loop. Never time-limit a progressing upload.
_OFFER_TIMEOUT = 60
_UPLOAD_IDLE = 45
_RECEIPT_TIMEOUT = 135  # Large archives can take up to 120 s in the engine.
_CANCEL_GRACE = 5
_RECEIVE_SILENCE = 180  # Allow the engine's own 120 s read/disk timeout to finish.
_RECEIVE_GRACE = 3      # Drain queued progress after a sleep/resume before detaching.


def desktop():
    buf = ctypes.create_unicode_buffer(32768)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 16, None, 0, buf) == 0 and buf.value:
        return Path(buf.value)
    return Path.home() / "Desktop"


class Preferences:
    def __init__(self, data):
        self.path = data / "airdrop-options.json"
        self.lock = Lock()
        self.folder = desktop()
        try:
            saved = Path(json.loads(self.path.read_text("utf-8"))["folder"])
            if saved.is_absolute():
                self.folder = saved
        except (OSError, KeyError, TypeError, ValueError):
            pass

    def save(self, folder):
        with self.lock:
            folder = Path(folder)
            if not folder.is_absolute() or not folder.is_dir():
                raise ValueError("Invalid receiving folder")
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps({"folder": str(folder)}), encoding="utf-8")
            os.replace(temp, self.path)
            self.folder = folder


def display(value):
    if not isinstance(value, str):
        return ""
    return "".join(c for c in value[:512] if c.isprintable()).strip()[:255]


def identity(msg):
    # No persistent sender credential is provided by the engine. Only match
    # file offers on the same active AWDL link after explicit opt-in.
    name, model = msg.get("sender"), msg.get("model")
    if not name or not model or name != display(name) or model != display(model):
        return None
    try:
        addr = IPv6Address(msg.get("address") or msg.get("peer"))
    except (TypeError, ValueError):
        return None
    if (not addr.is_link_local or msg.get("links") or msg.get("urls") or
            not isinstance(msg.get("files"), list) or not msg["files"]):
        return None
    return (str(addr), name, model)


class Transfers:
    """Owned by a single Drop. Only mutate under its short state lock."""
    def __init__(self):
        self.peers = {}
        self.trusted = None
        self.senders = {}
        self.approved = {}
        self.active = {}
        self._receiving = {}
        self.paused = {}
        self.outgoing = None
        self._deadline = 0.0
        self._bytes = 0
        self._cancel_reason = None
        self.completed = None
        self.set_search(False)
        self.receipt = None

    def reset_link(self):
        self.set_search(False)
        self.trusted = None
        self.senders.clear()
        self.approved.clear()
        self.completed = None
        self.active.clear()
        self._receiving.clear()
        self.paused.clear()
        self.outgoing = None

    def check_receive(self, now):
        # Only release local busy state. No cancellation, synthetic receipt
        # or remembered sender. The engine may still finish writing to disk.
        released = False
        for key, (folder, deadline, grace) in tuple(self._receiving.items()):
            if now < deadline:
                continue
            if not grace:
                self._receiving[key] = (folder, now + _RECEIVE_GRACE, True)
                continue
            del self._receiving[key]
            self.approved.pop(key, None)
            task = self.active.pop(key)
            # Keep the original directory for a late receipt. Bound history
            # separately so a silent sender cannot consume a live task slot.
            if len(self.paused) >= 8:
                self.paused.pop(next(iter(self.paused)))
            self.paused[key] = (folder, task)
            released = True
        return released

    def set_search(self, on):
        # 'looking' is the requested mode. The BLE result is asynchronous and
        # multicast discovery may already be delivering peers without BLE.
        self.looking = on
        self.needs_rescan = False
        self.beacon = "starting" if on else "off"
        self.search_since = monotonic()
        self.unwilling = 0
        self.radio_error = None
        self.peers.clear()

    def discovery_event(self, msg):
        if not self.looking:
            return
        kind = msg["event"]
        if kind == "looking":
            if msg.get("on") is not True:
                # The previous search has stopped. A fresh look may already
                # be queued behind it (manual refresh or a link rebind).
                self.set_search(True)
                return
            self.radio_error = None
            if msg.get("beacon") is True:
                if self.beacon != "ready":
                    self.search_since = monotonic()
                self.beacon = "ready"
            elif msg.get("waiting") is True:
                self.beacon = "waiting"
            else:
                self.beacon = "unavailable"
                # Keep the Windows code without forwarding arbitrary engine text.
                why = msg.get("why")
                if isinstance(why, str):
                    error = re.search(r"BluetoothError\(([0-9]{1,3})\)", why[:512])
                    if error:
                        self.radio_error = int(error[1])
        elif kind == "unwilling":
            count = msg.get("count")
            self.unwilling = count if type(count) is int and count > 0 else 0
        else:
            self.peer_event(msg)

    def search_status(self):
        if self.peers:
            return "found"
        if self.unwilling:
            return "unwilling"
        elapsed = monotonic() - self.search_since
        # Upstream allows 20 seconds for the BLE publisher to start.
        if self.beacon == "unavailable" and self.radio_error == 1:
            return "radio_unavailable"
        if self.beacon == "starting" and elapsed >= 22:
            return "unconfirmed"
        if self.beacon == "ready" and elapsed >= 10:
            return "empty"
        return self.beacon

    def peer_event(self, msg):
        key = msg.get("id")
        if not isinstance(key, str) or not key:
            return
        if msg["event"] == "peer_gone":
            self.peers.pop(key, None)
            return
        target = msg.get("targetId")
        name = display(msg.get("name"))
        if not name or not isinstance(target, str) or not target.startswith("airdrop:"):
            return
        if key in self.peers or len(self.peers) < 64:
            self.peers[key] = dict(target=target, name=name, model=display(msg.get("model")),
                                   address=msg.get("address"))

    def start_send(self, target, paths, send):
        peer = next((p for p in self.peers.values() if p["target"] == target), None)
        if not peer or self.outgoing or self.needs_rescan:
            return False
        key = uuid4().hex
        if not send(dict(do="send", id=key, peer=target, files=paths)):
            return False
        self.outgoing = dict(id=key, target=target, name=peer["name"], out=True,
                             progress=0, state="connecting")
        self.active[key] = self.outgoing
        self._bytes = 0
        self._cancel_reason = None
        self._deadline = monotonic() + _OFFER_TIMEOUT
        return True

    def cancel_send(self, key, send, reason="manual"):
        task = self.outgoing
        if not task or task["id"] != key:
            return False
        if task["state"] == "cancelling":
            return True
        if not send(dict(do="cancel", id=key)):
            return False
        task["state"] = "cancelling"
        self._cancel_reason = reason
        self._deadline = monotonic() + _CANCEL_GRACE
        return True

    def check_send(self, now, send):
        task = self.outgoing
        if task is None or now < self._deadline:
            return
        state = task["state"]
        if state == "cancelling":
            # The child never confirmed the cancellation. Release this ID only.
            self.record(dict(event="send", id=task["id"], state="failed",
                             reason="unconfirmed"), None)
            return
        reason = {"finishing": "unconfirmed", "sending": "stalled"}.get(state, "no_answer")
        self.cancel_send(task["id"], send, reason)

    def _send_progress(self, task, state, done, phase):
        if task["state"] == "cancelling":
            return
        if state == "asking" and task["state"] in ("connecting", "waiting"):
            # The engine also reports "asking" before TCP has connected.
            task["state"] = "asking" if phase == "ask" else "waiting"
        elif state == "sending" and task["state"] != "finishing":
            if task["state"] != "sending" or done > self._bytes:
                self._deadline = monotonic() + _UPLOAD_IDLE
            task["state"] = "sending"
            self._bytes = max(self._bytes, done)
        elif state == "finishing" and task["state"] != "finishing":
            task["state"] = "finishing"
            self._deadline = monotonic() + _RECEIPT_TIMEOUT

    def record(self, msg, folder):
        key, kind = msg.get("id"), msg.get("event")
        if not isinstance(key, str) or not key:
            return
        if kind == "answered":
            if msg.get("how") != "accepted":
                self.approved.pop(key, None)
                self.senders.pop(key, None)
            return
        if kind == "send":
            if not self.outgoing or key != self.outgoing["id"]:
                return  # Late event for an expired or previously cancelled ID.
        elif self.outgoing and key == self.outgoing["id"]:
            return
        if kind in ("incoming", "stored", "lost"):
            if key in self.paused:
                if kind == "incoming" and len(self.active) >= 8:
                    return
                folder, self.active[key] = self.paused.pop(key)
            if key in self._receiving:
                folder = self._receiving.pop(key)[0]
        if kind == "stored":
            names = msg.get("names")
            if isinstance(names, list) and names and display(names[0]):
                self.receipt = dict(token=uuid4().hex, filename=display(names[0]),
                                    folder=str(folder), count=len(names))
                candidate = self.approved.get(key)
                if candidate:
                    self.trusted = candidate
        if kind in ("incoming", "stored", "lost") and key not in self.active:
            if len(self.active) >= 8:
                # Tracking is bounded. Terminal messages still release metadata
                # for a request that never got a visible progress slot.
                if kind in ("stored", "lost"):
                    self.senders.pop(key, None)
                    self.approved.pop(key, None)
                return
            peer = next((p for p in self.peers.values()
                         if p["address"] and p["address"] == msg.get("address")), {})
            sender = self.senders.pop(key, "")
            self.active[key] = dict(id=key, target=peer.get("target", "incoming:" + key if sender else ""),
                                    out=False, name=peer.get("name", sender), progress=0, state="incoming")
        if kind == "incoming":
            # A receiver may cap done at the sender's size estimate; repeated
            # byte counts still indicate a live transfer.
            self._receiving[key] = (folder, monotonic() + _RECEIVE_SILENCE, False)
        task = self.active.get(key)
        if task is None:
            return
        state = msg.get("state") if kind == "send" else kind
        done = msg.get("done", msg.get("submitted", 0))
        total = msg.get("total", 0)
        if not isinstance(done, int) or done < 0:
            done = 0
        if isinstance(total, int) and total > 0:
            task["progress"] = max(task["progress"], min(99, 100 * done // total))
        if state in ("sent", "stored", "lost", "failed", "refused", "declined", "cancelled"):
            self.approved.pop(key, None)
            if kind == "send":
                reason = msg.get("reason")
                if state == "sent" and msg.get("confirmed") is False:
                    state, reason = "failed", "unconfirmed"
                if state == "cancelled" and self._cancel_reason not in (None, "manual"):
                    state, reason = "failed", self._cancel_reason
                if reason in ("unconfirmed", "gone", "receiver_changed", "no_answer", "unreachable", "stalled"):
                    task["reason"] = reason
                self.outgoing = None
                if state not in ("sent", "declined", "refused"):
                    # A user decline finishes only this request. Link failures need fresh targets.
                    self.needs_rescan = True
                    self.peers.clear()
            task["state"] = state
            task["progress"] = 100 if state in ("stored", "sent") else 0
            self.completed = self.active.pop(key)
        elif kind == "send":
            self._send_progress(task, state, done, msg.get("phase"))

    def snapshot(self):
        return dict(peers=[dict(target=p["target"], name=p["name"], model=p["model"])
                           for p in self.peers.values()],
                    tasks=[dict(task) for task in self.active.values()],
                    completed=self.completed, trusted=self.trusted[1] if self.trusted else "",
                    looking=self.looking, discovery=self.search_status(), radioError=self.radio_error)
