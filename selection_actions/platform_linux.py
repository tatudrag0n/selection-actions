"""Linux/X11-specific helpers for Selection Actions.

Only imported on Linux (app.py dispatches on sys.platform). python-xlib
is imported lazily inside the functions: it is a pynput dependency on
Linux, so it is present wherever the app can run, but this module stays
importable on machines without an X connection (tests, headless CI).

Everything here is best-effort: any failure returns None and callers
treat None as "unknown" rather than blocking the capture — the same
philosophy as the Windows implementation.
"""

import os

from .platforms import parse_proc_comm


def read_proc_comm(pid, proc_root="/proc"):
    """Process name for pid from /proc/<pid>/comm, or None on any failure."""
    if not pid:
        return None
    try:
        with open(
            os.path.join(proc_root, str(pid), "comm"),
            "r",
            encoding="utf-8",
            errors="replace",
        ) as fh:
            return parse_proc_comm(fh.read())
    except OSError:
        return None


def _pid_of_window(display, window):
    """_NET_WM_PID of an X window, or None if the property is absent."""
    try:
        net_wm_pid = display.intern_atom("_NET_WM_PID")
        prop = window.get_full_property(net_wm_pid, 0)  # AnyPropertyType
        if prop and prop.value:
            return int(prop.value[0])
    except Exception:
        return None
    return None


def foreground_pid(display=None):
    """PID of the process owning the X input-focus window, or None.

    Walks up the window tree a few levels because the focus window is
    often a child of the top-level window that carries _NET_WM_PID.
    Opens (and closes) its own X connection when no display is passed.
    """
    own_display = display is None
    try:
        from Xlib import display as xdisplay

        if own_display:
            display = xdisplay.Display()
        try:
            window = display.get_input_focus().focus
            for _ in range(10):
                if window is None or int(getattr(window, "id", 0)) == 0:
                    return None
                pid = _pid_of_window(display, window)
                if pid:
                    return pid
                parent = window.query_tree().parent
                if parent is None or parent.id == window.id:
                    return None
                window = parent
            return None
        finally:
            if own_display:
                display.close()
    except Exception:
        return None


def foreground_process_name():
    """Best-effort name (e.g. "gnome-terminal") of the process that owns
    the X input-focus window: _NET_WM_PID + /proc/<pid>/comm.

    Returns None when the name cannot be determined (no X connection,
    no PID property, process already gone). Callers treat None as
    "unknown" and do NOT block the capture.
    """
    pid = foreground_pid()
    if not pid:
        return None
    return read_proc_comm(pid)
