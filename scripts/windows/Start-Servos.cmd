@echo off
setlocal
title Robot - USB Servo Control
pushd "%~dp0..\.." || exit /b 1
set "PYTHONUTF8=1"
if not defined ECU_VOICE_HOME if exist "build\voice-home.txt" set /p "ECU_VOICE_HOME="<"build\voice-home.txt"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
set "PY=%ECU_VOICE_HOME%\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
echo Servo-only showcase. Close Serial Monitor first.
"%PY%" -B -u -m pc.robot_voice.servo_only
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
popd
exit /b %RESULT%
