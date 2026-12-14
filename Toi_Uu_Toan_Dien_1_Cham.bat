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
title Idris All-in-One 1-Click Optimizer

echo [1/5] Kiem tra Python va tuner.py...
where python >nul 2>nul
if errorlevel 1 (
    echo [LOI] Khong tim thay python trong PATH.
    goto :fail
)
if not exist "%~dp0tuner.py" (
    echo [LOI] Khong tim thay tuner.py
    goto :fail
)
python "%~dp0tuner.py" --idris-full-loop-v4
if errorlevel 1 (
    echo [LOI] tuner.py --idris-full-loop-v4 that bai.
    goto :fail
)

echo [2/5] Ap dung Potato Graphics va Steam Launch Options...
python "%~dp0tuner.py" --potato-fps --auto-setup
if errorlevel 1 (
    echo [LOI] tuner.py --potato-fps --auto-setup that bai.
    goto :fail
)

echo [3/5] Kiem tra NVIDIA Profile Inspector va naraka_potato.nip...
if not exist "%~dp0naraka_potato.nip" (
    echo [CANH BAO] Khong tim thay naraka_potato.nip
) else if exist "%~dp0tools\npi\nvidiaProfileInspector.exe" (
    "%~dp0tools\npi\nvidiaProfileInspector.exe" -silentImport "%~dp0naraka_potato.nip"
) else if exist "%~dp0nvidiaProfileInspector.exe" (
    "%~dp0nvidiaProfileInspector.exe" -silentImport "%~dp0naraka_potato.nip"
) else (
    echo [CANH BAO] Khong tim thay nvidiaProfileInspector.exe
)

echo [4/5] Kiem tra bo 5 tep trong tuned_output...
if not exist "%~dp0tuned_output\config.cfg" (
    echo [LOI] Khong tim thay tuned_output\config.cfg
    goto :fail
)

echo [5/5] Khoi chay Win32 Booster...
if exist "%~dp0idris_booster.exe" (
    "%~dp0idris_booster.exe" %*
    goto :done
)
if not exist "%~dp0idris_booster.cpp" (
    echo [CANH BAO] Khong tim thay idris_booster.exe va idris_booster.cpp, dung tuner.py --boost-all.
    python "%~dp0tuner.py" --boost-all
    if errorlevel 1 goto :fail
    goto :done
)
where g++ >nul 2>nul
if not errorlevel 1 (
    g++ -O2 -static -std=c++17 "%~dp0idris_booster.cpp" -o "%~dp0idris_booster.exe" -lwinmm -lpsapi -ladvapi32
    if exist "%~dp0idris_booster.exe" (
        "%~dp0idris_booster.exe" %*
        goto :done
    )
)
python "%~dp0tuner.py" --boost-all
if errorlevel 1 goto :fail

:done
echo [HOAN TAT] Da toi uu xong.
echo.
pause
exit /b 0

:fail
echo [THAT BAI] Vui long kiem tra thong bao loi o tren.
echo.
pause
exit /b 1
