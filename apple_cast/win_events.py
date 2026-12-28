import ctypes
from ctypes import wintypes


def create_event(name, *, manual_reset=False):
    """Return an initially unsignalled Win32 event owned by the caller."""
    create = ctypes.WinDLL("kernel32", use_last_error=True).CreateEventW
    create.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
    create.restype = wintypes.HANDLE
    handle = create(None, manual_reset, False, name)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    return handle
