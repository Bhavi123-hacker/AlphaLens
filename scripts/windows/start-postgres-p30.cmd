@echo off
setlocal
cd /d "D:\al-research\p28-worktree"
set "PY=D:\al-research\p28-worktree\.local-data\completion-runtime\venv\Scripts\python.exe"
if not exist "%PY%" exit /b 2
set "PYTHONPATH=D:\al-research\p28-worktree\.campaign-worktree;D:\al-research\p28-worktree\.campaign-worktree\apps\api\src"
"%PY%" -m scripts.p30_local_database start
exit /b %errorlevel%
