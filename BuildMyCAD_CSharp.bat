@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvarsall.bat" x64
if errorlevel 1 exit /b 1

cd /d "%~dp0"
echo [1/3] Building myCADNative (Pure C++ Core)...
msbuild myCADNative\myCADNative.vcxproj /t:Build /p:Configuration=Debug /p:Platform=x64 /m
if errorlevel 1 exit /b 1

echo [2/3] Building MyCADCLI (C++/CLI)...
msbuild MyCADCLI\MyCADCLI.vcxproj /t:Restore,Build /p:Configuration=Debug /p:Platform=x64 /m
if errorlevel 1 exit /b 1

if not exist "refs\cli" mkdir "refs\cli"
copy /Y "MyCADCLI\bin\x64\Debug\MyCADCLI.dll" "refs\cli\MyCADCLI.dll" >nul
copy /Y "MyCADCLI\bin\x64\Debug\Ijwhost.dll" "refs\cli\Ijwhost.dll" >nul

echo [3/3] Building MyCAD (C# WPF)...
msbuild MyCAD\MyCAD.csproj /t:Restore,Build /p:Configuration=Debug /p:Platform=x64 /m
if errorlevel 1 exit /b 1

echo Build completed successfully! (myCADNative + MyCADCLI + MyCAD)
