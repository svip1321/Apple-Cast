import _winapi
import ctypes
import json
import logging
import os
from ctypes import wintypes
import sys
import winsound
from pathlib import Path
from threading import Event, Thread

from .feed_guard import reference_files
from .receiver import Receiver


def _frame_entry(chrome, build):
    # Older DLLs and Windows 10 retain their original frame.
    if build >= 22000:
        return getattr(chrome, "AttachAppleCastFrame11", chrome.AttachAppleCastFrame)
    return chrome.AttachAppleCastFrame


def run(instance_notice):
    # Establish per-monitor scaling before WinForms creates any HWND.
    if sys.getwindowsversion().build >= 15063:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    reference_files()
    try:
        import webview
    except ImportError as error:
        raise RuntimeError("请先安装 pywebview：py -m pip install pywebview") from error

    # Loading this backend makes its WebView2 .NET assemblies available.
    from webview.platforms import edgechromium  # noqa: F401
    from Microsoft.Web.WebView2.Core import CoreWebView2Environment, WebView2RuntimeNotFoundException

    def runtime_available():
        try:
            return bool(CoreWebView2Environment.GetAvailableBrowserVersionString(None))
        except WebView2RuntimeNotFoundException:
            return False

    if not runtime_available():
        from .webview_setup import prompt_for_runtime

        if not prompt_for_runtime(runtime_available):
            return

    from System import Action
    from System.Windows.Forms import Clipboard, FormWindowState

    root = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    if getattr(sys, "frozen", False) and os.environ.pop("APPLECAST_PORTABLE", "") == "1":
        # Each packaged version is immutable. Settings and device identity stay on this PC.
        from System import Environment
        local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData)
        data_dir = Path(local) / "Apple Cast" / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
    receiver = Receiver(root, data_dir)
    page = Path(__file__).with_name("web") / "index.html"
    window = webview.create_window(
        "苹果投屏", page.as_uri(), js_api=receiver,
        width=1200, height=720, min_size=(460, 560), background_color="#f2f5f0",
        text_select=True, frameless=True, easy_drag=False,
    )
    # Keep the native module loaded until the form and its subclasses are gone.
    # A missing runtime must not strand the user in an unmovable window.
    try:
        chrome = ctypes.WinDLL(str(Path(__file__).with_name("AppleCastChrome.dll")))
        attach_frame = _frame_entry(chrome, sys.getwindowsversion().build)
        attach_frame.argtypes = (wintypes.HWND, wintypes.HWND)
        attach_frame.restype = wintypes.BOOL
        chrome.SetAppleCastTheme.argtypes = (wintypes.HWND, wintypes.BOOL)
        chrome.SetAppleCastTheme.restype = None
    except (OSError, AttributeError):
        logging.getLogger(__name__).exception("AppleCastChrome unavailable")
        chrome = None

    def install_frame():
        from System.Drawing import Point, Size
        from System.Windows.Forms import FormBorderStyle, FormStartPosition, Screen

        form = window.native
        # pywebview preserves the former client area when changing border styles.
        handle = form.Handle.ToInt64()
        dpi = ctypes.windll.user32.GetDpiForWindow(wintypes.HWND(handle)) or 96
        area = Screen.FromHandle(form.Handle).WorkingArea
        form.StartPosition = FormStartPosition.Manual
        form.Size = Size(min(area.Width, round(window.initial_width * dpi / 96)),
                         min(area.Height, round(window.initial_height * dpi / 96)))
        form.Location = Point(area.Left + max(0, (area.Width - form.Width) // 2),
                              area.Top + max(0, (area.Height - form.Height) // 2))
        if not chrome or not attach_frame(handle, form.webview.Handle.ToInt64()):
            form.FormBorderStyle = FormBorderStyle.Sizable
            logging.getLogger(__name__).warning("DirectComposition unavailable, keeping the system frame")

    # This event runs synchronously on the STA before the first visible frame.
    window.events.before_show += install_frame
    allow_close = Event()
    exit_prompt_pending = Event()
    stop_listener = Event()
    previous_topmost = None

    def confirm_app_exit():
        if allow_close.is_set():
            return
        allow_close.set()
        try:
            window.native.Invoke(Action(window.native.Hide))
        finally:
            window.destroy()

    def show_exit_notice():
        if allow_close.is_set():
            return True
        if not exit_prompt_pending.is_set():
            exit_prompt_pending.set()
            Thread(target=request_exit, daemon=True).start()
        return False

    def request_exit():
        try:
            try:
                response = window.evaluate_js("window.showAppleCastNotice?.('exit')")
                if isinstance(response, bool):
                    return
            except Exception:
                if stop_listener.is_set():
                    return
            # A partially loaded or damaged page can still be closed.
            if ctypes.windll.user32.MessageBoxW(None, "确定关闭苹果投屏并停止接收吗？",
                                               "苹果投屏", 0x124) == 6:
                confirm_app_exit()
        finally:
            exit_prompt_pending.clear()

    def focus_airdrop():
        def activate():
            form = window.native
            if form.IsDisposed or (form.ContainsFocus and form.WindowState != FormWindowState.Minimized):
                return
            if form.WindowState == FormWindowState.Minimized:
                form.WindowState = FormWindowState.Normal
            original = form.TopMost
            try:
                form.TopMost = True
                form.Activate()
            finally:
                form.TopMost = original
        if window.native is not None and not window.native.IsDisposed:
            window.native.BeginInvoke(Action(activate))

    def bring_duplicate_to_front():
        nonlocal previous_topmost
        if previous_topmost is None:
            previous_topmost = window.native.TopMost
        if window.native.WindowState == FormWindowState.Minimized:
            window.native.WindowState = FormWindowState.Normal
        window.native.TopMost = True
        window.native.Activate()

    def dismiss_duplicate_notice():
        def restore_window_layer():
            nonlocal previous_topmost
            if previous_topmost is not None:
                window.native.TopMost = previous_topmost
                previous_topmost = None

        if window.native is not None and not window.native.IsDisposed:
            window.native.Invoke(Action(restore_window_layer))

    def listen_for_instances():
        while not stop_listener.is_set():
            result = _winapi.WaitForSingleObject(instance_notice, _winapi.INFINITE)
            if result != _winapi.WAIT_OBJECT_0 or stop_listener.is_set():
                return
            if not window.events.shown.wait(15) or stop_listener.is_set():
                continue
            if window.native is None or window.native.IsDisposed:
                continue
            shown = False
            try:
                window.native.Invoke(Action(bring_duplicate_to_front))
                shown = window.evaluate_js("window.showAppleCastNotice('duplicate')") is True
            except Exception:
                if stop_listener.is_set():
                    return
            finally:
                if not shown and not stop_listener.is_set():
                    dismiss_duplicate_notice()
            if shown:
                try:
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                except RuntimeError:
                    pass

    def set_interface_title(title):
        if title in ("苹果投屏", "Apple Cast"):
            window.set_title(title)

    dark_theme = False

    def set_interface_theme(dark):
        nonlocal dark_theme
        if type(dark) is not bool:
            return
        dark_theme = dark
        if window.native is not None and not window.native.IsDisposed:
            window.native.Invoke(Action(apply_window_theme))

    def pick_airdrop_folder():
        selected = window.create_file_dialog(webview.FileDialog.FOLDER)
        if not selected:
            return None
        return receiver._choose_drop_folder(Path(selected[0]))

    def pick_airdrop_files():
        paths = window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True)
        if not paths:
            return None  # Cancelling the picker keeps the existing selection.
        revision = receiver._begin_drop_selection()
        return dict(revision=revision, batch=receiver._stage_files(paths, revision))

    def receive_drop_message(sender, args):
        # WebView2 supplies native file objects. Never accept a source path from JS.
        if args.get_WebMessageAsJson() != '"FilesDropped"':
            return
        try:
            objects = list(args.get_AdditionalObjects() or [])
            paths = [str(item.Path) for item in objects if 'CoreWebView2File' in str(type(item))]
            if len(paths) != len(objects):
                paths = []
        except Exception:
            paths = []  # Unsupported shell objects cannot be resolved as local files.

        # Reserve the revision on the WebView thread, before workers can race.
        revision = receiver._begin_drop_selection()

        def stage():
            batch = receiver._stage_files(paths, revision)
            result = dict(revision=revision, batch=batch)
            try:
                window.evaluate_js("window.appleDropFiles(" + json.dumps(result) + ")")
            except Exception:
                if batch:
                    receiver.discard_airdrop_files(batch["token"])

        Thread(target=stage, name="AppleCast-DropSelection", daemon=True).start()

    window.expose(focus_airdrop, confirm_app_exit, dismiss_duplicate_notice, set_interface_title, set_interface_theme,
                  pick_airdrop_folder, pick_airdrop_files)
    window.events.closing += show_exit_notice
    listener = Thread(target=listen_for_instances, daemon=True)

    def apply_window_theme():
        handle = wintypes.HWND(window.native.Handle.ToInt64())
        if chrome:
            chrome.SetAppleCastTheme(handle, dark_theme)
        if sys.getwindowsversion().build < 22000:
            return
        set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
        set_attribute.argtypes = (wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD)
        set_attribute.restype = ctypes.c_long
        # DWM expects COLORREF values (0x00BBGGRR).
        caption = 0x000000 if dark_theme else 0xF0F5F2
        text = 0xEFF5ED if dark_theme else 0x202818
        # The native frame owns the corner policy across theme changes.
        for attribute, color in ((20, int(dark_theme)), (35, caption), (36, text)):
            value = wintypes.DWORD(color)
            set_attribute(handle, attribute, ctypes.byref(value), ctypes.sizeof(value))

    def capture_initial_window_height():
        try:
            window.native.webview.WebMessageReceived += receive_drop_message
        except (AttributeError, RuntimeError):
            pass  # Older hosts still have the native file picker.
        handle = wintypes.HWND(window.native.Handle.ToInt64())
        set_prop = ctypes.windll.user32.SetPropW
        set_prop.argtypes = (wintypes.HWND, wintypes.LPCWSTR, wintypes.HANDLE)
        set_prop.restype = wintypes.BOOL
        set_prop(handle, "AppleCast.Controller.Window", 1)
        bounds = wintypes.RECT()
        get_attribute = ctypes.windll.dwmapi.DwmGetWindowAttribute
        get_attribute.argtypes = (wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD)
        get_attribute.restype = ctypes.c_long
        # Extended frame bounds are physical pixels at the window's actual DPI.
        if get_attribute(handle, 9, ctypes.byref(bounds), ctypes.sizeof(bounds)) == 0:
            height = bounds.bottom - bounds.top
        else:
            height = int(window.native.Height)
        if 200 <= height <= 16384:
            receiver._initial_window_height = height

    def bind_clipboard():
        window.native.Invoke(Action(capture_initial_window_height))
        window.native.Invoke(Action(apply_window_theme))
        receiver._copy_text = lambda text: window.native.Invoke(Action(lambda: Clipboard.SetText(text)))

    window.events.shown += bind_clipboard
    listener.start()
    try:
        webview.start(gui="edgechromium", private_mode=False,
                      storage_path=str(data_dir / "webview"))
    finally:
        stop_listener.set()
        _winapi.SetEvent(instance_notice)
        try:
            receiver._close()
        finally:
            listener.join(timeout=1)
