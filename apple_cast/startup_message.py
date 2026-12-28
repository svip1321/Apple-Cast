import ctypes
from ctypes import wintypes


class LogFont(ctypes.Structure):
    _fields_ = [
        (name, wintypes.LONG) for name in ("height", "width", "escapement", "orientation", "weight")
    ] + [
        (name, wintypes.BYTE) for name in
        ("italic", "underline", "strike_out", "charset", "output", "clip", "quality", "pitch")
    ] + [("face", wintypes.WCHAR * 32)]


class NonClientMetrics(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.UINT),
        *[(name, ctypes.c_int) for name in
          ("border", "scroll_width", "scroll_height", "caption_width", "caption_height")],
        ("caption_font", LogFont),
        ("small_caption_width", ctypes.c_int), ("small_caption_height", ctypes.c_int),
        ("small_caption_font", LogFont),
        ("menu_width", ctypes.c_int), ("menu_height", ctypes.c_int),
        ("menu_font", LogFont), ("status_font", LogFont), ("message_font", LogFont),
        ("padded_border", ctypes.c_int),
    ]


def show_startup_error(message):
    user, gdi, kernel = ctypes.windll.user32, ctypes.windll.gdi32, ctypes.windll.kernel32
    timer_type = ctypes.WINFUNCTYPE(None, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.DWORD)
    enum_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.SetTimer.argtypes = (wintypes.HWND, wintypes.WPARAM, wintypes.UINT, timer_type)
    user.SetTimer.restype = wintypes.WPARAM
    user.KillTimer.argtypes = (wintypes.HWND, wintypes.WPARAM)
    user.EnumThreadWindows.argtypes = (wintypes.DWORD, enum_type, wintypes.LPARAM)
    user.EnumChildWindows.argtypes = (wintypes.HWND, enum_type, wintypes.LPARAM)
    user.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    user.GetClientRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    user.GetWindowTextLengthW.argtypes = (wintypes.HWND,)
    user.ScreenToClient.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.POINT))
    user.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    user.SetWindowPos.argtypes = (wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, wintypes.UINT)
    user.SendMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    user.SendMessageW.restype = ctypes.c_ssize_t
    user.SystemParametersInfoW.argtypes = (wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT)
    gdi.GetObjectW.argtypes = (wintypes.HGDIOBJ, ctypes.c_int, ctypes.c_void_p)
    gdi.CreateFontIndirectW.argtypes = (ctypes.POINTER(LogFont),)
    gdi.CreateFontIndirectW.restype = wintypes.HFONT
    gdi.DeleteObject.argtypes = (wintypes.HGDIOBJ,)
    kernel.GetCurrentThreadId.restype = wintypes.DWORD

    scale = 1.18
    font = None

    def enlarge(dialog):
        nonlocal font
        children = []

        @enum_type
        def collect(hwnd, unused):
            name = ctypes.create_unicode_buffer(32)
            user.GetClassNameW(hwnd, name, len(name))
            children.append((hwnd, name.value))
            return True

        user.EnumChildWindows(dialog, collect, 0)
        for hwnd, _ in children:
            original = user.SendMessageW(hwnd, 0x0031, 0, 0)  # WM_GETFONT
            current = LogFont()
            if original and gdi.GetObjectW(original, ctypes.sizeof(current), ctypes.byref(current)):
                break
        else:
            metrics = NonClientMetrics(size=ctypes.sizeof(NonClientMetrics))
            if not user.SystemParametersInfoW(0x0029, metrics.size, ctypes.byref(metrics), 0):
                return
            current = metrics.message_font
        current.height = round(current.height * scale)
        current.width = round(current.width * scale)
        font = gdi.CreateFontIndirectW(ctypes.byref(current))
        if not font:
            return

        client = wintypes.RECT()
        ok = wintypes.RECT()
        button = next((hwnd for hwnd, name in children if name == "Button"), None)
        if not user.GetClientRect(dialog, ctypes.byref(client)):
            return
        if button and user.GetWindowRect(button, ctypes.byref(ok)):
            footer = wintypes.POINT(ok.left, ok.top)
            user.ScreenToClient(dialog, ctypes.byref(footer))
            footer_top = footer.y - (ok.bottom - ok.top)
        else:
            footer_top = client.bottom

        for hwnd, name in children:
            if name == "Button":
                user.SendMessageW(hwnd, 0x0030, font, 1)  # WM_SETFONT
            elif name == "Static" and user.GetWindowTextLengthW(hwnd):
                rect = wintypes.RECT()
                if not user.GetWindowRect(hwnd, ctypes.byref(rect)):
                    continue
                point = wintypes.POINT(rect.left, rect.top)
                user.ScreenToClient(dialog, ctypes.byref(point))
                width = max(rect.right - rect.left, client.right - point.x - 12)
                height = max(rect.bottom - rect.top, footer_top - point.y)
                user.SetWindowPos(hwnd, None, point.x, point.y, width, height, 0x14)
                user.SendMessageW(hwnd, 0x0030, font, 1)

    @enum_type
    def find_dialog(hwnd, unused):
        name = ctypes.create_unicode_buffer(32)
        user.GetClassNameW(hwnd, name, len(name))
        if name.value != "#32770":
            return True
        enlarge(hwnd)
        return False

    thread_id = kernel.GetCurrentThreadId()

    @timer_type
    def on_timer(hwnd, message, timer_id, timestamp):
        if not user.EnumThreadWindows(thread_id, find_dialog, 0):
            user.KillTimer(None, timer_id)

    timer = user.SetTimer(None, 0, 15, on_timer)
    try:
        user.MessageBoxW(None, message, "苹果投屏启动失败", 0x10)
    finally:
        if timer:
            user.KillTimer(None, timer)
        if font:
            gdi.DeleteObject(font)
