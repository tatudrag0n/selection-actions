@echo off
rem Build a single-file SelectionActions.exe with PyInstaller.
rem This must be run on Windows (PyInstaller cannot cross-compile).
cd /d %~dp0
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m PyInstaller --noconfirm SelectionActions.spec
copy /Y config.json dist\config.json >nul
echo.
echo Done: dist\SelectionActions.exe
echo Keep config.json next to the exe if you want to change settings.
pause
