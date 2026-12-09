# Changelog

All notable changes to this project will be documented in this file.

## [0.2.0] - 2026-12-09

Linux (X11) support added alongside Windows. Windows behaviour is
unchanged.

### Added

- Linux/X11 selection capture via the X11 PRIMARY selection: a drag
  selection is read directly, without sending Ctrl+C and without
  touching the CLIPBOARD. The Ctrl+C method remains as the fallback
  when PRIMARY is empty, and is still the (only) method on Windows.
- Platform split: pure decision logic in `selection_actions/platforms.py`
  (Wayland detection, /proc comm parsing, capture-method selection),
  OS-specific foreground-process detection in `platform_windows.py`
  (Win32 API, moved from app.py) and `platform_linux.py` (X11 input
  focus + `_NET_WM_PID` + `/proc/<pid>/comm`), dispatched from app.py.
  `excluded_processes` now works on Linux too (best effort, same
  philosophy: unknown process never blocks a capture).
- Wayland guard: on a native Wayland session the app prints a clear
  warning and exits at startup (checked before the pynput import, in
  both entry points, and again in `app.main()`). pynput global hooks
  cannot work under Wayland and XWayland does not expose global input;
  an X11 session is required.
- Linux packaging/UX: `start.sh`, `build-linux.sh`,
  `SelectionActions-linux.spec`, and an autostart template at
  `packaging/selection-actions.desktop`. Same `config.json` format as
  Windows; popup font uses a CJK-capable sans on Linux.
- Tests for the new pure logic (74 tests total, all passing).

### Notes

- Verified under Xvfb on Linux: app construction, PRIMARY round-trip
  (captured text matched, CLIPBOARD untouched), foreground PID/name
  detection, Wayland refusal (exit 1 with warning, also in the frozen
  binary), and a successful PyInstaller Linux build whose binary stays
  resident under X11.
- NOT yet verified on a real desktop: actual drag-select → popup flow
  on a real X11 session with a window manager, and the Windows build
  on a real Windows machine.

## [0.1.0] - 2026-12-08

First OSS release, based on the original single-file tool.

### Added

- Refactored into a package: pure logic (`selection_actions/core.py`,
  `config.py`, `translate.py`) is separated from the GUI/hook code
  (`app.py`) and covered by pytest tests.
- `config.json` support: drag threshold, popup TTL, capture timeout,
  max URL text length, inline-translation toggle/timeout.
- Custom actions: extra popup buttons defined as URL templates with
  `{text}`, `{text:query}`, `{text:raw}` and `{tl}` placeholders.
- Inline translation in the popup via the unofficial Google Translate
  gtx endpoint (background thread). On any failure it falls back to the
  original behaviour; the 翻訳 button always opens Google Translate in
  the browser.
- `excluded_processes` setting: skip the Ctrl+C capture in listed apps
  (best effort, Windows only).
- PyInstaller packaging (`SelectionActions.spec` / `build.bat`) for a
  single-file exe.
- Chrome extension companion under `extras/chrome-extension/`
  (behaviour unchanged from the original).
- MIT license, Japanese README with an English summary, this changelog.

### Notes

- The app itself has so far only been syntax- and unit-test-verified on
  Linux. Real Windows behaviour (global mouse hook, popup, exe) still
  needs verification on an actual Windows machine.
