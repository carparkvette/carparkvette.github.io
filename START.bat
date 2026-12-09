@echo off
rem Doppelklick auf diese Datei: sucht alle C5-Angebote und oeffnet die Uebersicht.
chcp 65001 >nul
cd /d "%~dp0"
python main.py %*
echo.
pause
