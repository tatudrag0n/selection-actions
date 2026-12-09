"""Platform decision logic for Selection Actions (pure, no GUI/X imports).

Everything in this module is a pure function of its arguments so it can be
unit-tested anywhere, including headless CI. The actual platform-specific
system calls live in platform_windows.py / platform_linux.py; app.py
dispatches to them based on sys.platform.

Contents:
- Wayland session detection (Linux): pynput's global hooks need X11, so
  the app refuses to start under a native Wayland session.
- /proc/<pid>/comm parsing (Linux foreground-process detection).
- Capture-method selection (Linux): prefer the X11 PRIMARY selection,
  fall back to the Ctrl+C method.
"""

import os


# ---------------------------------------------------------------------------
# Wayland detection
# ---------------------------------------------------------------------------


def is_wayland_session(env=None) -> bool:
    """True if the environment describes a native Wayland session.

    ``env`` is a mapping like os.environ (injectable for tests).
    XDG_SESSION_TYPE is the most reliable signal; WAYLAND_DISPLAY is set
    in Wayland sessions (and NOT in X11 sessions, whereas DISPLAY is set
    in both thanks to XWayland, so DISPLAY alone proves nothing).
    """
    if env is None:
        env = os.environ
    session_type = (env.get("XDG_SESSION_TYPE") or "").strip().lower()
    if session_type:
        return session_type == "wayland"
    return bool((env.get("WAYLAND_DISPLAY") or "").strip())


def session_kind(env=None) -> str:
    """Classify the Linux session: "wayland", "x11" or "unknown"."""
    if env is None:
        env = os.environ
    session_type = (env.get("XDG_SESSION_TYPE") or "").strip().lower()
    if session_type in ("wayland", "x11"):
        return session_type
    if (env.get("WAYLAND_DISPLAY") or "").strip():
        return "wayland"
    if (env.get("DISPLAY") or "").strip():
        return "x11"
    return "unknown"


WAYLAND_WARNING = (
    "Selection Actions: Wayland session detected. Global mouse/keyboard "
    "hooks (pynput) do not work under native Wayland, and XWayland does "
    "not expose global input either. Please log in to an X11 session to "
    "use this tool. Exiting."
)


# ---------------------------------------------------------------------------
# /proc/<pid>/comm parsing (Linux)
# ---------------------------------------------------------------------------


def parse_proc_comm(text):
    """Parse the contents of /proc/<pid>/comm into a process name.

    The file holds the command name followed by a trailing newline.
    Returns the stripped name, or None for empty/invalid input.
    """
    if not text or not isinstance(text, str):
        return None
    name = text.strip()
    return name or None


# ---------------------------------------------------------------------------
# Capture method selection (Linux/X11)
# ---------------------------------------------------------------------------


def choose_capture_method(primary_text) -> str:
    """Decide how to capture the current selection on Linux/X11.

    Returns "primary" when the X11 PRIMARY selection already holds
    non-blank text (the normal case right after a drag selection — no
    Ctrl+C needed and the CLIPBOARD is left untouched), otherwise
    "ctrl_c" for the original clipboard-based fallback.
    """
    if primary_text and isinstance(primary_text, str) and primary_text.strip():
        return "primary"
    return "ctrl_c"
