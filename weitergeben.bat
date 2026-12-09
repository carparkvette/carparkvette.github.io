@echo off
rem Doppelklick: baut eine ZIP-Datei zum Weitergeben (ohne deine Passwörter) auf den Schreibtisch.
chcp 65001 >nul
cd /d "%~dp0"
python -X utf8 paket_bauen.py
echo.
pause
