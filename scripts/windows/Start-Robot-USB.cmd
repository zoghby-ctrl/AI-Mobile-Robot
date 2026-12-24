@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
if not defined ECU_VOICE_HOME if exist "build\voice-home.txt" set /p "ECU_VOICE_HOME="<"build\voice-home.txt"
if not defined ECU_VOICE_HOME set "ECU_VOICE_HOME=%LOCALAPPDATA%\ECU-Robot-Voice"
if not defined ECU_VOICE_CPU set "ECU_VOICE_CPU=1"
set "MODEL=qwen3:4b-instruct-2507-q4_K_M"
set "PYTHONUTF8=1"
if not exist "%ECU_VOICE_HOME%\venv\Scripts\python.exe" (
  echo Run pc\robot_voice\Setup-once.cmd first on this laptop.
  goto failed
)
ollama show "%MODEL%" >nul 2>&1
if errorlevel 1 (
  echo Start Ollama. If missing, install the model once with ollama pull %MODEL%
  goto failed
)
echo RobotDirect - USB microphone and OLED. Close Serial Monitor and disconnect browser USB.
echo Speak when prompted. Ctrl+C ends hands-free mode.
"%ECU_VOICE_HOME%\venv\Scripts\python.exe" -m pc.robot_voice --hands-free --model "%MODEL%" %*
if errorlevel 1 goto failed
popd
exit /b 0
:failed
popd
pause
exit /b 1
