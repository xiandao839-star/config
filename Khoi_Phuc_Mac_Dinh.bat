@echo off
chcp 65001 >nul
setlocal EnableExtensions

net session >nul 2>&1
if not %ERRORLEVEL%==0 (
    echo [INFO] Dang xin quyen Administrator...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
title Khoi Phuc Mac Dinh

echo [1/3] Kiem tra gfx_backup.reg...
if exist "%~dp0gfx_backup.reg" (
    reg import "%~dp0gfx_backup.reg"
    if errorlevel 1 (
        echo [LOI] Khong the import gfx_backup.reg
        goto :fail
    )
    echo [OK] Da khoi phuc gfx_backup.reg
) else (
    echo [INFO] Khong tim thay gfx_backup.reg
)

echo [2/3] Khoi phuc cau hinh LocalLow 3 tang...
if exist "%~dp0tuner.exe" (
    "%~dp0tuner.exe" --restore-gfx
    if errorlevel 1 (
        echo [LOI] tuner.exe --restore-gfx that bai.
        goto :fail
    )
    goto :step3_restore
)
if not exist "%~dp0tuner.py" goto :restore_netcafe
python -c "import sys" >nul 2>nul
if not errorlevel 1 (
    python "%~dp0tuner.py" --restore-gfx
    if errorlevel 1 (
        echo [LOI] python tuner.py --restore-gfx that bai.
        goto :fail
    )
    goto :step3_restore
)
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    py -3 "%~dp0tuner.py" --restore-gfx
    if errorlevel 1 (
        echo [LOI] py -3 tuner.py --restore-gfx that bai.
        goto :fail
    )
    goto :step3_restore
)

:restore_netcafe
echo [INFO] May khong co Python - Khoi phuc LocalLow bang PowerShell...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue';$ll=Join-Path $env:USERPROFILE 'AppData\LocalLow\24Entertainment\Naraka';if(Test-Path $ll){Get-ChildItem -Path $ll -Filter '*.bak' -Recurse | ForEach-Object{$o=$_.FullName.Substring(0,$_.FullName.Length-4);Copy-Item $_.FullName $o -Force;Write-Host ('[OK] Da khoi phuc '+$o)}}"
if errorlevel 1 (
    echo [LOI] Khoi phuc LocalLow bang PowerShell that bai.
    goto :fail
)

:step3_restore
echo [3/3] Khoi phuc Steam localconfig.vdf.bak...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue';$roots=@((Join-Path ${env:ProgramFiles(x86)} 'Steam\userdata'),(Join-Path $env:ProgramFiles 'Steam\userdata'));foreach($r in $roots){if(Test-Path $r){Get-ChildItem -Path $r -Filter 'localconfig.vdf.bak' -Recurse | ForEach-Object{$o=$_.FullName.Substring(0,$_.FullName.Length-4);Copy-Item $_.FullName $o -Force;Write-Host ('[OK] Da khoi phuc '+$o)}}}"

echo.
echo [HOAN TAT] Da khoi phuc cai dat mac dinh.
echo.
pause
exit /b 0

:fail
echo.
echo [THAT BAI] Khoi phuc gap loi.
echo.
pause
exit /b 1
