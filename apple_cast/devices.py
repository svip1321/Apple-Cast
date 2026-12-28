from concurrent.futures import ThreadPoolExecutor
import os
import re
import subprocess
import winreg


HARDWARE_DECODER = re.compile(
    r"^d3d1[12]:\s+(d3d1[12]h26[45](?:device\d+)?dec):\s+"
    r"Direct3D1[12]/DXVA H\.26[45] (.+) Decoder\s*$", re.MULTILINE
)
ENDPOINT = re.compile(r"\{0\.0\.0\.00000000\}\.\{[0-9a-fA-F-]{36}\}")


def run_gstreamer(engine, executable, *args):
    env = dict(os.environ, GST_DEBUG_NO_COLOR="1")
    env["PATH"] = str(engine.parent) + os.pathsep + env.get("PATH", "")
    return subprocess.run(
        [str(engine.with_name(executable)), *args], env=env, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=12, check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ).stdout


def processor_name():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    except OSError:
        return "系统 CPU"


def _scan(engine, executable, *args):
    try:
        return run_gstreamer(engine, executable, *args), True
    except subprocess.TimeoutExpired as error:
        output = error.stdout or b""
        return output.decode("utf-8", errors="replace") if isinstance(output, bytes) else output, False
    except (OSError, subprocess.SubprocessError):
        return "", False


def find_devices(engine):
    result = {"gpus": {}, "audio": {}, "cpu": processor_name(), "errors": []}
    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="apple-cast-device") as pool:
        video = pool.submit(_scan, engine, "gst-inspect-1.0.exe")
        audio = pool.submit(_scan, engine, "gst-device-monitor-1.0.exe", "Audio/Sink")
        features, video_complete = video.result()
        endpoints, audio_complete = audio.result()

    for decoder, name in HARDWARE_DECODER.findall(features):
        result["gpus"].setdefault(name.strip(), []).append(decoder)
    if not video_complete:
        result["errors"].append("无法读取硬件解码器列表。")

    for block in endpoints.split("Device found:"):
        name = re.search(r"^[ \t]*name[ \t]*:[ \t]*(.+)$", block, re.MULTILINE)
        endpoint = re.search(r"^\s*device\.id\s*=\s*(\S+)", block, re.MULTILINE)
        provider = re.search(r'^\s*device\.api\s*=\s*"?wasapi2"?\s*$', block, re.MULTILINE)
        key = endpoint[1].strip('"').lower() if endpoint else ""
        if name and provider and ENDPOINT.fullmatch(key):
            result["audio"][key] = name[1].strip()
    if not audio_complete:
        result["errors"].append("无法读取 Windows 播放设备列表。")
    return result


def selected_gpu_ranks(gpus, selected):
    all_decoders = {item for group in gpus.values() for item in group}
    ranks = {item: 0 for item in all_decoders}
    for item in gpus[selected]:
        ranks[item] = 800 if item.startswith("d3d12") else 700
    ranks.update(avdec_h264=256, avdec_h265=256)
    return ",".join(f"{name}:{rank}" for name, rank in sorted(ranks.items()))
