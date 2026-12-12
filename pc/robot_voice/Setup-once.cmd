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
ollama pull qwen3:4b-instruct-2507-q4_K_M
if errorlevel 1 goto ollama_failed
echo Ready. Connect the controller and run Talk-to-robot.cmd.
popd
pause
exit /b 0

:ollama_failed
echo Speech is ready. Start Ollama and rerun setup for model replies.
echo For a local test without Ollama use Talk-to-robot.cmd --typed --facts
popd
pause
exit /b 1

:failed
echo Setup stopped. Check Python 3.12, internet access and free space, then rerun.
popd
pause
exit /b 1
