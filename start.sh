#!/bin/sh
# Start Selection Actions in the background (Linux/X11 equivalent of
# start.bat). Requires an X11 session — native Wayland is not supported.
cd "$(dirname "$0")" || exit 1
nohup python3 app_main.py >/dev/null 2>&1 &
