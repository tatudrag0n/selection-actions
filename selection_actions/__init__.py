"""Selection Actions — select text anywhere on Windows or Linux/X11,
then translate, search or copy it from a tiny popup.

The package is split so that all testable logic (core, config, translate,
platforms) has no tkinter/pynput dependency; only app.py touches the GUI
and the global mouse/keyboard hooks, and platform_windows.py /
platform_linux.py hold the platform-specific system calls.
"""

__version__ = "0.2.0"
