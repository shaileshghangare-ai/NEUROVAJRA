@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=venv\Scripts\python.exe"
if not exist "%PY%" set "PY=D:\NEUROVAJRA\venv\Scripts\python.exe"
if not exist "%PY%" (
    echo Python environment missing. Follow README.md to install.
    pause
    exit /b 1
)
set "STEP=Unit tests"
echo Running %STEP% ...
"%PY%" -B -m unittest discover -s tests
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" goto failed
set "STEP=Benchmark"
echo Running %STEP% ...
"%PY%" -B benchmark.py
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" goto failed
set "STEP=Dashboard imports"
echo Running %STEP% ...
"%PY%" -B -m dashboard.app --check
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" goto failed
set "STEP=GUI controls"
echo Running %STEP% ...
"%PY%" -B gui_check.py
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" goto failed
set "STEP=Dashboard process"
echo Running %STEP% ...
"%PY%" -B -m dashboard.app
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" goto failed
echo Dashboard closed normally.
exit /b 0
:failed
echo Failed at %STEP% with exit code %CODE%.
echo Please copy the error above this line.
pause
exit /b %CODE%
