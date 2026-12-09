"""Entry point for `python -m selection_actions`."""

import os
import sys

if sys.platform.startswith("linux"):
    # Same pre-import Wayland guard as app_main.py (see there for why).
    from .platforms import WAYLAND_WARNING, is_wayland_session

    if is_wayland_session(os.environ):
        print(WAYLAND_WARNING, file=sys.stderr)
        sys.exit(1)

from .app import main

if __name__ == "__main__":
    main()
