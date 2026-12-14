@echo off
chcp 65001 >nul
setlocal EnableExtensions

cd /d "%~dp0"
title Khoi Phuc Mac Dinh (Restore Naraka Graphics & Steam Config)

echo === Restoring Naraka Graphics & Steam Launch Options ===
if exist "%~dp0gfx_backup.reg" (
    reg import "%~dp0gfx_backup.reg"
    echo [RESTORE] Imported gfx_backup.reg
) else (
    echo [INFO] gfx_backup.reg not found.
)

where python >nul 2>nul
if %ERRORLEVEL%==0 (
    python "%~dp0tuner.py" --restore-gfx
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
"$steamRoots = @((Join-Path ${env:ProgramFiles(x86)} 'Steam\userdata'), (Join-Path $env:ProgramFiles 'Steam\userdata')); ^
foreach ($sr in $steamRoots) { ^
    if (Test-Path $sr) { ^
        Get-ChildItem -Path $sr -Filter 'localconfig.vdf.bak' -Recurse | ForEach-Object { ^
            $orig = $_.FullName.Substring(0, $_.FullName.Length - 4); ^
            Copy-Item $_.FullName $orig -Force; ^
            Write-Host \"[RESTORE] Restored $orig\" ^
        } ^
    } ^
}"

echo [DONE] Default settings restored.
pause
