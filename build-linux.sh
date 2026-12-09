#!/bin/sh
# Build a single-file SelectionActions binary with PyInstaller (Linux).
# The binary only runs on the same kind of Linux system it was built on
# (PyInstaller cannot cross-compile). Equivalent of build.bat on Windows.
set -e
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt -r requirements-dev.txt
python3 -m PyInstaller --noconfirm SelectionActions-linux.spec
cp -f config.json dist/config.json
echo
echo "Done: dist/SelectionActions"
echo "Keep config.json next to the binary if you want to change settings."
