"""Top-level launcher.

Kept as a plain script (rather than only `python -m selection_actions`)
so that start.bat / start.sh and the PyInstaller specs have a simple,
stable entry point. Run it from the project root:

    python app_main.py
"""

import os
import sys

if sys.platform.startswith("linux"):
    # The Wayland check must run BEFORE importing selection_actions.app:
    # that import pulls in pynput, which itself tries to open an X
    # connection at import time and would crash with a confusing
    # traceback before our clear warning could be shown.
    from selection_actions.platforms import WAYLAND_WARNING, is_wayland_session

    if is_wayland_session(os.environ):
        print(WAYLAND_WARNING, file=sys.stderr)
        sys.exit(1)

from selection_actions.app import main

if __name__ == "__main__":
    main()
