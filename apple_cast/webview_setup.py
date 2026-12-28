import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep


DOWNLOAD_BOOTSTRAPPER = """
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Invoke-WebRequest -UseBasicParsing -Uri 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' `
    -OutFile $env:APPLE_CAST_WEBVIEW_SETUP -TimeoutSec 90
$signature = Get-AuthenticodeSignature -LiteralPath $env:APPLE_CAST_WEBVIEW_SETUP
if ($signature.Status -ne 'Valid' -or
    $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -ne 'Microsoft Corporation') {
    throw 'Invalid Microsoft installer signature'
}
"""


def _install_runtime():
    with TemporaryDirectory(prefix="apple-cast-webview-") as directory:
        installer = Path(directory) / "MicrosoftEdgeWebview2Setup.exe"
        powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        try:
            subprocess.run(
                [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", DOWNLOAD_BOOTSTRAPPER],
                env=dict(os.environ, APPLE_CAST_WEBVIEW_SETUP=str(installer)),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW, check=True, timeout=120,
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise RuntimeError("无法下载或验证安装程序，请检查网络后重试。") from error
        try:
            return subprocess.run([str(installer), "/install"], timeout=600).returncode
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("安装超时，请稍后重试。") from error
        except OSError as error:
            raise RuntimeError("无法启动安装程序，请稍后重试。") from error


def prompt_for_runtime(is_available):
    message_box = ctypes.windll.user32.MessageBoxW
    message_box.argtypes = (wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT)
    message_box.restype = ctypes.c_int

    ok_cancel = 0x01
    yes_no_cancel = 0x03
    icon_error = 0x10
    default_third = 0x200
    manual_url = "https://developer.microsoft.com/microsoft-edge/webview2/#download-section"
    icon_warning = 0x30
    default_cancel = 0x100
    topmost = 0x40000
    title = "苹果投屏"
    choice = message_box(
        None,
        "运行苹果投屏需要 Microsoft Edge WebView2 Runtime。\n\n"
        "点击「确定」从 Microsoft 下载并安装。安装完成后，苹果投屏会自动打开。"
        "点击「取消」退出。",
        title,
        ok_cancel | icon_warning | default_cancel | topmost,
    )
    if choice != 1:
        return False

    while True:
        if is_available():
            return True
        try:
            code = _install_runtime()
            deadline = monotonic() + (12 if code == 0 else 2)
            while not is_available():
                if monotonic() >= deadline:
                    break
                sleep(0.15)
            else:
                return True
            failure = f"安装未完成（代码 {code}）。" if code else "安装后仍未检测到 WebView2。"
        except RuntimeError as error:
            failure = str(error)
        choice = message_box(
            None, failure + "\n\n「是」重试自动下载。\n「否」打开微软官网手动下载。\n「取消」退出。",
            title, yes_no_cancel | icon_warning | default_third | topmost,
        )
        if choice == 6:
            continue
        if choice == 7:
            try:
                os.startfile(manual_url)
            except OSError:
                message_box(
                    None, "无法打开浏览器。请在浏览器中手动访问：\n" + manual_url,
                    title, icon_error | topmost,
                )
            else:
                message_box(None, "请在微软官网下载并安装 WebView2，安装后重新打开苹果投屏。",
                            title, topmost)
        return False
