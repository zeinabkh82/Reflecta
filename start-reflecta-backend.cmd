@echo off
setlocal
cd /d "%~dp0backend" || exit /b 1
set "PYTHONPATH=%~dp0;%PYTHONPATH%"
python manage.py runserver
exit /b %errorlevel%
