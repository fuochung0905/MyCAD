param(
    [string]$Configuration = "Debug",
    [string]$Platform = "x64"
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$sdk  = Join-Path $root "SDK"

$incDir = Join-Path $sdk "include"
$libDir = Join-Path $sdk "lib\$Platform"
$binDir = Join-Path $sdk "bin\$Platform"
$smpDir = Join-Path $sdk "samples\HelloArxPlugin"

New-Item -ItemType Directory -Force -Path $incDir, $libDir, $binDir, $smpDir | Out-Null

# 1. Public C++ headers (.h)
Copy-Item -Path (Join-Path $root "cpp_core\include\*") -Destination $incDir -Recurse -Force

# 2. Import library (.lib)
$nativeLib = Join-Path $root "refs\native\cad_core.lib"
if (Test-Path $nativeLib) {
    Copy-Item -Path $nativeLib -Destination $libDir -Force
}

# 3. Runtime DLLs (.dll)
$nativeDll = Join-Path $root "refs\native\cad_core.dll"
if (Test-Path $nativeDll) {
    Copy-Item -Path $nativeDll -Destination $binDir -Force
}
Get-ChildItem -LiteralPath (Join-Path $root "refs\native") -Filter "TK*.dll" -File |
    Copy-Item -Destination $binDir -Force
$assimpDll = Join-Path $root "refs\native\assimp-vc145-mtd.dll"
if (Test-Path $assimpDll) {
    Copy-Item -LiteralPath $assimpDll -Destination $binDir -Force
}

$cliDll = Join-Path $root "MyCADCLI\bin\$Platform\$Configuration\MyCADCLI.dll"
if (Test-Path $cliDll) {
    Copy-Item -Path $cliDll -Destination $binDir -Force
}

$compatDll = Join-Path $root "MyCAD.AutoCAD.Compat\bin\$Platform\$Configuration\net8.0-windows\MyCAD.AutoCAD.Compat.dll"
if (Test-Path $compatDll) {
    Copy-Item -Path $compatDll -Destination $binDir -Force
}
$fileIoDll = Join-Path $root "MyCAD\bin\$Platform\$Configuration\net8.0-windows\ACadSharp.dll"
if (Test-Path $fileIoDll) {
    Copy-Item -LiteralPath $fileIoDll -Destination $binDir -Force
}

Write-Host "[MyCAD SDK] Published .h -> $incDir | .lib -> $libDir | .dll -> $binDir"
