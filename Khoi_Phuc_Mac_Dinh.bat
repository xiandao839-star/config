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

echo [2/3] Khoi phuc qua tuner.py --restore-gfx...
where python >nul 2>nul
if not errorlevel 1 (
    if exist "%~dp0tuner.py" (
        python "%~dp0tuner.py" --restore-gfx
        if errorlevel 1 (
            echo [LOI] tuner.py --restore-gfx that bai.
            goto :fail
        )
    ) else (
        echo [CANH BAO] Khong tim thay tuner.py
    )
) else (
    echo [CANH BAO] Khong tim thay python trong PATH.
)

echo [3/3] Khoi phuc Steam localconfig.vdf.bak...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$roots=@((Join-Path ${env:ProgramFiles(x86)} 'Steam\userdata'),(Join-Path $env:ProgramFiles 'Steam\userdata')); foreach($r in $roots){ if(Test-Path $r){ Get-ChildItem -Path $r -Filter 'localconfig.vdf.bak' -Recurse | ForEach-Object { $o=$_.FullName.Substring(0,$_.FullName.Length-4); Copy-Item $_.FullName $o -Force; Write-Host "[OK] Da khoi phuc $o" } } }"

echo [HOAN TAT] Da khoi phuc cai dat mac dinh.
echo.
pause
exit /b 0

:fail
echo [THAT BAI] Khoi phuc gap loi.
echo.
pause
exit /b 1
