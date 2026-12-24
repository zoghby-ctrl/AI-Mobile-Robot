@echo off
setlocal
echo ARC hands-free greeter. Uses the laptop mic and speakers after a greeting.
echo Keep motion feeds isolated. Automatic detection needs sensor power.
echo If the sensor is offline, press G in this window to greet manually.
call "%~dp0Start-ARC-WiFi.cmd" auto
