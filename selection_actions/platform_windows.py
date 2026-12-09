"""Windows-specific helpers for Selection Actions.

Only imported on win32 (app.py dispatches on sys.platform). Everything
here is best-effort: any failure returns None and callers treat None as
"unknown" rather than blocking the capture.
"""

import os


def foreground_process_name():
    """Best-effort name (e.g. "WindowsTerminal.exe") of the process that
    owns the foreground window, via ctypes / Win32 API.

    Returns None when the name cannot be determined (no foreground
    window, API failure). Callers treat None as "unknown" and do NOT
    block the capture — the exclusion list is a safety valve, not a hard
    gate, and silently swallowing selections everywhere would be worse.
    """
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        process_query_limited_information = 0x1000
        handle = kernel32.OpenProcess(
            process_query_limited_information, False, pid.value
        )
        if not handle:
            return None
        try:
            buf = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(len(buf))
            if not kernel32.QueryFullProcessImageNameW(
                handle, 0, buf, ctypes.byref(size)
            ):
                return None
            return os.path.basename(buf.value) or None
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None
