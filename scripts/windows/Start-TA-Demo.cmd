@echo off
setlocal
title ARC - ECU Robot - Ollama and USB
pushd "%~dp0..\.." || exit /b 1
set "PYTHONUTF8=1"
set "HF_HUB_OFFLINE=1"
set "ECU_VOICE_CPU=1"
if not defined ECU_VOICE_HOME if exist "build\voice-home.txt" set /p "ECU_VOICE_HOME="<"build\voice-home.txt"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
set "PY=%ECU_VOICE_HOME%\venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
set "MODE="
if /i "%~1"=="--greet" set "MODE=--greet"
if /i "%~1"=="--test-greeting" set "MODE=--test-greeting"
if /i "%~1"=="--wifi-eyes" set "MODE=--wifi-eyes"
if /i "%~1"=="--wifi-talk" set "MODE=--wifi-talk"
if /i "%~1"=="--wifi-greet" set "MODE=--wifi-greet"
if /i "%~1"=="--wifi-pair" set "MODE=--wifi-pair"
if /i "%~1"=="--wifi-auto" set "MODE=--wifi-auto"
if /i "%MODE:~0,7%"=="--wifi-" title ARC - wireless eyes
"%PY%" -B -u -m pc.robot_voice.ta_demo %MODE%
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
popd
exit /b %RESULT%
