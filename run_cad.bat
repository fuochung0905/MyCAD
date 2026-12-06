@echo off
setlocal
set "PYTHON_EXE=D:\packman-repo\python\3.12.14-nv3-windows-x86_64\python.exe"
set "QT_LOGGING_RULES=qt.core.font.warning=false;*.warning=false"
cd /d "%~dp0"

echo Starting MyCAD Studio (Python / PySide6)...
"%PYTHON_EXE%" main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo MyCAD Python exited with error code %ERRORLEVEL%.
    pause
)
