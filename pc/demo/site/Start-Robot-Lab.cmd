@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "HF_HUB_OFFLINE=1"
if not defined ECU_ROBOT_ROOT if defined OneDriveCommercial set "ECU_ROBOT_ROOT=%OneDriveCommercial%\Documents\ChatGPT\AI Mobile Robot\AI-Mobile-Robot"
if not defined ECU_VOICE_HOME if defined ECU_ROBOT_ROOT if exist "%ECU_ROBOT_ROOT%\build\voice-home.txt" set /p "ECU_VOICE_HOME="<"%ECU_ROBOT_ROOT%\build\voice-home.txt"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
set "PY=python"
if exist "%ECU_VOICE_HOME%\venv\Scripts\python.exe" set "PY=%ECU_VOICE_HOME%\venv\Scripts\python.exe"
set "PAGE=index.html"
if not exist "index.html" set "PAGE=ECU Robot Lab.html"
"%PY%" -B robot_lab.py --page "%PAGE%" %*
if errorlevel 1 (
  echo Check Python 3.11 or newer and keep all Robot Lab files together.
  popd
  pause
  exit /b 1
)
popd
