@echo off
setlocal
echo ARC visitor mode - ESP32 and Uno over USB. Close Serial Monitor first.
echo Keep wheels, servos and external V5 disconnected. Use only the sensor buck.
echo Always switch off the battery and buck before disconnecting ESP32 USB.
if /i "%~1"=="test" (
    call "%~dp0Start-TA-Demo.cmd" --test-greeting
) else (
    call "%~dp0Start-TA-Demo.cmd" --greet
)
exit /b %ERRORLEVEL%
