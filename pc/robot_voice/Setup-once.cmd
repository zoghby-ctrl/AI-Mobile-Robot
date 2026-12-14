@echo off
setlocal
set "PYTHONUTF8=1"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
for %%D in ("%ECU_VOICE_HOME%") do set "ECU_VOICE_HOME=%%~fD"
pushd "%~dp0..\.." || exit /b 1
set "PY=%ECU_VOICE_HOME%\venv\Scripts\python.exe"
if not exist "%PY%" (
    py -3.12 -m venv "%ECU_VOICE_HOME%\venv"
    if errorlevel 1 goto failed
)
"%PY%" -m pip install -r "pc\robot_voice\voice-requirements.txt"
if errorlevel 1 goto failed
"%PY%" -m pc.robot_voice.prepare_voice
if errorlevel 1 goto failed
"%PY%" -m pc.robot_voice.cache_answers
if errorlevel 1 goto failed
echo Ready. Connect the controller and run Talk-to-robot.cmd.
popd
pause
exit /b 0

:failed
echo Setup stopped. Check Python 3.12, internet access and free space, then rerun.
popd
pause
exit /b 1
