import ctypes
import _winapi
from ctypes import wintypes
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True


def allow_existing_window_to_activate():
    user = ctypes.windll.user32
    user.FindWindowW.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR)
    user.FindWindowW.restype = wintypes.HWND
    user.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    user.AllowSetForegroundWindow.argtypes = (wintypes.DWORD,)
    get_prop = user.GetPropW
    get_prop.argtypes = (wintypes.HWND, wintypes.LPCWSTR)
    get_prop.restype = wintypes.HANDLE
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    window = None

    @callback_type
    def find_controller(hwnd, _):
        nonlocal window
        if get_prop(hwnd, "AppleCast.Controller.Window"):
            window = hwnd
            return False
        return True

    user.EnumWindows.argtypes = (callback_type, wintypes.LPARAM)
    user.EnumWindows.restype = wintypes.BOOL
    user.EnumWindows(find_controller, 0)
    if not window:
        window = user.FindWindowW(None, "苹果投屏")
    if window:
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value:
            user.AllowSetForegroundWindow(owner.value)


def main():
    from apple_cast.win_events import create_event

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    instance = notice = None
    try:
        notice = create_event(r"Local\AppleCast_AlreadyRunning")
        ctypes.set_last_error(0)
        instance = kernel.CreateMutexW(None, False, r"Local\AppleCast_Controller")
        result = ctypes.get_last_error()
        if not instance:
            raise ctypes.WinError(result)
        if result == 183:
            allow_existing_window_to_activate()
            _winapi.SetEvent(notice)
            return
        from apple_cast.app import run
        run(notice)
    except Exception as error:
        program = sys.executable if getattr(sys, "frozen", False) else __file__
        log = Path(program).resolve().parent / "data" / "startup.log"
        message = str(error)
        try:
            log.parent.mkdir(exist_ok=True)
            log.write_text(traceback.format_exc(), encoding="utf-8")
            message += f"\n\n日志：{log}"
        except OSError:
            pass
        try:
            from apple_cast.startup_message import show_startup_error

            show_startup_error(message)
        except Exception:
            ctypes.windll.user32.MessageBoxW(None, message, "苹果投屏启动失败", 0x10)
    finally:
        if instance:
            kernel.CloseHandle(instance)
        if notice is not None:
            _winapi.CloseHandle(notice)


if __name__ == "__main__":
    main()
