@echo off
setlocal
cd /d "D:\al-research\p28-worktree\.campaign-worktree"
set "PY=D:\al-research\p28-worktree\.local-data\completion-runtime\venv\Scripts\python.exe"
if not exist "%PY%" exit /b 2
set "SRC=D:\al-research\p28-worktree\.campaign-worktree"
set "CFG=D:\al-research\p28-worktree\.local-data\private-v1-release\config-saved-refresh-20261102.json"
set "PYTHONPATH=%SRC%;%SRC%\apps\api\src;%SRC%\ml\data\src;%SRC%\ml\features\src;%SRC%\ml\labels\src;%SRC%\ml\training\src;%SRC%\ml\evaluation\src;%SRC%\backtesting\src;%SRC%\decision\src;%SRC%\portfolio\src"

"%PY%" -c "import socket, sys, time; ok = any((lambda: (s := socket.socket(), s.settimeout(1), r := (s.connect_ex(('127.0.0.1', 15430)) == 0), s.close(), r)[-1])() or time.sleep(1) for _ in range(30)); sys.exit(0 if ok else 3)"
if errorlevel 1 exit /b %errorlevel%
"%PY%" -c "import socket, sys; s = socket.socket(); s.settimeout(1); up = (s.connect_ex(('127.0.0.1', 8041)) == 0); s.close(); sys.exit(10 if up else 0)"
if errorlevel 10 exit /b 0
if errorlevel 1 exit /b %errorlevel%

"%PY%" -m alphalens_api.local.cli --config "%CFG%" start
exit /b %errorlevel%
