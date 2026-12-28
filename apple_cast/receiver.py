from collections import deque
import ctypes
import _winapi
import winsound
import sys
from ctypes import wintypes
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
from threading import Lock, RLock, Thread, Timer
from uuid import uuid4

from . import airdrop
from .drop_transfers import Preferences
from .feed_guard import FeedGuard
from .windows_job import ReceiverJob
from .win_events import create_event
from .devices import find_devices, processor_name, selected_gpu_ranks


VIDEO_MODES = {
    "1080p": ("1920x1080", 60),
    "1440p": ("2560x1440", 60),
    "2160p": ("3840x2160", 60),
}
AUDIO_SINKS = {"wasapi2": "wasapi2sink", "directsound": "directsoundsink", "auto": "autoaudiosink"}
DECODER_RANKS = {
    "gpu": "d3d11h264dec:512,d3d11h265dec:512,avdec_h264:256,avdec_h265:256",
    "cpu": "avdec_h264:512,avdec_h265:512",
}


class Receiver:
    def __init__(self, root, data_dir=None):
        self._root = root
        self._data = data_dir if data_dir is not None else root / "data"
        self._feed_guard = FeedGuard(Path(__file__).resolve().parent if getattr(sys, "frozen", False) else root / "apple_cast")
        self._lock = RLock()
        self._process = None
        self._running_settings = None
        self._video_handle = 0
        self._initial_window_height = None
        self._copy_text = None
        self._job = None
        self._stop_event = None
        self._startup_timer = None
        self._process_failed = False
        self._stop_timer = None
        self._monitor_thread = None
        self._closed = False
        self._state = "idle"
        self._reset_session()
        self._adaptive = False
        self._client_sockets = set()
        self._logs = deque(maxlen=120)
        self._decoder_info = self._graphics_info = None
        self._drop = None
        self._last_receipt = None
        self._drop_exit = None
        self._drop_options = Preferences(self._data)
        self._drop_selection = None
        self._drop_revision = 0
        self._selection_lock = Lock()
        self._drop_status = ""
        self._settings = {
            "native_airdrop": False,
            "name": "Apple Cast", "engine": "", "window_corners": "default",
            "quality": "1440p", "decoder": "gpu", "audio": "wasapi2", "audio_compat": False, "lossless": False, "adaptive": True,
        }
        for filename in ("settings.json", "settings.json.bak"):
            try:
                saved = json.loads((self._data / filename).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(saved, dict):
                values = {key: saved[key] for key, default in self._settings.items()
                          if type(saved.get(key)) is type(default)}
                if values:
                    self._settings.update(values)
                    break
        for key, options in (("quality", VIDEO_MODES), ("decoder", DECODER_RANKS), ("audio", AUDIO_SINKS)):
            selected = self._settings[key]
            prefix = {"decoder": "gpu:", "audio": "endpoint:"}.get(key)
            if selected not in options and not (prefix and selected.startswith(prefix)):
                self._settings[key] = next(iter(options)) if key != "quality" else "1440p"

    def set_airdrop(self, enabled):
        with self._lock:
            if type(enabled) is not bool or self._closed or self._process is not None:
                return self._settings["native_airdrop"]
            self._save_settings(dict(self._settings, native_airdrop=enabled))
            self._drop_status = ""
            return enabled

    def open_airdrop_setup(self):
        # The menu starts unelevated. Installing requires a separate choice and UAC.
        with self._lock:
            if self._closed or self._process is not None or self._state in ("starting", "running", "stopping"):
                return False
        menu = self._root / "tools" / "AirDrop.cmd"
        try:
            if not menu.is_file():
                return False
            os.startfile(str(menu), cwd=str(menu.parent))
            return True
        except OSError:
            return False

    def open_airdrop_folder(self):
        # No caller-supplied path or file name ever goes to the Windows shell.
        try:
            os.startfile(str(airdrop.inbox(self._drop_options.folder)), "explore")
            return True
        except OSError:
            return False

    def _choose_drop_folder(self, path):
        # The engine reports a canonical path in its settings reply.
        # Resolve junctions before sending, outside both service locks.
        try:
            path = path.resolve(strict=True)
            if not path.is_dir():
                return False
        except (OSError, RuntimeError, ValueError):
            return False
        drop = self._drop
        if drop and not drop.finished.is_set() and not drop.set_folder(path):
            return False
        try:
            self._drop_options.save(path)
            return True
        except (ValueError, OSError):
            if drop:
                drop.stop()
            return False

    def _begin_drop_selection(self):
        # Invalidate the old token before a potentially slow filesystem check.
        with self._selection_lock:
            self._drop_revision += 1
            self._drop_selection = None
            return self._drop_revision

    def _stage_files(self, paths, revision=None):
        if revision is None:
            revision = self._begin_drop_selection()
        if not paths or len(paths) > 100:
            return None
        try:
            files = tuple(Path(f) for f in paths)
            if any(not f.is_absolute() or not f.is_file() for f in files):
                return None
        except (OSError, TypeError, ValueError):
            return None
        token = uuid4().hex
        with self._selection_lock:
            if self._closed or revision != self._drop_revision:
                return None
            self._drop_selection = (token, files)
        return dict(token=token, names=[p.name for p in files])

    def discard_airdrop_files(self, token):
        with self._selection_lock:
            if self._drop_selection and self._drop_selection[0] == token:
                self._drop_selection = None

    def send_airdrop(self, target, token):
        with self._lock, self._selection_lock:
            selection = self._drop_selection
            drop = self._drop
            if not drop or not selection or selection[0] != token or self._state != "running":
                return False
            if not drop.send_files(target, [str(p) for p in selection[1]]):
                return False
            self._drop_selection = None
            return True

    def cancel_airdrop_send(self, key):
        drop = self._drop
        return bool(drop and isinstance(key, str) and drop.cancel_send(key))

    def look_airdrop(self, on):
        drop = self._drop
        return bool(drop and drop.look(on is True))

    def refresh_airdrop(self):
        drop = self._drop
        return bool(drop and drop.refresh_search())

    def forget_airdrop(self):
        drop = self._drop
        if drop:
            drop.forget()

    def airdrop_panel(self):
        drop = self._drop
        info = drop.dashboard() if drop else {}
        if self._state != "running" or drop is not self._drop:
            info.pop("offer", None)
        return dict(folder=str(self._drop_options.folder), **info)

    def remember_airdrop(self, token):
        drop = self._drop
        return bool(drop and drop.answer(token, True, True))

    def answer_airdrop(self, token, accept):
        drop = self._drop
        return bool(drop and drop.answer(token, accept))

    def _stop_drop(self):
        drop, self._drop = self._drop, None
        if drop:
            self._drop_exit = drop.finished
            drop.stop()
            self._last_receipt = drop.snapshot()[2] or self._last_receipt

    def set_window_corners(self, style):
        if style not in ("default", "iphone", "auto"):
            return {"error": "无效的窗口圆角选项。"}
        with self._lock:
            try:
                self._save_settings(dict(self._settings, window_corners=style))
            except OSError as error:
                return {"error": str(error)}
            self._apply_window_corners()
        return {"error": ""}

    def _apply_window_corners(self):
        if not self._video_handle or self._process is None:
            return
        user32 = ctypes.windll.user32
        owner = wintypes.DWORD()
        handle = wintypes.HWND(self._video_handle)
        user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value == self._process.pid:
            user32.PostMessageW(handle, 0x800A, {"default": 0, "iphone": 1, "auto": 2}.get(self._settings["window_corners"], 0), 0)

    def _engine(self, setting):
        if setting:
            path = Path(setting)
            if path.is_absolute() and path.name.lower() in ("uxplay.exe", "uxplay-frameless.exe", "uxplay-animated.exe") and path.is_file():
                return path
            return None
        candidates = [
            self._root / "runtime" / "msys64" / "ucrt64" / "bin" / "uxplay-animated.exe",
            self._root / "runtime" / "msys64" / "ucrt64" / "bin" / "uxplay-frameless.exe",
            self._root / "runtime" / "uxplay" / "uxplay.exe",
            self._root / "runtime" / "msys64" / "ucrt64" / "bin" / "uxplay.exe",
            Path(r"C:\msys64\ucrt64\bin\uxplay.exe"),
            Path(r"C:\msys64\mingw64\bin\uxplay.exe"),
            Path(r"C:\msys64\clangarm64\bin\uxplay.exe"),
        ]
        found = shutil.which("uxplay.exe")
        if found:
            candidates.append(Path(found))
        return next((path for path in candidates if path.is_file()), None)

    def refresh_devices(self, engine=""):
        path = self._engine(engine.strip().strip('"'))
        if path is None:
            return {"gpus": [], "audio": [], "cpu": processor_name(), "errors": ["找不到 UxPlay 引擎。"]}
        devices = find_devices(path)
        return {
            "gpus": [{"id": f"gpu:{name}", "name": name} for name in devices["gpus"]],
            "audio": [{"id": f"endpoint:{key}", "name": name} for key, name in devices["audio"].items()],
            "cpu": devices["cpu"],
            "errors": devices["errors"],
        }

    def status(self):
        with self._lock:
            engine = self._engine(self._settings["engine"])
            state, offer, receipt = self._drop.snapshot() if self._drop else (self._drop_status, None, None)
            return {
                "settings": dict(self._settings),
                "running_settings": dict(self._running_settings) if self._process is not None else None,
                "state": self._state,
                "drop_offer": offer if self._state == "running" else None,
                "drop_receipt": receipt or self._last_receipt,
                "drop_status": state if self._state == "running" else "",
                "session_mode": self._session_mode,
                "audio_codec": self._audio_codec,
                "video_size": self._video_size,
                "video_paused": self._video_paused,
                "adaptive": self._adaptive,
                "engine": str(engine) if engine else "",
                "logs": list(self._logs),
                "hardware": self._hardware_summary(),
            }

    def _hardware_summary(self):
        if self._session_mode == "lossless" or (
            (self._running_settings or self._settings)["lossless"] and not self._adaptive and self._state != "idle"
        ):
            return {"state": "off", "text": "GPU 加速：未启用（仅音频模式）｜CPU：网络、音频解码"}
        decoder = self._decoder_info
        graphics = self._graphics_info
        hw_decode = bool(decoder and decoder["hardware"])
        hw_render = bool(graphics and graphics["hardware"])
        if hw_decode or hw_render:
            state, title = "on", "GPU 加速：已生效"
        elif decoder and graphics:
            state, title = "off", "GPU 加速：未启用"
        else:
            state, title = "pending", "GPU 加速：等待实际画面确认"

        devices = {
            entry["luid"]: entry["adapter"]
            for entry in (decoder, graphics)
            if entry and entry["hardware"] and entry["luid"] != "0"
        }
        total = max((entry["total"] for entry in (decoder, graphics) if entry), default=0)
        if devices:
            names = "、".join(name for name in devices.values() if name) or "型号待确认"
            count = f"{len(devices)} 块" if not hw_decode or decoder["luid"] != "0" else "待确认"
            title += f"｜GPU：{names}（使用 {count}，系统检测到 {total} 块）"
        elif total:
            title += f"｜系统检测到 {total} 块 GPU"

        if decoder:
            memory = decoder["memory"]
            memory = "系统内存（RAM）" if memory.lower() in ("system", "systemmemory") else f"GPU 纹理（{memory}）"
            title += f'｜视频解码：{"GPU" if hw_decode else "CPU"} · {decoder["codec"]}｜解码帧：{memory}'
        if graphics:
            title += f'｜渲染：{"GPU" if hw_render else "软件"}'
            if hw_render:
                title += "，显卡独立显存容量 " + str(graphics["vram"]) + " MiB" if graphics["vram"] else "，共享系统内存"
        if decoder or graphics:
            title += "｜CPU：网络、音频" + ("、视频软解" if decoder and not hw_decode else "")
        return {"state": state, "text": title}

    def _read_hardware_line(self, line):
        fields = line.split("\t")
        try:
            if len(fields) == 7 and fields[0] == "Apple Cast decoder":
                _, codec, hardware, memory, luid, total, name = fields
                self._decoder_info = {
                    "codec": codec, "hardware": hardware == "1", "memory": memory,
                    "luid": luid, "total": int(total), "adapter": name,
                }
                return True
            if len(fields) == 6 and fields[0] == "Apple Cast graphics":
                _, luid, total, name, hardware, vram = fields
                self._graphics_info = {
                    "luid": luid, "total": int(total), "adapter": name,
                    "hardware": hardware == "1", "vram": int(vram),
                }
                return True
        except ValueError:
            pass
        return False

    def feed_markup(self):
        return self._feed_guard.markup()

    def repair_feed(self):
        return self._feed_guard.restore()

    def feed_codes(self):
        if not self._feed_guard.intact():
            return None
        from .feed.qr import qr_data_uri

        codes = {key: qr_data_uri(key) for key in ("wx", "zfb")}
        return codes if all(codes.values()) else None

    def copy_author_email(self):
        if self._copy_text is None:
            return False
        try:
            self._copy_text("svip1321@gmail.com")
        except Exception:
            return False
        return True

    def copy_logs(self):
        with self._lock:
            content = "\n".join((self._hardware_summary()["text"], *self._logs)) if self._logs else ""
        if not content:
            return {"error": "暂无日志可复制。"}
        try:
            if self._copy_text is None:
                raise RuntimeError("剪贴板尚未就绪")
            self._copy_text(content)
        except Exception:
            return {"error": "复制失败，可以选中日志后按 Ctrl+C。"}
        return {"error": ""}

    @staticmethod
    def _apply_engine_update(path):
        update = path.with_suffix(".next")
        if not update.is_file():
            return ""
        kernel = ctypes.windll.kernel32
        kernel.GetBinaryTypeW.argtypes = (wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD))
        binary_type = wintypes.DWORD()
        if not kernel.GetBinaryTypeW(str(update), ctypes.byref(binary_type)) or binary_type.value not in (0, 6):
            return "暂存引擎文件无效，继续使用现有引擎。"
        previous = path.with_suffix(".previous")
        pending_backup = path.with_suffix(".previous.tmp")
        try:
            shutil.copyfile(path, pending_backup)
            pending_backup.replace(previous)
            update.replace(path)
        finally:
            pending_backup.unlink(missing_ok=True)
        return ""

    def _save_settings(self, settings):
        self._data.mkdir(exist_ok=True)
        encoded = json.dumps(settings, ensure_ascii=False, indent=2)
        pending = self._data / "settings.tmp"
        try:
            for filename in ("settings.json", "settings.json.bak"):
                target = self._data / filename
                try:
                    current = target.read_text(encoding="utf-8")
                except (OSError, ValueError):
                    current = None
                if current != encoded:
                    pending.write_text(encoded, encoding="utf-8")
                    pending.replace(target)
                if filename == "settings.json":
                    self._settings = settings
        finally:
            try:
                pending.unlink(missing_ok=True)
            except OSError:
                pass

    def play_next_session_notice(self):
        try:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except (RuntimeError, OSError):
            pass

    def save_settings(self, name, quality, decoder, audio, audio_compat, lossless, adaptive):
        with self._lock:
            if self._closed:
                return {"error": "", "saved": False}
            name = name.strip()
            if not self._valid_name(name):
                return {"error": "", "saved": False}
            if quality not in VIDEO_MODES or not (
                decoder in DECODER_RANKS or decoder.startswith("gpu:")
            ) or not (audio in AUDIO_SINKS or audio.startswith("endpoint:")):
                return {"error": "", "saved": False}
            settings = dict(
                self._settings, name=name, engine="", quality=quality, decoder=decoder,
                audio=audio, audio_compat=bool(audio_compat), lossless=bool(lossless),
                adaptive=bool(adaptive),
            )
            try:
                self._save_settings(settings)
            except OSError as error:
                return {"error": str(error)}
            return {"error": "", "saved": True}

    @staticmethod
    def _valid_name(name):
        return (1 <= len(name.encode("utf-8")) <= 50 and not name.startswith("-")
                and not name.endswith(chr(92)) and chr(34) not in name and name.isprintable())

    def start(self, name, engine, quality="1440p", decoder="gpu", audio="wasapi2", audio_compat=False, lossless=False, reduce_motion=False, adaptive=False):
        with self._lock:
            if self._closed or self._process is not None:
                return {"error": "接收服务正在运行或退出。"}
            name = name.strip()
            if not self._valid_name(name):
                return {"error": "请输入 1 至 50 个 UTF-8 字节的设备名称。请去掉双引号、开头的短横线或结尾的反斜杠。"}
            engine = engine.strip().strip('"')
            path = self._engine(engine)
            if path is None:
                return {"error": "找不到 uxplay.exe。请运行 tools\\setup-engine.cmd，或填写已有程序的完整路径。"}

            engine_notice = ""
            if path.name.lower() == "uxplay-animated.exe":
                try:
                    engine_notice = self._apply_engine_update(path)
                except OSError as error:
                    if not path.is_file():
                        return {"error": f"新版接收引擎安装失败，现有引擎不可用：{error}"}
                    engine_notice = f"暂存引擎未能安装，本次继续使用现有引擎：{error}"

            if quality not in VIDEO_MODES or not isinstance(decoder, str) or not isinstance(audio, str):
                return {"error": "画质、解码或音频设置无效。"}
            preferred_lossless = bool(lossless)
            lossless = preferred_lossless and not adaptive
            gpu = decoder.removeprefix("gpu:") if decoder.startswith("gpu:") and not lossless else ""
            endpoint = audio.removeprefix("endpoint:") if audio.startswith("endpoint:") else ""
            if gpu or endpoint:
                # Devices may have been disconnected since the menu was populated.
                devices = find_devices(path)
            device_error = ""
            if gpu and gpu not in devices["gpus"]:
                device_error = "所选 GPU 当前不可用，请刷新设备列表。"
            elif endpoint and endpoint not in devices["audio"]:
                device_error = "所选音频设备当前不可用，请刷新设备列表。"
            if device_error:
                try:
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                except (RuntimeError, OSError):
                    pass
                return {"error": device_error, "device_unavailable": "硬件加速" if "GPU" in device_error else "声音输出"}
            if not lossless and not gpu and decoder not in DECODER_RANKS:
                return {"error": "请选择有效的视频解码设备。"}
            if not endpoint and audio not in AUDIO_SINKS:
                return {"error": "请选择有效的声音输出设备。"}

            sink = f"wasapi2sink device={endpoint}" if endpoint else AUDIO_SINKS[audio]
            audio_label = devices["audio"][endpoint] if endpoint else sink
            if endpoint or audio == "wasapi2":
                sink += " low-latency=true"
            rank = selected_gpu_ranks(devices["gpus"], gpu) if gpu else DECODER_RANKS.get(decoder, DECODER_RANKS["gpu"])
            settings = {
                "native_airdrop": self._settings["native_airdrop"],
                "name": name, "engine": engine, "window_corners": self._settings["window_corners"],
                "quality": quality, "decoder": decoder, "audio": audio, "audio_compat": bool(audio_compat),
                "lossless": preferred_lossless, "adaptive": bool(adaptive),
            }
            command = [str(path)]
            env = os.environ.copy()
            env["APPLE_CAST_WINDOW_CORNERS"] = settings["window_corners"]
            env["PATH"] = str(path.parent) + os.pathsep + env.get("PATH", "")
            env.setdefault("GST_DEBUG", "basesrc:2")
            env.setdefault("GST_DEBUG_NO_COLOR", "1")
            env["GST_PLUGIN_FEATURE_RANK"] = rank
            if gpu:
                env["APPLE_CAST_GPU_NAME"] = gpu
            frameless = not lossless and path.name.lower() in ("uxplay-frameless.exe", "uxplay-animated.exe")
            if frameless:
                env["APPLE_CAST_FRAMELESS"] = "1"
                if self._initial_window_height is not None:
                    env["APPLE_CAST_PORTRAIT_HEIGHT"] = str(self._initial_window_height)
                if decoder == "gpu" and path.name.lower() == "uxplay-animated.exe":
                    env["GST_PLUGIN_FEATURE_RANK"] += ",d3d12h264dec:520,d3d12h265dec:520"
                if reduce_motion: env["APPLE_CAST_REDUCE_MOTION"] = "1"
            self._logs.clear()
            if engine_notice:
                self._logs.append(engine_notice)
            self._reset_session()
            self._client_sockets.clear()
            self._decoder_info = self._graphics_info = None
            options = [f'n "{name}"', "nh", f'as "{sink}"', "vol 0.8"]
            if lossless:
                options.extend(("vs 0", "async no"))
                self._logs.append("无损音频模式：从苹果设备的音频 AirPlay 菜单连接，日志将显示实际编码。")
            else:
                resolution, fps = VIDEO_MODES[quality]
                self._logs.append(f"已请求 {quality} / {fps} fps，音频输出 {audio_label}")
                video_sink = 'vs "d3d11videosink sampling-method=anisotropic force-aspect-ratio=false"' if frameless else "vs d3d11videosink"
                options.extend((f"s {resolution}@{fps}", f"fps {fps}", video_sink))
                if audio_compat:
                    options.append("vsync no")
                    self._logs.append("声音兼容模式：按到达顺序播放，不等待发送端时间戳。")
                if quality != "1080p":
                    options.append("h265")
            stop_event = None
            try:
                if path.name.lower() == "uxplay-animated.exe":
                    event_name = f"Local\\AppleCastStop-{uuid4()}"
                    stop_event = create_event(event_name, manual_reset=True)
                    env["APPLE_CAST_STOP_EVENT"] = event_name
                self._data.mkdir(exist_ok=True)
                rc = self._data / "uxplay.rc"
                rc.write_text("\n".join(options) + "\n", encoding="utf-8")
                env["UXPLAYRC"] = "uxplay.rc"
                self._save_settings(settings)
                process = subprocess.Popen(
                    command, cwd=self._data, env=env, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace",
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            except (OSError, ValueError) as error:
                if stop_event is not None:
                    _winapi.CloseHandle(stop_event)
                self._state = "error"
                return {"error": str(error)}
            self._stop_event = stop_event
            self._job = ReceiverJob(process)
            self._running_settings = settings.copy()
            self._process = process
            self._adaptive = bool(adaptive)
            self._drop_status = ""
            self._state = "starting"
            self._process_failed = False
            self._startup_timer = Timer(30, self._startup_timeout, args=(process,))
            self._startup_timer.daemon = True
            self._startup_timer.start()
            self._monitor_thread = Thread(target=self._monitor, args=(process, path.name.lower() == "uxplay-animated.exe"), daemon=True)
            self._monitor_thread.start()
            Thread(target=self._release_job_on_exit, args=(process,), daemon=True).start()
            if not self._job.attached:
                error = "无法启用 Windows 进程回收保护，已请求停止接收引擎。"
                self._logs.append(error)
                self._process_failed = True
                self._terminate(process)
                return {"error": error}
            return {"error": ""}

    def _reset_session(self):
        self._session_mode = None
        self._audio_codec = None
        self._video_size = None
        self._video_paused = False

    def _read_session_line(self, line):
        accepted = re.match(r"Accepted IPv[46] client on socket (\d+),", line)
        if accepted:
            self._client_sockets.add(accepted[1])
            return

        closed = re.match(r"Connection closed on socket (\d+)$", line)
        if closed:
            self._client_sockets.discard(closed[1])
            if not self._client_sockets:
                self._reset_session()
            return

        if line == "Apple Cast: mirror ended; receiver still advertising":
            if self._session_mode == "mirror" or self._video_paused:
                self._reset_session()
            return

        audio = re.match(r"ct=(\d+) spf=\d+ usingScreen=([01])\b", line)
        if audio:
            codec = {"8": "AAC-ELD", "2": "ALAC", "4": "AAC-LC", "1": "PCM"}.get(audio[1])
            if audio[2] == "1":
                self._session_mode = "mirror"
            else:
                self._reset_session()
                if codec == "ALAC":
                    self._session_mode = "lossless"
            self._audio_codec = codec
            return

        format_line = re.match(r"(?:start|changed) audio connection, format (ALAC|AAC-ELD|AAC-LC|PCM)\b", line)
        if format_line:
            self._audio_codec = format_line[1]
            return

        if line == "raop_rtp_mirror starting mirroring":
            if self._session_mode != "mirror" and not self._video_paused:
                self._reset_session()
            self._session_mode = "mirror"
            return
        size = re.fullmatch(r"Apple Cast video: (\d+) x (\d+) pixels", line)
        if size:
            self._session_mode = "mirror"
            self._video_size = [int(size[1]), int(size[2])]
            self._video_paused = False
        elif self._session_mode == "mirror":
            if line.startswith("Apple Cast video paused:"):
                self._video_paused = True
            elif line.startswith("Apple Cast video resumed:"):
                self._video_paused = False

    def _release_job_on_exit(self, process):
        # Descendants can keep stdout open after the engine has exited.
        process.wait()
        with self._lock:
            if self._process is process:
                self._job.close()

    def _monitor(self, process, waiting_for_discovery):
        log_path = self._data / "receiver.log"
        mode = "w"
        try:
            if log_path.is_file():
                log_path.replace(log_path.with_suffix(".log.previous"))
        except OSError:
            # If the previous log is open elsewhere, retain both runs in the current log.
            mode = "a"
        try:
            log = log_path.open(mode, encoding="utf-8", buffering=1)
        except OSError:
            log = None
        try:
            with process.stdout:
                for line in process.stdout:
                    line = line.rstrip("\r\n")
                    if not line:
                        continue
                    if log is not None and any(
                        key in line.casefold() for key in ("audio", "ntp_time", "server socket", "discovery registered", "accepted ipv", "connection closed", "apple cast video", "apple cast window:", "stream reset", "lost connection", "listener stopped", "listening port", "stopping reception", "reception stopped", "mdns", "dnssd")
                    ):
                        try:
                            log.write(line[-2000:] + "\n")
                        except OSError:
                            try:
                                log.close()
                            except OSError:
                                pass
                            log = None
                    with self._lock:
                        if self._read_hardware_line(line):
                            if log is not None:
                                try:
                                    log.write(self._hardware_summary()["text"] + "\n")
                                except OSError:
                                    try:
                                        log.close()
                                    except OSError:
                                        pass
                                    log = None
                            continue
                        _, separator, handle = line.partition("Apple Cast window handle: ")
                        if separator and handle.isdecimal():
                            self._video_handle = int(handle)
                            self._apply_window_corners()
                            continue
                        self._read_session_line(line)
                        self._logs.append(line[-1000:])
                        if line in ("Apple Cast: stopping reception", "Apple Cast: reception stopped; starting close animation"):
                            self._state = "stopping"
                            self._stop_drop()
                            self._arm_stop_timeout(process)
                        if line == "Apple Cast: stop requested from video window":
                            self._stop_drop()
                            self._terminate(process)
                        if line == "Apple Cast: opening listener and registering discovery":
                            waiting_for_discovery = True
                        if self._state == "starting" and (
                            line == "Apple Cast: discovery registered" or
                            (not waiting_for_discovery and "Initialized server socket" in line)
                        ):
                            self._cancel_startup_timer()
                            self._state = "running"
                            if self._running_settings.get("native_airdrop"):
                                self._drop_status = "checking"
                                try:
                                    self._drop = airdrop.Drop(
                                        self._root, self._data, self._running_settings["name"],
                                        self._drop_options.folder,
                                    )
                                    Thread(target=self._drop.run, name="AppleCast-AirDrop", daemon=True).start()
                                except (RuntimeError, OSError):
                                    self._drop = None
                                    self._drop_status = "failed"
        except (OSError, ValueError) as error:
            with self._lock:
                self._logs.append(f"接收引擎日志管道异常：{error}")
                self._process_failed = True
                self._terminate(process)
        code = process.wait()
        exit_line = f"UxPlay \u5df2\u9000\u51fa\uff08\u4ee3\u7801 {code} / 0x{code & 0xffffffff:08X}\uff09"
        if log is not None:
            try:
                log.write(exit_line + "\n")
            except OSError:
                pass
            finally:
                try:
                    log.close()
                except OSError:
                    pass
        with self._lock:
            self._logs.append(exit_line)
            self._adaptive = False
            self._reset_session()
            self._client_sockets.clear()
            # Windows fault statuses (such as 0xC0000005) are fatal even during shutdown.
            fault_status = code & 0xC0000000 == 0xC0000000
            stopped = self._state == "stopping" and not self._process_failed and not fault_status
            self._state = "idle" if stopped else "error"
            self._cancel_startup_timer()
            if self._stop_timer is not None:
                self._stop_timer.cancel()
                self._stop_timer = None
            self._job.close()
            if self._stop_event is not None:
                _winapi.CloseHandle(self._stop_event)
                self._stop_event = None
            self._job = None
            if self._drop is not None:
                self._stop_drop()
            self._process = None
            self._running_settings = None
            self._monitor_thread = None
            self._video_handle = 0

    def _cancel_startup_timer(self):
        if self._startup_timer is not None:
            self._startup_timer.cancel()
            self._startup_timer = None

    def _startup_timeout(self, process):
        with self._lock:
            if self._process is process and self._state == "starting" and process.poll() is None:
                self._logs.append("UxPlay 启动超时，已请求回收接收引擎。")
                self._process_failed = True
                self._terminate(process)

    def _arm_stop_timeout(self, process):
        if self._stop_timer is None:
            self._stop_timer = Timer(8, self._terminate, args=(process,))
            self._stop_timer.daemon = True
            self._stop_timer.start()

    def _terminate(self, process):
        with self._lock:
            if self._process is process and process.poll() is None:
                self._state = "stopping"
                if not self._job.close():
                    try:
                        subprocess.run(
                            ["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=subprocess.CREATE_NO_WINDOW, timeout=1, check=True,
                        )
                    except (OSError, subprocess.SubprocessError):
                        if process.poll() is None:
                            try:
                                process.terminate()
                            except OSError as error:
                                if process.poll() is None:
                                    self._logs.append(f"接收引擎强制退出失败：{error}")

    def stop(self, play_sound=False):
        with self._lock:
            process = self._process
            if process is None or process.poll() is not None or self._state == "stopping":
                return {"error": "", "requested": False}
            self._state = "stopping"
            self._stop_drop()
            self._cancel_startup_timer()
            self._arm_stop_timeout(process)
            user32 = ctypes.windll.user32
            owner = wintypes.DWORD()
            handle = wintypes.HWND(self._video_handle)
            user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
            requested = owner.value == process.pid and user32.PostMessageW(handle, 0x0010, 0, 0)
            if not requested and self._stop_event is not None:
                try:
                    _winapi.SetEvent(self._stop_event)
                    requested = True
                except OSError:
                    pass
            if not requested:
                self._terminate(process)
        if play_sound is True:
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except RuntimeError:
                pass
        return {"error": "", "requested": True}

    def _close(self):
        with self._lock:
            self._closed = True
            drop = self._drop
            self._stop_drop()
            process = self._process
            monitor = self._monitor_thread
            self.stop()
        if process is not None:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._terminate(process)
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    with self._lock:
                        self._logs.append("关闭时接收引擎仍未退出。")
        if monitor is not None:
            monitor.join(timeout=2)
        if self._drop_exit is not None:
            self._drop_exit.wait(timeout=12)
