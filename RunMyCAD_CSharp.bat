@echo off
setlocal
cd /d "%~dp0"
set "EXE=MyCAD\bin\x64\Debug\net8.0-windows\MyCAD.exe"
if not exist "%EXE%" (
    call BuildMyCAD_CSharp.bat
    if errorlevel 1 exit /b 1
)
start "" "%EXE%"
