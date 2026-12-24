@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
set "PYTHONUTF8=1"
set "HF_HUB_OFFLINE=1"
set "ECU_VOICE_CPU=1"
if not defined ECU_VOICE_HOME if exist "build\voice-home.txt" set /p "ECU_VOICE_HOME="<"build\voice-home.txt"
if not defined ECU_VOICE_HOME if exist "E:\ECU-Robot-Voice\venv\Scripts\python.exe" set "ECU_VOICE_HOME=E:\ECU-Robot-Voice"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
set "PY=%ECU_VOICE_HOME%\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
echo RobotDirect 04 - close Serial Monitor first. Use only one ESP32 power source.
"%PY%" -B -m pc.robot_voice.direct %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" (
  echo Use Start-Robot.cmd --port COM5 for a specific USB port, or Start-Robot-WiFi.cmd after pairing.
  pause
)
popd
exit /b %RESULT%
