@echo off
setlocal
cd /d "%~dp0"
title LipiArc Lab - 3004
set "PYTHONUTF8=1"
if exist "runtime\.installed" (
  "runtime\Scripts\python.exe" -I -B app\hub.py
) else if exist "D:\NeuralObservatory\.venv\Scripts\python.exe" (
  "D:\NeuralObservatory\.venv\Scripts\python.exe" -I -B app\hub.py
) else if exist "D:\Python312\python.exe" (
  "D:\Python312\python.exe" -I -B app\hub.py
) else (
  python -I -B app\hub.py
)
if errorlevel 1 (
 echo.
 echo Could not open LipiArc Lab. Check the message above. Use Windows Python 3.12 x64.
 pause
)
