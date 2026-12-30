"""Optional AirDrop worker. No network or process I/O on receiver/UI threads."""
import _winapi as win
import json
import os
import subprocess
from collections import deque
from pathlib import Path
from queue import Empty, Full, Queue
from threading import Event, Lock
from time import monotonic
from uuid import uuid4

from .windows_job import ReceiverJob
from .drop_transfers import Transfers, desktop, display, identity

_SESSION = Lock()
_INBOUND_HANDSHAKE_TIMEOUT = 150  # Only until the first incoming event.
# look(true) keeps the browser and its target IDs. A request may be ignored
# during the engine's 15 s BLE cooldown or its post-send hold.
_WAKE_WINDOW = 18.0
_WAKE_INTERVAL = 2.0
_FOREGROUND_INTERVAL = 3.0
_BACKGROUND_INTERVAL = 5.0
_BEACON_COOLDOWN = 15.0
_LEGACY_CARD = r"PCI\VEN_14C3&DEV_7961"


def inbox(folder=None):
    folder = folder or desktop()
    if not folder.is_dir():
        raise FileNotFoundError(str(folder))
    return folder


_PROBE = r"""
$ErrorActionPreference = 'Stop'
if (Get-Process -Name nekodrop -ErrorAction SilentlyContinue) { 'running'; exit 0 }
$svc = Get-CimInstance Win32_Service -Filter "Name='NekoDropService'"
$expected = '"' + $env:ProgramFiles + '\Apple Cast AirDrop\nekodrop-engine.exe" service'
if ($svc.State -notin 'Running','Stopped' -or $svc.PathName -ne $expected) { 'service'; exit 0 }
$receipt = Get-Content -LiteralPath "$env:ProgramFiles\Apple Cast AirDrop\apple-cast-install.json" -Raw | ConvertFrom-Json
if (!$receipt.ready -or $receipt.image -ne $expected) { 'service'; exit 0 }
$card = if ($receipt.card) { $receipt.card } else { 'PCI\VEN_14C3&DEV_7961' }
$wired = $false
$radio = $false
foreach ($a in [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
    if ($a.NetworkInterfaceType -eq 'Wireless80211' -and $a.OperationalStatus -eq 'Up') { 'wifi'; exit 0 }
    if ($a.NetworkInterfaceType -notin @('Ethernet','Wireless80211')) { continue }
    $key = 'HKLM:\SYSTEM\CurrentControlSet\Control\Network\{4D36E972-E325-11CE-BFC1-08002BE10318}\' + $a.Id + '\Connection'
    $device = (Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue).PnpInstanceID
    if ($a.NetworkInterfaceType -eq 'Wireless80211' -and $device -match ('^'+[regex]::Escape($card)+'(?=&|\\|$)') -and (!$receipt.instance -or $device -eq $receipt.instance) -and $a.OperationalStatus -eq 'Down') { $radio = $true }
    if ($a.NetworkInterfaceType -eq 'Ethernet' -and $a.OperationalStatus -eq 'Up' -and $device -like 'PCI\*') {
        $ip = $a.GetIPProperties()
        if (($ip.GatewayAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' }) -and
            ($ip.UnicastAddresses | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' -and $_.Address.IPAddressToString -notlike '169.254.*' })) { $wired = $true }
    }
}
if ($wired -and $radio) {
    if ($svc.State -eq 'Stopped') { "start:$card" } else { "ready:$card" }
} else { 'blocked' }
"""


def _complete(operation, timeout=350):
    if win.WaitForSingleObject(operation.event, timeout) != win.WAIT_OBJECT_0:
        operation.cancel()
        raise TimeoutError("AirDrop pipe deadline")
    count, error = operation.GetOverlappedResult(False)
    if error:
        raise OSError(error, "AirDrop pipe I/O")
    return count


def _send(handle, command):
    payload = (json.dumps(command) + "\n").encode()
    op, _ = win.WriteFile(handle, payload, True)
    if _complete(op) != len(payload):
        raise OSError("Incomplete command")


def _read(handle):
    available, _ = win.PeekNamedPipe(handle, 0)
    if not available:
        return b""
    op, _ = win.ReadFile(handle, min(65536, available), True)
    _complete(op)
    return op.getbuffer()


class Messages:
    """One bounded batch per poll, including fragmented UTF-8 messages."""
    def __init__(self):
        self.partial = b""

    def poll(self, handle):
        data = _read(handle)
        if not data:
            return
        lines = (self.partial + data).split(b"\n")
        self.partial = lines.pop()
        if len(self.partial) > 262144:
            raise ValueError("Oversized IPC message")
        for line in lines:
            if line.strip():
                message = json.loads(line)
                if isinstance(message, dict):
                    yield message


def control_service(start):
    # Only called for the installed service whose image and receipt passed probe().
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    action, goal = ("Start", "Running") if start else ("Stop", "Stopped")
    command = r"""
$ErrorActionPreference = 'Stop'
$svc = Get-CimInstance Win32_Service -Filter "Name='NekoDropService'"
if ($svc.PathName -ne ('"' + $env:ProgramFiles + '\Apple Cast AirDrop\nekodrop-engine.exe" service')) { exit 2 }
$service = Get-Service NekoDropService
""" + f"""
if ($service.Status -ne '{goal}' -and $service.Status -ne '{action}Pending') {{ $service.{action}() }}
$service.WaitForStatus('{goal}',[TimeSpan]::FromSeconds(7))
"""
    subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", command],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   creationflags=subprocess.CREATE_NO_WINDOW, timeout=10, check=True)


class Radio:
    def __init__(self):
        self.handle = None
        self.owned = False
        self.manage_service = False
        self.expected_card = _LEGACY_CARD
        self.messages = Messages()

    def connect(self, cancel):
        deadline = monotonic() + 4
        while not cancel.is_set():
            try:
                self.handle = win.CreateFile(
                    r"\\.\pipe\nekodrop", win.GENERIC_READ | win.GENERIC_WRITE, 0, 0,
                    win.OPEN_EXISTING, win.FILE_FLAG_OVERLAPPED, 0)
                break
            except OSError as exc:
                if exc.winerror not in (2, 231) or monotonic() >= deadline:
                    raise
                cancel.wait(.05)
        while not cancel.is_set() and monotonic() < deadline:
            for msg in self.messages.poll(self.handle):
                if msg.get("event") == "state":
                    return msg
            cancel.wait(0.04)
        return {}

    def write(self, action):
        _send(self.handle, {"do": action})

    def start(self, cancel):
        msg = self.connect(cancel)
        if (cancel.is_set() or msg.get("radio") != "off" or msg.get("modeChanging")
                or msg.get("effectiveMode") != "ondemand"
                or str(msg.get("hardwareId")).upper() != self.expected_card):
            return False
        self.write("client-open")
        self.owned = True
        if cancel.is_set():
            return False
        self.write("wake")
        return True

    def close(self):
        if self.handle is not None:
            try:
                if self.owned:
                    self.write("client-quit")
            finally:
                win.CloseHandle(self.handle)
                self.handle = None


def _spawn(args, cwd, stdin):
    from asyncio.windows_utils import Popen
    # Only the transfer engine has a continuously drained diagnostic stream.
    stderr = subprocess.PIPE if args[1:2] == ["airdrop"] else subprocess.DEVNULL
    return Popen(args, cwd=cwd, stdin=stdin, stdout=subprocess.PIPE,
                 stderr=stderr, env={k: v for k, v in os.environ.items()
                                     if not k.upper().startswith(("NEKODROP_", "APPLEID_"))},
                 creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)


def _release(child, job):
    try:
        if job is not None:
            job.close()
        if child.poll() is None:
            child.terminate()
        child.wait(timeout=0.5)
    finally:
        for pipe in (child.stdin, child.stdout, child.stderr):
            if pipe is not None:
                pipe.close()


def probe(cancel):
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    child = _spawn([str(ps), "-NoProfile", "-NonInteractive", "-Command", _PROBE],
                   ps.parent, subprocess.DEVNULL)
    job = None
    try:
        job = ReceiverJob(child)
        deadline = monotonic() + 6
        while child.poll() is None:
            if cancel.wait(0.05) or monotonic() >= deadline:
                raise TimeoutError("Network check cancelled or timed out")
        if child.returncode:
            raise OSError("Network check failed")
        return _read(child.stdout.fileno()).strip().decode("ascii")
    finally:
        _release(child, job)


class Drop:
    def __init__(self, root, data, name, destination=None):
        self.folder = root / "runtime" / "airdrop"
        self.keys = data / "airdrop-identity"
        # The AirDrop CLI rejects Windows file-name separators even in its
        # display name. Keep the cast name and saved preferences untouched.
        self.name = display(name).translate(str.maketrans({c: "-" for c in '/\\<>:"|?*'}))[:63] or "Apple Cast"
        self.lock = Lock()
        self.pending = {}
        self.offer_deadlines = {}
        self._rebinding = False
        self._recovering = False
        # Transfer IDs are unique within one engine process, not across restarts.
        self._retired = deque(maxlen=64)
        self.commands = Queue(maxsize=16)
        self.cancel = Event()
        self.finished = Event()
        self.state = "waiting"
        self.transfers = Transfers()
        self.refresh_after = 0
        self.next_probe = 0.0
        self._scan_barrier = 0.0
        self._wake_until = 0.0
        self._renew_after = 0.0
        self._pulse_after = 0.0
        self._recovery_after = 0.0
        self.panel_open = False
        self.contact_until = 0.0
        self.destination = destination or desktop()
        self._folder_ready = Event()
        self.setting = None
        self.identity_by_key = {}

    def snapshot(self):
        with self.lock:
            return self.state, next(iter(self.pending.values()), None), self.transfers.receipt

    def send(self, command):
        if self.cancel.is_set():
            return False
        try:
            self.commands.put_nowait(command)
            return True
        except Full:
            self.cancel.set()
            return False

    def dashboard(self):
        with self.lock:
            return dict(self.transfers.snapshot(), offer=next(iter(self.pending.values()), None), panelOpen=self.panel_open,
                        inboundContact=monotonic() < self.contact_until, canRefresh=(
                self.state == "listening" and self.transfers.looking and not self.transfers.needs_rescan
                and not self._discovery_busy() and monotonic() >= max(self.refresh_after, self._scan_barrier)
            ))

    def _discovery_busy(self):
        return bool(self.setting or self.pending or self.transfers.senders or self.transfers.active)

    def _prioritize_search(self, now):
        # Coalesce hints on the existing worker. Keep one retry window even
        # with other visible peers, until a new target actually resolves.
        self._wake_until = now + _WAKE_WINDOW
        self.next_probe = min(self.next_probe, now)

    def _renew_search(self, now, *, manual=False):
        if not self._try_queue(dict(do="look", on=True)):
            return False
        # Automatic checks must not make the manual button blink on/off.
        if manual:
            self.refresh_after = now + 1
        self._renew_after = now + 1
        interval = _FOREGROUND_INTERVAL if self.panel_open else _BACKGROUND_INTERVAL
        self.next_probe = now + (_WAKE_INTERVAL if now < self._wake_until else interval)
        return True

    def refresh_search(self):
        # Preserve the mDNS browser, pending replies and validated target IDs.
        # The engine handles publisher retries independently of live discovery.
        with self.lock:
            now = monotonic()
            if (self.state != "listening" or not self.transfers.looking
                    or self.cancel.is_set() or self._discovery_busy() or self.transfers.needs_rescan
                    or now < max(self.refresh_after, self._scan_barrier) or self.commands.qsize() > 12):
                return False
            # A lost search acknowledgement or failed publisher needs a
            # fresh worker. A healthy empty list may still be resolving.
            if not self.transfers.peers and self.transfers.search_status() in (
                    "unconfirmed", "unavailable", "radio_unavailable"):
                return self._restart_search(now)
            self._prioritize_search(now)
            return self._renew_search(now, manual=True)

    def _search(self, on):
        # Called under self.lock. The worker is the only writer to the engine.
        if not self.send(dict(do="look", on=on)):
            return False
        self.transfers.set_search(on)
        now = monotonic()
        self._renew_after = self._pulse_after = self._wake_until = 0.0
        self.next_probe = now + (_FOREGROUND_INTERVAL if self.panel_open else _BACKGROUND_INTERVAL)
        self.refresh_after = now + 1 if on else 0
        return True

    def _restart_search(self, now):
        if not self._search(False) or not self._search(True):
            return False
        self._scan_barrier = now + 5
        self._recovery_after = now + 25
        return True

    def _maintain_search(self, now):
        with self.lock:
            if self.state != "listening" or self.cancel.is_set():
                return
            # A vanished sender may never produce answered/lost. Do not keep
            # discovery and folder selection blocked by an abandoned handshake.
            for key, deadline in tuple(self.offer_deadlines.items()):
                if now < deadline:
                    continue
                if key in self.pending and not self._try_queue(dict(do="answer", id=key, accept=False)):
                    continue
                self.offer_deadlines.pop(key, None)
                self.pending.pop(key, None)
                self.identity_by_key.pop(key, None)
                self.transfers.senders.pop(key, None)
                self.transfers.approved.pop(key, None)
            self.transfers.check_send(now, self._try_queue)
            if self.transfers.check_receive(now):
                self._prioritize_search(now)
            # Keep the same browser alive while receiving, including between offers.
            if self._discovery_busy() or self.commands.qsize() > 12:
                return
            if self.transfers.needs_rescan:
                self._restart_search(now)
            elif not self.transfers.looking:
                self._search(True)
            elif now >= max(self.next_probe, self.refresh_after, self._renew_after, self._scan_barrier):
                # Renew the existing browser without invalidating known targets.
                urgent = now < self._wake_until
                self.next_probe = now + (_FOREGROUND_INTERVAL if self.panel_open else _BACKGROUND_INTERVAL)
                # Peer visibility can mask BLE failure in the UI status.
                beacon = self.transfers.beacon
                age = monotonic() - self.transfers.search_since
                stalled = (beacon == "unavailable" or (beacon == "starting" and age >= 22)
                           or (beacon == "waiting" and age >= 25))
                if stalled:
                    if now >= self._recovery_after:
                        if self.transfers.peers:
                            self._renew_search(now)
                            self._recovery_after = now + 25
                        else:
                            self._restart_search(now)
                elif beacon == "ready" and (urgent or not self.transfers.peers):
                    if now < self._pulse_after:
                        self.next_probe = self._pulse_after
                    else:
                        self._renew_search(now)

    def look(self, on):
        with self.lock:
            if self.state != "listening" or self.cancel.is_set():
                return False
            if on and not self.panel_open:
                if self.commands.qsize() > 12:
                    return False  # UI poll retries without cancelling the receiver.
                if not self.transfers.looking:
                    if not self._search(True):
                        return False
                else:
                    now = monotonic()
                    self._prioritize_search(now)
                    if (not self.transfers.needs_rescan and not self._discovery_busy()
                            and now >= max(self.refresh_after, self._renew_after, self._scan_barrier, self._pulse_after)):
                        if not self._renew_search(now):
                            return False
            self.panel_open = on
            return True

    def _try_queue(self, command):
        # Avoid shutting down the whole session on backpressure. The next tick retries.
        return self.commands.qsize() < self.commands.maxsize and self.send(command)

    def cancel_send(self, key):
        with self.lock:
            return (self.state == "listening" and not self.cancel.is_set()
                    and self.transfers.cancel_send(key, self._try_queue))

    def send_files(self, target, paths):
        with self.lock:
            return (self.state == "listening" and self.transfers.looking and
                    self.transfers.start_send(target, paths, self._try_queue))

    def set_folder(self, path):
        # Only the webview worker waits for acknowledgement, never the monitor.
        with self.lock:
            if self.setting or self.pending or self.transfers.active or self.transfers.senders:
                return False
            if self.state == "folder" and not self.cancel.is_set():
                # No engine owns the previous directory. The worker rechecks
                # the new path before probing the radio.
                self.destination = path
                self.state = "waiting"
                self._folder_ready.set()
                return True
            if self.state != "listening" or not self._try_queue(dict(do="set", folder=str(path))):
                return False
            ack = Event()
            self.setting = (path, ack)
        ack.wait(3)
        with self.lock:
            if self.setting and self.setting[1] is ack:
                self.setting = None
                self.cancel.set()  # Never keep receiving into an unconfirmed folder.
            return not self.cancel.is_set() and self.destination == path

    def forget(self):
        with self.lock:
            self.transfers.trusted = None
            self.transfers.approved.clear()

    def answer(self, token, accept, remember=False):
        with self.lock:
            for key, offer in list(self.pending.items()):
                if offer["token"] == token:
                    if not self._try_queue({"do":"answer","id":key,"accept":accept is True}):
                        return False
                    del self.pending[key]
                    candidate = self.identity_by_key.pop(key, None)
                    if accept is not True:
                        self.offer_deadlines.pop(key, None)
                        self.transfers.senders.pop(key, None)
                    else:
                        self.offer_deadlines[key] = monotonic() + _INBOUND_HANDSHAKE_TIMEOUT
                    if accept is True and remember is True and candidate:
                        self.transfers.approved[key] = candidate
                    return True
        return False

    def _offer(self, key, msg):
        if key in self.offer_deadlines or key in self.transfers.active or key in self.transfers.paused:
            return
        files = msg.get("files")
        links = msg.get("links", 0)
        if links is None:
            links = 0
        if (len(self.pending) >= 4 or
                msg.get("waits") is False or self.setting or
                (files is not None and not isinstance(files, list)) or
                type(links) is not int or links < 0):
            self.send({"do":"answer","id":key,"accept":False})
            return
        # Bound orphaned pre-transfer metadata without rejecting new offers.
        # Active uploads have already left this map. Never evict a pending prompt.
        if len(self.offer_deadlines) >= 12:
            oldest = min((k for k in self.offer_deadlines if k not in self.pending),
                         key=self.offer_deadlines.get)
            self.offer_deadlines.pop(oldest)
            self.transfers.senders.pop(oldest, None)
            self.transfers.approved.pop(oldest, None)
        candidate = identity(msg)
        self.offer_deadlines[key] = monotonic() + _INBOUND_HANDSHAKE_TIMEOUT
        self.transfers.senders[key] = display(msg.get("sender"))[:64]
        if candidate and self.transfers.trusted == candidate:
            self.send({"do":"answer","id":key,"accept":True})
            return
        files = files or []
        first = files[0] if files and isinstance(files[0], dict) else {}
        self.identity_by_key[key] = candidate
        self.pending[key] = dict(token=uuid4().hex, sender=display(msg.get("sender"))[:64] or "iPhone",
                                 filename=display(first.get("name")), rememberable=bool(candidate),
                                 count=len(files) + links)

    def _clear_link(self):
        # Called under self.lock. Retain saved-file receipts, never pending consent.
        self._scan_barrier = self.contact_until = 0.0
        self._wake_until = self._renew_after = self._pulse_after = self._recovery_after = 0.0
        self.panel_open = False
        self.pending.clear()
        self.offer_deadlines.clear()
        self.identity_by_key.clear()
        self.transfers.reset_link()

    def _end_session(self):
        # Reject UI operations before waiting on child, radio or service shutdown.
        with self.lock:
            if self.state == "listening":
                self.state = "waiting"
            self._clear_link()
            self._rebinding = False
            self._retired.clear()
            self.commands = Queue(maxsize=16)
            if self.setting:
                self.setting[1].set()
                self.setting = None

    def event(self, msg):
        kind, key = msg.get("event"), msg.get("id")
        with self.lock:
            if self.cancel.is_set():
                return
            if kind == "receiving" and msg.get("on") is True:
                self.state = "listening"
                self._rebinding = False
            elif kind in ("link","receiving") and not msg.get("up", msg.get("on")):
                self.state = "waiting"
                self._rebinding = True
                self._retired.extend(self.offer_deadlines)
                self._retired.extend(self.transfers.active)
                self._retired.extend(self.transfers.paused)
                # The engine keeps its requested search across rebinds. Stop it
                # before clearing our cache so the next look replays fresh peers.
                # Discard stale peer commands even when the queue was full.
                # Preserve folder settings and coalesce duplicate link-down events.
                stop_search = self.transfers.looking
                settings = []
                while True:
                    try:
                        command = self.commands.get_nowait()
                    except Empty:
                        break
                    if command.get("do") == "set":
                        settings.append(command)
                    elif command.get("do") == "look":
                        stop_search = True
                for command in settings:
                    self.send(command)
                if stop_search:
                    self.send(dict(do="look", on=False))
                self._clear_link()
            elif kind == "settings" and self.setting:
                folder, ack = self.setting
                actual = msg.get("folder")
                if (not (msg.get("refused") or {}).get("folder") and
                        isinstance(actual, str) and Path(actual) == folder):
                    self.destination = folder
                self.setting = None
                ack.set()
            elif kind == "fatal":
                self.state = "failed"
                self.cancel.set()
            elif kind in ("looking", "unwilling", "peer", "peer_gone"):
                if kind == "looking" and isinstance(msg.get("on"), bool):
                    self._scan_barrier = 0.0
                if not self.transfers.needs_rescan and monotonic() >= self._scan_barrier:
                    before = len(self.transfers.peers)
                    self.transfers.discovery_event(msg)
                    if len(self.transfers.peers) < before:
                        self._prioritize_search(monotonic())
                    elif len(self.transfers.peers) > before:
                        self._wake_until = 0.0
            elif isinstance(key, str) and 0 < len(key) <= 128:
                # A queued progress notification can outlive a link or a
                # terminal event. Never let it recreate a busy transfer.
                if kind in ("incoming", "asked") and key in self._retired:
                    return
                if self._rebinding and kind != "stored":
                    if kind in ("incoming", "asked"):
                        self._retired.append(key)
                    return
                if kind in ("stored", "lost"):
                    self._retired.append(key)
                if kind == "asked":
                    self._offer(key, msg)
                elif kind in ("incoming","answered","stored","lost","send"):
                    if kind != "send":
                        self.pending.pop(key, None)
                        self.identity_by_key.pop(key, None)
                    self.transfers.record(msg, self.destination)
                    # Keep a deadline if the display limit deferred admission.
                    if kind != "send" and key not in self.transfers.senders:
                        self.offer_deadlines.pop(key, None)

    def _contact_hint(self, tail, chunk, now):
        # Diagnostic markers are optional scheduling hints only. Never turn a
        # connection into a target or retain addresses from the log.
        marker = b" INFO connection from ["
        pulse = b"Bluetooth beacon re-pulsed ("
        data = tail + chunk
        contact = data.find(marker, max(0, len(tail) - len(marker) + 1)) >= 0
        pulsed = pulse in data
        if contact or pulsed:
            with self.lock:
                if self.state == "listening":
                    if pulsed:
                        self._pulse_after = now + _BEACON_COOLDOWN
                        self._wake_until = 0.0
                    if contact:
                        self.contact_until = now + 20
                        self._prioritize_search(now)
        return data[-(max(len(marker), len(pulse)) - 1):]

    def _listen(self, radio, child):
        messages = Messages()
        tail = b""
        diagnostics = child.stderr
        started = last_reply = next_touch = monotonic()
        offline_since = started
        while not self.cancel.is_set() and child.poll() is None:
            now = monotonic()
            for msg in radio.messages.poll(radio.handle):
                if msg.get("event") == "state":
                    last_reply = now
                    if msg.get("radio") == "error" or msg.get("effectiveMode") != "ondemand":
                        return
            if self.state == "listening":
                offline_since = None
            elif offline_since is None:
                offline_since = now
            if now - last_reply > 15 or (offline_since is not None and now - offline_since > 40):
                return
            if now >= next_touch:
                radio.write("touch")
                radio.write("status")
                next_touch = now + 5
            for msg in messages.poll(child.stdout.fileno()):
                if self.cancel.is_set():
                    return
                self.event(msg)
            if diagnostics is not None:
                try:
                    chunk = _read(diagnostics.fileno())
                except (OSError, ValueError):
                    # Logging is optional. A closed diagnostic pipe must not
                    # take down the listener or the cast session.
                    diagnostics.close()
                    diagnostics = None
                else:
                    if chunk:
                        tail = self._contact_hint(tail, chunk, monotonic())
            self._maintain_search(monotonic())
            try:
                command = self.commands.get(timeout=0.025 if self.panel_open or self.transfers.active else 0.05)
            except Empty:
                continue
            else:
                if not self.cancel.is_set():
                    _send(child.stdin.fileno(), command)

    def _session(self, radio):
        exe = Path(os.environ["ProgramFiles"]) / "Apple Cast AirDrop" / "nekodrop-engine.exe"
        if not (self.folder / exe.name).is_file():
            self.state = "missing"
            return
        if not exe.is_file():
            self.state = "service"
            return
        # Never cycle the WLAN service because a removable drive disappeared.
        # Wait on the existing worker, with no polling or extra thread.
        while not self.cancel.is_set():
            try:
                dest = inbox(self.destination)
                break
            except OSError:
                with self.lock:
                    if self.cancel.is_set():
                        return
                    self._folder_ready.clear()
                    self.state = "folder"
                if not self.cancel.is_set():
                    self._folder_ready.wait()
        else:
            return
        self.keys.mkdir(parents=True, exist_ok=True)
        result = probe(self.cancel)
        # After our own service stops, Windows can still be restoring the
        # wireless adapter. Retry only this read-only preflight, never a busy
        # radio, an active Wi-Fi connection or an unverified installation.
        if self._recovering:
            for delay in (1, 2, 4):
                if result != "blocked":
                    break
                if self.cancel.wait(delay):
                    return
                result = probe(self.cancel)
        managed = result.startswith(("start:", "ready:"))
        if result.startswith("start:"):
            if self.cancel.is_set():
                return
            radio.manage_service = True
            control_service(True)
            result = "ready:" + result.split(":", 1)[1]
        if result.startswith("ready:"):
            result, radio.expected_card = result.split(":", 1)
            radio.expected_card = radio.expected_card.upper()
        if result != "ready":
            self.state = result if result in ("service", "wifi") else "blocked"
            return
        if self.cancel.is_set() or not radio.start(self.cancel):
            self.state = "blocked"
            return
        # A pre-existing service may be busy with another client. Only take
        # responsibility after the radio handshake, or if we started it.
        radio.manage_service = managed
        child = _spawn([str(exe), "airdrop", "--iface", "awdl0",
                        "--name", self.name, "--outdir", str(dest), "--keys", str(self.keys)],
                       exe.parent, subprocess.PIPE)
        job = None
        try:
            job = ReceiverJob(child)
            if not job.attached:
                raise OSError("Cannot isolate AirDrop process")
            self._listen(radio, child)
        finally:
            self._end_session()
            try:
                if child.poll() is None:
                    _send(child.stdin.fileno(), {"do":"quit"})
                    child.wait(timeout=0.7)
            finally:
                _release(child, job)

    def run(self):
        try:
            while not _SESSION.acquire(timeout=.1):
                if self.cancel.is_set():
                    return
            try:
                retry = 1
                while not self.cancel.is_set():
                    radio = Radio()
                    began = monotonic()
                    try:
                        self._session(radio)
                    except (OSError, subprocess.SubprocessError):
                        if not radio.manage_service:
                            raise
                    finally:
                        # Also cover failures before the child was started.
                        if self.state == "listening" or self.setting or not self.commands.empty():
                            self._end_session()
                        try:
                            radio.close()
                        except OSError:
                            # client-quit can hit the same broken pipe as status.
                            # Service shutdown below still runs before a retry.
                            if not radio.manage_service:
                                raise
                        finally:
                            if radio.manage_service:
                                control_service(False)
                    if not radio.manage_service or self.cancel.is_set() or self.state == "blocked":
                        break
                    self._recovering = True
                    if monotonic() - began > 60:
                        retry = 1
                    if self.cancel.wait(retry):
                        break
                    retry = min(30, retry * 2)
            finally:
                _SESSION.release()
        except (OSError, ValueError, TypeError, subprocess.SubprocessError, RuntimeError):
            self.state = "failed"
        finally:
            self.cancel.set()
            self._end_session()
            if self.state not in ("missing", "service", "blocked", "wifi"):
                self.state = "failed"
            self.finished.set()

    def stop(self):
        # Called under the receiver lock. Never touch a pipe or join here.
        self.cancel.set()
        self._folder_ready.set()
