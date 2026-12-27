@echo off
setlocal
cd /d "%~dp0"
title LipiArc Chat - 3001
set "PYTHONUTF8=1"
if exist "D:\Python312\python.exe" (
  "D:\Python312\python.exe" -I -B app\chat.py
) else if exist "D:\OpenWebUI\venv\Scripts\python.exe" (
  "D:\OpenWebUI\venv\Scripts\python.exe" -I -B app\chat.py
) else if exist "runtime\Scripts\python.exe" (
  "runtime\Scripts\python.exe" -I -B app\chat.py
) else (
  python -I -B app\chat.py
)
if errorlevel 1 (
 echo.
 echo LipiArc Chat could not start. Check the message above.
 pause
)
