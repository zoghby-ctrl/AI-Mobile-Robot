@echo off
setlocal
set "PYTHONUTF8=1"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
for %%D in ("%ECU_VOICE_HOME%") do set "ECU_VOICE_HOME=%%~fD"
set "PY=%ECU_VOICE_HOME%\venv\Scripts\python.exe"
if not exist "%PY%" (
    echo Run Setup-once.cmd first, or set ECU_VOICE_HOME to your existing installation.
    pause
    exit /b 1
)
pushd "%~dp0..\.." || exit /b 1
"%PY%" -m pc.robot_voice %*
set "RESULT=%ERRORLEVEL%"
popd
if not "%RESULT%"=="0" pause
exit /b %RESULT%
