@echo off
rem Doppelklick: richtet den Corvette-C5-Sucher auf diesem PC ein.
chcp 65001 >nul
cd /d "%~dp0"
title Corvette-C5-Sucher einrichten
set "PY="

rem Ist Python schon da?
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"

if not defined PY (
  echo Python fehlt noch - es wird jetzt kostenlos installiert. Das dauert 1-3 Minuten ...
  echo.
  winget install -e --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
)

if not defined PY (
  echo.
  echo Python konnte nicht automatisch installiert werden.
  echo Bitte von https://www.python.org/downloads/ installieren
  echo und dabei unten "Add python.exe to PATH" anhaken. Danach diese Datei nochmal starten.
  pause
  exit /b 1
)

"%PY%" -X utf8 einrichten.py
echo.
pause
