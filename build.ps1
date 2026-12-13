$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$source = Join-Path $PSScriptRoot 'github发布\源码'
New-Item -ItemType Directory -Path 'build' -Force | Out-Null
python -c "from overlay.window import application, icon, GOLD; app=application(); assert icon('orbit',GOLD).pixmap(96,96).save('build/orbit.ico','ICO')"
if ($LASTEXITCODE -ne 0) { throw 'Could not draw the app icon' }
python -m PyInstaller --noconfirm --windowed --onedir --name OrbitHD2 --icon build/orbit.ico --log-level WARN --paths $source --add-data "$source\*.json;." --add-data "overlay/style.qss;overlay" --add-data "github发布/LICENSE;." orbit.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $compiler /nologo /target:winexe /optimize+ /win32icon:build\orbit.ico /reference:System.Windows.Forms.dll /out:dist\OrbitHD2\OrbitSteam.exe OrbitSteam.cs
if ($LASTEXITCODE -ne 0) { throw 'Steam launcher build failed' }
Copy-Item -LiteralPath 'github发布\LICENSE' -Destination 'dist\OrbitHD2\LICENSE.txt'
if (Test-Path -LiteralPath 'ORBIT.md') {
    Copy-Item -LiteralPath 'ORBIT.md' -Destination 'dist\OrbitHD2\README.md'
}
Write-Output (Resolve-Path -LiteralPath 'dist\OrbitHD2\OrbitHD2.exe').Path
