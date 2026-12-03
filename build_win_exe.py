import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parent
RUNTIME = Path("runtime/msys64/ucrt64")
ENGINE = "uxplay-animated.exe"
TOOLS = ("gst-inspect-1.0.exe", "gst-device-monitor-1.0.exe")
APP_NAME = "AppleCast"
COMPONENTS = "components"


def run(args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def verify_source(root):
    required = (
        "main.pyw", "requirements.txt", "apple_cast_logo_n.png", "uxplay-animated.png",
        "apple_cast/web/index.html", RUNTIME / "bin" / ENGINE,
        *(RUNTIME / "bin" / tool for tool in TOOLS),
        RUNTIME / "libexec/gstreamer-1.0/gst-plugin-scanner.exe",
    )
    for name in required:
        path = root / name
        if not path.is_file():
            raise FileNotFoundError(path)
    from apple_cast.feed_guard import FeedGuard
    if not FeedGuard(root / "apple_cast").intact():
        raise ValueError("Restore the original feed assets in Apple Cast before building.")


def build_icon(png, ico):
    data = png.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or struct.unpack_from(">II", data, 16) != (256, 256):
        raise ValueError("apple_cast_logo_n.png must be a 256 x 256 PNG.")
    ico.write_bytes(struct.pack("<HHHBBBBHHII", 0, 1, 1, 0, 0, 0, 0, 1, 32, len(data), 22) + data)


def embed_engine_icon(engine, png, scratch):
    ico = scratch / "uxplay-animated.ico"
    build_icon(png, ico)
    pixels = ico.read_bytes()[22:]
    # RT_GROUP_ICON refers to RT_ICON resource 1, containing the PNG image.
    group = struct.pack("<HHHBBBBHHIH", 0, 1, 1, 0, 0, 0, 0, 1, 32, len(pixels), 1)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    begin = kernel.BeginUpdateResourceW
    begin.argtypes = (wintypes.LPCWSTR, wintypes.BOOL)
    begin.restype = wintypes.HANDLE
    update = kernel.UpdateResourceW
    update.argtypes = (wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                       wintypes.WORD, ctypes.c_void_p, wintypes.DWORD)
    update.restype = wintypes.BOOL
    end = kernel.EndUpdateResourceW
    end.argtypes = (wintypes.HANDLE, wintypes.BOOL)
    end.restype = wintypes.BOOL

    handle = begin(str(engine), False)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        for resource_type, data in ((3, pixels), (14, group)):
            buffer = ctypes.create_string_buffer(data)
            if not update(handle, resource_type, 1, 0, buffer, len(data)):
                raise ctypes.WinError(ctypes.get_last_error())
    except BaseException:
        end(handle, True)
        raise
    if not end(handle, False):
        raise ctypes.WinError(ctypes.get_last_error())


def copy_runtime(root, result):
    src, dst = root / RUNTIME, result / RUNTIME
    (dst / "bin").mkdir(parents=True)
    for dll in (src / "bin").glob("*.dll"):
        shutil.copy2(dll, dst / "bin")
    for name in (ENGINE, "uxplay.exe", "uxplay-frameless.exe", *TOOLS):
        path = src / "bin" / name
        if path.is_file():
            shutil.copy2(path, dst / "bin")
    for folder in (
        "lib/gstreamer-1.0", "libexec/gstreamer-1.0", "share/gstreamer-1.0",
        "share/gst-plugins-base", "share/glib-2.0/schemas", "share/licenses",
    ):
        if (src / folder).is_dir():
            shutil.copytree(src / folder, dst / folder)
    notices = result / "licenses"
    notices.mkdir(exist_ok=True)
    upstream = root / "runtime/source/FDH2-UxPlay-fbd040e"
    for source, name in (
        (root / "AppleCast-LICENSE.txt", "AppleCast-LICENSE.txt"),
        (upstream / "LICENSE", "UxPlay-LICENSE.txt"),
        (upstream / "lib/playfair/LICENSE.md", "PlayFair-LICENSE.md"),
        (upstream / "lib/llhttp/LICENSE-MIT", "llhttp-LICENSE-MIT.txt"),
    ):
        shutil.copy2(source, notices / name)
    (result / "data").mkdir()
    window_size = root / "data/video-window.json"
    if window_size.is_file():
        shutil.copy2(window_size, result / "data")


def verify_layout(result):
    components = result / COMPONENTS
    required = (
        components / "base_library.zip",
        components / "apple_cast/web/index.html",
        components / "apple_cast/feed/qr.py",
        result / RUNTIME / "bin" / ENGINE,
        result / "data",
        result / "licenses/AppleCast-LICENSE.txt",
        result / "licenses/UxPlay-LICENSE.txt",
    )
    for path in required:
        if not path.exists():
            raise FileNotFoundError(path)
    from apple_cast.feed_guard import FeedGuard
    if not FeedGuard(components / "apple_cast").intact():
        raise ValueError("Packaged feed assets are incomplete or damaged.")
    for name in ("python315.dll", "_tkinter.pyd"):
        if not (components / name).is_file():
            raise FileNotFoundError(components / name)
    for name in ("Python.Runtime.dll", "Microsoft.Web.WebView2.Core.dll",
                 "Microsoft.Web.WebView2.WinForms.dll"):
        if not any(components.rglob(name)):
            raise FileNotFoundError(f"Packaged component missing: {name}")
    loose = [path.name for path in result.iterdir()
             if not path.is_dir() and path.name != APP_NAME + ".exe"]
    if loose:
        raise RuntimeError("Unexpected files in win_exe root: " + ", ".join(loose))


def smoke_runtime(result, scratch):
    runtime = result / RUNTIME
    bin_dir = runtime / "bin"
    env = os.environ.copy()
    env.update(
        PATH=str(bin_dir) + os.pathsep + str(Path(os.environ["SystemRoot"]) / "System32"),
        GST_PLUGIN_PATH="",
        GST_PLUGIN_PATH_1_0="",
        GST_PLUGIN_SYSTEM_PATH_1_0=str(runtime / "lib/gstreamer-1.0"),
        GST_PLUGIN_SCANNER=str(runtime / "libexec/gstreamer-1.0/gst-plugin-scanner.exe"),
        GST_REGISTRY=str(scratch / "gst-smoke-registry.bin"),
    )
    run([bin_dir / ENGINE, "-v"], env=env, cwd=result, timeout=45)
    run([bin_dir / TOOLS[0], "--version"], env=env, cwd=result, timeout=45)
    for plugin in ("d3d11videosink", "d3d12swapchainsink", "directsoundsink", "wasapi2sink",
                   "avdec_h264", "avdec_h265", "h264parse", "h265parse"):
        run([bin_dir / TOOLS[0], plugin], env=env, cwd=result, timeout=90, stdout=subprocess.DEVNULL)
    run([bin_dir / TOOLS[1], "--version"], env=env, cwd=result, timeout=45)


def publish(result, destination):
    previous = None
    if destination.exists():
        previous = destination.with_name(f"win_exe.previous-{uuid.uuid4().hex[:8]}")
        destination.rename(previous)
    try:
        result.rename(destination)
    except OSError:
        if previous is not None:
            previous.rename(destination)
        raise
    if previous is not None:
        print(f"Previous build saved at: {previous}")


def main():
    if os.name != "nt" or sys.version_info[:2] != (3, 15) or struct.calcsize("P") != 8:
        raise RuntimeError("Use 64-bit CPython 3.15 on Windows.")
    verify_source(ROOT)
    with tempfile.TemporaryDirectory(prefix=".applecast-build-", dir=ROOT) as temp:
        work = Path(temp)
        venv = work / "venv"
        run([sys.executable, "-m", "venv", venv])
        python = venv / "Scripts/python.exe"
        run([python, "-m", "pip", "install", "--disable-pip-version-check", "-r",
             ROOT / "requirements.txt", "pyinstaller>=6.22.2,<7"])
        run([python, "-m", "pip", "check"])
        run([python, "-c", "import tkinter, webview, clr; from webview.platforms import edgechromium"])
        icon = work / "apple_cast.ico"
        build_icon(ROOT / "apple_cast_logo_n.png", icon)
        dist = work / "dist"
        source = ROOT
        run([
            python, "-m", "PyInstaller",
            "--onedir", "--contents-directory", COMPONENTS, "--windowed", "--noupx",
            "--name", APP_NAME, "--icon", icon,
            "--distpath", dist, "--workpath", work / "build", "--specpath", work,
            "--paths", source, "--add-data", f"{source / 'apple_cast/web'}:apple_cast/web",
            "--add-data", f"{source / 'apple_cast/feed/qr.py'}:apple_cast/feed",
            "--add-data", f"{source / 'apple_cast/feed/qr_data.py'}:apple_cast/feed",
            "--collect-all", "webview", "--collect-all", "pythonnet",
            "--collect-all", "clr_loader", "--hidden-import", "clr",
            "--hidden-import", "tkinter", source / "main.pyw",
        ], cwd=source)
        result = dist / APP_NAME
        if not (result / f"{APP_NAME}.exe").is_file():
            raise FileNotFoundError(result / f"{APP_NAME}.exe")
        copy_runtime(ROOT, result)
        embed_engine_icon(result / RUNTIME / "bin" / ENGINE, ROOT / "uxplay-animated.png", work)
        verify_layout(result)
        smoke_runtime(result, work)
        publish(result, ROOT / "win_exe")
    print(f"Build complete: {ROOT / 'win_exe' / (APP_NAME + '.exe')}")


if __name__ == "__main__":
    main()
