@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo Compiling MyCAD High-Performance C++ Core Engine
echo ========================================================

set "VCVARS=C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvarsall.bat"

if not exist "!VCVARS!" (
    echo Error: Visual Studio vcvarsall.bat not found at !VCVARS!
    exit /b 1
)

call "!VCVARS!" x64
if errorlevel 1 (
    echo Failed to initialize x64 MSVC environment.
    exit /b 1
)

cd /d "%~dp0"
if not exist "bin" mkdir "bin"

if not exist "..\refs\native" mkdir "..\refs\native"

echo Compiling C++ Core DLL with /O2 /std:c++17 ...
cl /O2 /LD /EHsc /std:c++17 /W3 /Iinclude src\geometry_core.cpp src\spatial_core.cpp src\selection_core.cpp src\lod_core.cpp src\command_core.cpp src\cad_math_core.cpp src\cad_snap_core.cpp src\cad_core_c_api.cpp src\gs_view.cpp /Fe:..\refs\native\cad_core.dll /Fo:bin\ /link /IMPLIB:..\refs\native\cad_core.lib opengl32.lib user32.lib gdi32.lib

if errorlevel 1 (
    echo Build FAILED!
    exit /b 1
)

copy /Y "..\refs\native\cad_core.dll" "bin\cad_core.dll" >nul 2>&1
copy /Y "..\refs\native\cad_core.lib" "bin\cad_core.lib" >nul 2>&1
powershell -Command "Unblock-File '%~dp0..\refs\native\cad_core.dll'"

echo Build SUCCESS! Generated bin\cad_core.dll
exit /b 0
