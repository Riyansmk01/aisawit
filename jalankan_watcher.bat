@echo off
cd /d "%~dp0code"
..\.venv\Scripts\python.exe -u watcher.py
pause
