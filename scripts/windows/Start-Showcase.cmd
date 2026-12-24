@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
set "PYTHONUTF8=1"
if not defined ECU_VOICE_HOME if exist "build\voice-home.txt" set /p "ECU_VOICE_HOME="<"build\voice-home.txt"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
set "PY=%ECU_VOICE_HOME%\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
echo Close Serial Monitor and Start-Robot first. Start with servo and wheel power off.
echo Keep wheel power disconnected. RD5 opens the servo console only.
echo USB power only to each board. Leave V5 disconnected from the ESP32.
"%PY%" -B -m pc.robot_voice.showcase
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
popd
exit /b %RESULT%
