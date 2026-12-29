@echo off
python "%~dp0serve_swagger.py"
if errorlevel 1 pause
