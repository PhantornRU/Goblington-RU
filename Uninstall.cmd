@echo off
chcp 65001 >nul
py -3.15 -B "%~dp0tools\install_mod.py" uninstall %*
set "gob_ru_error=%errorlevel%"
pause
exit /b %gob_ru_error%
