@echo off
setlocal
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
python -m config26 %*
exit /b %ERRORLEVEL%
