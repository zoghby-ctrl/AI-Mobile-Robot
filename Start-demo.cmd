@echo off
setlocal
set "PYTHONUTF8=1"
pushd "%~dp0" || exit /b 1
set "PY=python"
where py >nul 2>&1 && set "PY=py -3"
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
