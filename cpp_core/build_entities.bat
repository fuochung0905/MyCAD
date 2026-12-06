@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo Compiling MyCAD Native C++ AutoCAD Entity System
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

set "PY_INCLUDE=d:\packman-repo\python\3.12.14-nv3-windows-x86_64\include"
set "PY_LIB=d:\packman-repo\python\3.12.14-nv3-windows-x86_64\libs\python312.lib"
set "PYBIND_INCLUDE=D:\packman-repo\python\3.12.14-nv3-windows-x86_64\Lib\site-packages\pybind11\include"

echo Compiling C++ Entity Extension cad_entities_cpp.pyd with /O2 /bigobj /std:c++17 from modular entities/*.cpp ...
cl /O2 /bigobj /LD /EHsc /std:c++17 /W3 /Iinclude /I"%PY_INCLUDE%" /I"%PYBIND_INCLUDE%" src\geometry_core.cpp src\entities\*.cpp src\entity_python_bind.cpp /Fe:bin\cad_entities_cpp.pyd "%PY_LIB%" /link /DLL

if errorlevel 1 (
    echo Build FAILED!
    exit /b 1
)

powershell -Command "Unblock-File '%~dp0bin\cad_entities_cpp.pyd'"

echo Copying cad_entities_cpp.pyd to core and core/domain ...
copy /Y "%~dp0bin\cad_entities_cpp.pyd" "%~dp0..\core\domain\cad_entities_cpp.pyd"
copy /Y "%~dp0bin\cad_entities_cpp.pyd" "%~dp0..\core\cad_entities_cpp.pyd"
copy /Y "%~dp0bin\cad_entities_cpp.pyd" "%~dp0..\cad_entities_cpp.pyd"

echo Build SUCCESS! Generated cad_entities_cpp.pyd
exit /b 0
