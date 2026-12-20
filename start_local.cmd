@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-local\Scripts\python.exe" (
  python -m venv .venv-local || goto failed
)
set "PY=.venv-local\Scripts\python.exe"
fc /b requirements-local.txt .venv-local\installed.txt >nul 2>&1
if errorlevel 1 (
  "%PY%" -m pip install --disable-pip-version-check -r requirements-local.txt || goto failed
  copy /y requirements-local.txt .venv-local\installed.txt >nul
)
"%PY%" -m streamlit run local_demo.py --server.address=127.0.0.1 --server.port=8501 --server.headless=false --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=false
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check the error above. Use Python 3.11 to 3.13 and a free port 8501.
pause
exit /b 1
