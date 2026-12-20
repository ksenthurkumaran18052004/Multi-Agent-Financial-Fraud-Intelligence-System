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
set "STREAMLIT_THEME_BASE=dark"
set "STREAMLIT_THEME_PRIMARY_COLOR=#35D4BA"
set "STREAMLIT_THEME_BACKGROUND_COLOR=#0A1322"
set "STREAMLIT_THEME_SECONDARY_BACKGROUND_COLOR=#142438"
set "STREAMLIT_THEME_TEXT_COLOR=#EEF5FF"
set "STREAMLIT_THEME_BORDER_COLOR=#344861"
set "STREAMLIT_THEME_PADDING_TOP=1rem"
set "STREAMLIT_CLIENT_TOOLBAR_MODE=minimal"
"%PY%" -m streamlit run local_demo.py --server.address=127.0.0.1 --server.port=8501 --server.headless=false --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=false
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check the error above. Use Python 3.11 to 3.13 and a free port 8501.
pause
exit /b 1
