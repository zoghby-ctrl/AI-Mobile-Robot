@echo off
setlocal
set "PYTHONUTF8=1"
pushd "%~dp0" || exit /b 1
if not defined ECU_VOICE_HOME if exist "build\voice-home.txt" set /p "ECU_VOICE_HOME="<"build\voice-home.txt"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
set "PY=python"
where py >nul 2>&1 && set "PY=py -3"
if exist "%ECU_VOICE_HOME%\venv\Scripts\python.exe" set PY="%ECU_VOICE_HOME%\venv\Scripts\python.exe"
%PY% tools\preflight\check.py %*
if errorlevel 1 goto failed
%PY% -m pc.demo --open %*
if errorlevel 1 goto failed
popd
exit /b 0

:failed
echo Check that Python 3.11 or later is installed. If the port is busy try Start-demo.cmd --port 8010.
popd
pause
exit /b 1
