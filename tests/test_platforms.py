"""Tests for the pure platform-decision logic (platforms.py) and the
/proc parsing helper (platform_linux.read_proc_comm — pure file IO, no X
connection needed, so it runs headless).
"""

import os

from selection_actions.platform_linux import read_proc_comm
from selection_actions.platforms import (
    choose_capture_method,
    is_wayland_session,
    parse_proc_comm,
    session_kind,
)


# ---------------------------------------------------------------------------
# Wayland detection
# ---------------------------------------------------------------------------


def test_wayland_by_session_type():
    assert is_wayland_session({"XDG_SESSION_TYPE": "wayland"}) is True


def test_wayland_by_display_var():
    assert is_wayland_session({"WAYLAND_DISPLAY": "wayland-1"}) is True


def test_x11_session_type_wins_over_stray_wayland_display():
    env = {"XDG_SESSION_TYPE": "x11", "WAYLAND_DISPLAY": "wayland-1"}
    assert is_wayland_session(env) is False


def test_x11_by_display_only():
    assert is_wayland_session({"DISPLAY": ":0"}) is False


def test_empty_env_is_not_wayland():
    assert is_wayland_session({}) is False


def test_session_kind():
    assert session_kind({"XDG_SESSION_TYPE": "wayland"}) == "wayland"
    assert session_kind({"XDG_SESSION_TYPE": "x11"}) == "x11"
    assert session_kind({"WAYLAND_DISPLAY": "wayland-1"}) == "wayland"
    assert session_kind({"DISPLAY": ":0"}) == "x11"
    assert session_kind({}) == "unknown"


# ---------------------------------------------------------------------------
# /proc/<pid>/comm parsing
# ---------------------------------------------------------------------------


def test_parse_proc_comm_strips_newline():
    assert parse_proc_comm("gnome-terminal\n") == "gnome-terminal"


def test_parse_proc_comm_keeps_inner_spaces():
    assert parse_proc_comm("Web Content\n") == "Web Content"


def test_parse_proc_comm_empty():
    assert parse_proc_comm("") is None
    assert parse_proc_comm("\n") is None
    assert parse_proc_comm(None) is None


def test_read_proc_comm_from_fake_proc(tmp_path):
    proc = tmp_path / "4242"
    proc.mkdir()
    (proc / "comm").write_text("my-terminal\n", encoding="utf-8")
    assert read_proc_comm(4242, proc_root=str(tmp_path)) == "my-terminal"


def test_read_proc_comm_missing_pid(tmp_path):
    assert read_proc_comm(999999, proc_root=str(tmp_path)) is None
    assert read_proc_comm(None, proc_root=str(tmp_path)) is None
    assert read_proc_comm(0, proc_root=str(tmp_path)) is None


def test_read_proc_comm_real_self():
    # The test runner itself must have a comm entry on Linux.
    if os.path.isdir("/proc"):
        name = read_proc_comm(os.getpid())
        assert isinstance(name, str) and name


# ---------------------------------------------------------------------------
# Capture method selection
# ---------------------------------------------------------------------------


def test_choose_primary_when_text_present():
    assert choose_capture_method("selected text") == "primary"
    assert choose_capture_method("日本語のテキスト") == "primary"


def test_choose_ctrl_c_when_primary_empty():
    assert choose_capture_method("") == "ctrl_c"
    assert choose_capture_method("   \n") == "ctrl_c"
    assert choose_capture_method(None) == "ctrl_c"
