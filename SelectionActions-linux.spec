# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for Selection Actions on Linux.
#
# Build on Linux (X11):
#     pip install -r requirements.txt -r requirements-dev.txt
#     pyinstaller --noconfirm SelectionActions-linux.spec
# (or just run build-linux.sh)
#
# Produces a single-file binary: dist/SelectionActions
# config.json is NOT embedded; copy it next to the binary
# (build-linux.sh does).

a = Analysis(
    ["app_main.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=["Xlib", "Xlib.display", "Xlib.X", "Xlib.ext.xtest"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SelectionActions",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # resident tool: no console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
