@echo off
setlocal
title ARC - wireless eyes
echo ARC Wi-Fi eyes - keep wheel and servo power disconnected.
echo Keep the Uno's soldered power leads separately insulated.
if /i "%~1"=="pair" (
  echo Use ESP32 laptop USB only for pairing. Leave V5 disconnected.
) else (
  echo Join ARC-Eyes in Windows first. Run Start-ARC-WiFi.cmd pair for the key.
)
set "MODE=--wifi-eyes"
if /i "%~1"=="pair" set "MODE=--wifi-pair"
if /i "%~1"=="talk" set "MODE=--wifi-talk"
if /i "%~1"=="greet" set "MODE=--wifi-greet"
if /i "%~1"=="auto" set "MODE=--wifi-auto"
call "%~dp0Start-TA-Demo.cmd" %MODE%
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" if "%MODE%"=="--wifi-pair" pause
exit /b %RESULT%
