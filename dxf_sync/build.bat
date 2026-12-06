@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo Compiling MyCAD DXF Sync Engine (C++17, MSVC x64)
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

echo Compiling C++ DXF Sync Shared Library (bin\dxf_sync.dll)...
cl /O2 /LD /EHsc /std:c++17 /W3 /I. /DDXF_SYNC_EXPORTS ^
   Exchange\DXF\DXFReader.cpp ^
   Exchange\DXF\DXFWriter.cpp ^
   Exchange\DXF\EntityMapper.cpp ^
   c_api\dxf_sync_c_api.cpp ^
   /Fe:bin\dxf_sync.dll /Fo:bin\

if errorlevel 1 (
    echo Building DLL FAILED!
    exit /b 1
)

echo Compiling C++ DXF Sync Test Suite (bin\test_dxf_sync.exe)...
cl /O2 /EHsc /std:c++17 /W3 /I. ^
   Exchange\DXF\DXFReader.cpp ^
   Exchange\DXF\DXFWriter.cpp ^
   Exchange\DXF\EntityMapper.cpp ^
   tests\test_dxf_sync.cpp ^
   /Fe:bin\test_dxf_sync.exe /Fo:bin\

if errorlevel 1 (
    echo Building Test Suite FAILED!
    exit /b 1
)

powershell -Command "Unblock-File '%~dp0bin\dxf_sync.dll' -ErrorAction SilentlyContinue"

echo Build SUCCESS! Generated bin\dxf_sync.dll and bin\test_dxf_sync.exe
exit /b 0
