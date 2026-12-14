@echo off
chcp 65001 >nul
setlocal EnableExtensions

cd /d "%~dp0"
title Idris All-in-One Booster (1.0ms Timer + Cache + RAM + Priority)

if exist "%~dp0idris_booster.exe" (
    echo [LAUNCHER] Found idris_booster.exe. Starting...
    "%~dp0idris_booster.exe" %*
    goto :end
)

where g++ >nul 2>nul
if %ERRORLEVEL%==0 (
    if exist "%~dp0idris_booster.cpp" (
        echo [LAUNCHER] Compiling idris_booster.cpp with g++...
        g++ -O2 -static -std=c++17 "%~dp0idris_booster.cpp" -o "%~dp0idris_booster.exe" -lwinmm -lpsapi -ladvapi32
        if exist "%~dp0idris_booster.exe" (
            "%~dp0idris_booster.exe" %*
            goto :end
        )
    )
)

where cl.exe >nul 2>nul
if %ERRORLEVEL%==0 (
    if exist "%~dp0idris_booster.cpp" (
        echo [LAUNCHER] Compiling idris_booster.cpp with cl.exe...
        cl /nologo /O2 /EHsc /std:c++17 "%~dp0idris_booster.cpp" /Fe:"%~dp0idris_booster.exe" winmm.lib psapi.lib advapi32.lib
        if exist "%~dp0idris_booster.exe" (
            "%~dp0idris_booster.exe" %*
            goto :end
        )
    )
)

echo [LAUNCHER] No C++ compiler detected. Running built-in PowerShell Win32 optimizer...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
"$ErrorActionPreference = 'SilentlyContinue'; ^
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class Win32Boost {
    [DllImport(\"winmm.dll\")] public static extern uint timeBeginPeriod(uint uPeriod);
    [DllImport(\"winmm.dll\")] public static extern uint timeEndPeriod(uint uPeriod);
    [DllImport(\"dnsapi.dll\", EntryPoint=\"DnsFlushResolverCache\")] public static extern bool DnsFlushResolverCache();
    [DllImport(\"psapi.dll\")] public static extern bool EmptyWorkingSet(IntPtr hProcess);
}
'@; ^
Write-Host '=== Idris All-in-One PowerShell Win32 Booster ==='; ^
$filesRemoved = 0; [int64]$bytesFreed = 0; ^
$targets = @( ^
    (Join-Path $env:LOCALAPPDATA 'NVIDIA\DXCache'), ^
    (Join-Path $env:LOCALAPPDATA 'NVIDIA\GLCache'), ^
    (Join-Path $env:LOCALAPPDATA 'D3DSCache'), ^
    (Join-Path $env:LOCALAPPDATA '24Entertainment\Naraka\Crashes') ^
); ^
foreach ($dir in $targets) { ^
    if (Test-Path $dir) { ^
        Get-ChildItem -Path $dir -Recurse -Force -File | ForEach-Object { ^
            try { $sz = $_.Length; Remove-Item $_.FullName -Force -ErrorAction Stop; $filesRemoved++; $bytesFreed += $sz } catch {} ^
        }; ^
        Get-ChildItem -Path $dir -Recurse -Force -Directory | Sort-Object FullName -Descending | ForEach-Object { ^
            try { if ((Get-ChildItem $_.FullName -Force | Measure-Object).Count -eq 0) { Remove-Item $_.FullName -Force -ErrorAction Stop } } catch {} ^
        } ^
    } ^
}; ^
if (Test-Path $env:TEMP) { ^
    $cutoff = (Get-Date).AddHours(-1); ^
    Get-ChildItem -Path $env:TEMP -Recurse -Force -File | Where-Object { $_.LastWriteTime -lt $cutoff } | ForEach-Object { ^
        try { $sz = $_.Length; Remove-Item $_.FullName -Force -ErrorAction Stop; $filesRemoved++; $bytesFreed += $sz } catch {} ^
    } ^
}; ^
Write-Host ('[Module A] Removed {0} files, freed {1:N2} MB.' -f $filesRemoved, ($bytesFreed / 1MB)); ^
$dnsOk = [Win32Boost]::DnsFlushResolverCache(); ^
Write-Host ('[Module B] DnsFlushResolverCache: {0}' -f $dnsOk); ^
$osBefore = Get-CimInstance Win32_OperatingSystem; ^
$freeBefore = $osBefore.FreePhysicalMemory * 1KB; ^
$regPath = 'HKCU:\Software\Policies\Google\Chrome'; ^
if (-not (Test-Path $regPath)) { New-Item -Path $regPath -Force | Out-Null }; ^
Set-ItemProperty -Path $regPath -Name 'BackgroundModeEnabled' -Type DWord -Value 0; ^
$bloat = @('chrome','ChromeEnterpriseCompanion','GoogleUpdate','lghub','lghub_agent','lghub_system_tray','lghub_updater'); ^
$preserve = @('Discord','steam','explorer','NarakaBladepoint','powershell','pwsh'); ^
Get-Process | ForEach-Object { ^
    if ($bloat -contains $_.ProcessName) { try { $_.Kill() } catch {} } ^
    elseif (-not ($preserve -contains $_.ProcessName) -and $_.Id -gt 4) { try { [Win32Boost]::EmptyWorkingSet($_.Handle) | Out-Null } catch {} } ^
}; ^
$osAfter = Get-CimInstance Win32_OperatingSystem; ^
$totalGb = ($osAfter.TotalVisibleMemorySize * 1KB) / 1GB; ^
$freeAfter = $osAfter.FreePhysicalMemory * 1KB; ^
Write-Host ('[Module C] Total RAM: {0:N2} GB | Free before: {1:N2} GB | Free after: {2:N2} GB | Net: {3:+0.00;-0.00;0.00} GB' -f $totalGb, ($freeBefore/1GB), ($freeAfter/1GB), (($freeAfter-$freeBefore)/1GB)); ^
[Win32Boost]::timeBeginPeriod(1) | Out-Null; ^
Write-Host '[Module D] 1.0 ms timer resolution active.'; ^
$bundleDir = if (Test-Path '.\tuned_output') { '.\tuned_output' } else { '.' }; ^
$req = @('config.cfg','SkillInfos.bin','ComboInfos.bin','learned.bin','Style.bin'); ^
$cnt = ($req | Where-Object { Test-Path (Join-Path $bundleDir $_) }).Count; ^
Write-Host ('[Module E] Bundle {0}: {1}/5 config files present.' -f $bundleDir, $cnt); ^
Write-Host '[HOLD] Keeping 1.0 ms timer active & locking NarakaBladepoint to High Priority. Press Ctrl+C to exit.'; ^
try { ^
    while ($true) { ^
        Get-Process -Name 'NarakaBladepoint' -ErrorAction SilentlyContinue | ForEach-Object { try { $_.PriorityClass = 'High' } catch {} }; ^
        Start-Sleep -Seconds 5 ^
    } ^
} finally { [Win32Boost]::timeEndPeriod(1) | Out-Null }"

:end
pause
