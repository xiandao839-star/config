@echo off
chcp 65001 >nul
setlocal EnableExtensions

cd /d "%~dp0"
title Idris All-in-One 1-Click Optimizer (Potato GFX + Steam + NPI + Booster)

echo === [STEP 1] Applying Potato Graphics, Steam Launch Options, NVIDIA Profile & Bundle Deploy ===
where python >nul 2>nul
if %ERRORLEVEL%==0 (
    python "%~dp0tuner.py" --potato-fps --auto-setup
) else (
    echo [STEP 1] Python not found. Running built-in PowerShell Auto-Setup...
    powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$ErrorActionPreference = 'SilentlyContinue'; ^
    $base = '%~dp0'.TrimEnd('\'); ^
    $regPath = 'HKCU:\Software\24Entertainment\Naraka'; ^
    if (-not (Test-Path (Join-Path $base 'gfx_backup.reg'))) { reg export 'HKCU\Software\24Entertainment\Naraka' (Join-Path $base 'gfx_backup.reg') /y | Out-Null }; ^
    if (Test-Path $regPath) { ^
        $props = Get-ItemProperty -Path $regPath; ^
        foreach ($p in $props.PSObject.Properties) { ^
            $n = $p.Name.ToLower(); ^
            if ($n -match 'quality|shadow|antialiasing|postprocess|motionblur|bloom|ambientocclusion|volumetric|reflection') { Set-ItemProperty -Path $regPath -Name $p.Name -Value 0 } ^
            elseif ($n -match 'renderscale|render_scale') { Set-ItemProperty -Path $regPath -Name $p.Name -Value 80 } ^
        } ^
    }; ^
    $opts = '-force-d3d11 -high -USEALLAVAILABLECORES'; ^
    $steamRoots = @((Join-Path ${env:ProgramFiles(x86)} 'Steam\userdata'), (Join-Path $env:ProgramFiles 'Steam\userdata')); ^
    foreach ($sr in $steamRoots) { ^
        if (Test-Path $sr) { ^
            Get-ChildItem -Path $sr -Filter 'localconfig.vdf' -Recurse | ForEach-Object { ^
                $bak = $_.FullName + '.bak'; if (-not (Test-Path $bak)) { Copy-Item $_.FullName $bak }; ^
                $txt = Get-Content $_.FullName -Raw; ^
                if ($txt -match '\"1203220\"') { ^
                    if ($txt -match '\"1203220\"\s*\{[^}]*?\"LaunchOptions\"') { $txt = [regex]::Replace($txt, '(\"1203220\"\s*\{[^}]*?\"LaunchOptions\"\s*\")([^\"]*)(\")', \"`$1$opts`$3\", 1) } ^
                    else { $txt = [regex]::Replace($txt, '(\"1203220\"\s*\{)', \"`$1`n`t`t`t`t`t`t`\"LaunchOptions\"`t`t`\"$opts`\"\", 1) }; ^
                    Set-Content -Path $_.FullName -Value $txt -Encoding UTF8 ^
                } ^
            } ^
        } ^
    }; ^
    $ws = New-Object -ComObject WScript.Shell; ^
    $lnk = $ws.CreateShortcut((Join-Path $base 'Choi_Naraka_FPS_Cao.lnk')); ^
    $lnk.TargetPath = 'steam://rungameid/1203220//' + $opts; $lnk.Save(); ^
    $nip = Join-Path $base 'naraka_potato.nip'; ^
    if (Test-Path $nip) { ^
        $npi = Get-ChildItem -Path $base -Filter 'nvidiaProfileInspector.exe' -Recurse | Select-Object -First 1; ^
        if (-not $npi) { ^
            try { ^
                $rel = Invoke-RestMethod 'https://api.github.com/repos/Orbmu2k/nvidiaProfileInspector/releases/latest' -TimeoutSec 15; ^
                $zipUrl = ($rel.assets | Where-Object { $_.name -like '*.zip' } | Select-Object -First 1).browser_download_url; ^
                if ($zipUrl) { ^
                    $npiDir = Join-Path $base 'tools\npi'; New-Item -ItemType Directory -Force -Path $npiDir | Out-Null; ^
                    $z = Join-Path $npiDir 'npi.zip'; Invoke-WebRequest $zipUrl -OutFile $z -TimeoutSec 20; ^
                    Expand-Archive -Path $z -DestinationPath $npiDir -Force; ^
                    $npi = Get-ChildItem -Path $npiDir -Filter 'nvidiaProfileInspector.exe' -Recurse | Select-Object -First 1 ^
                } ^
            } catch {} ^
        }; ^
        if ($npi) { Start-Process -FilePath $npi.FullName -ArgumentList \"-silentImport `\"$nip`\"\" -Wait -WindowStyle Hidden } ^
    }; ^
    $req = @('config.cfg','SkillInfos.bin','ComboInfos.bin','learned.bin','Style.bin'); ^
    $outDir = Join-Path $base 'tuned_output'; ^
    if (Test-Path $outDir) { ^
        $roots = @((Split-Path $base -Parent), (Join-Path $env:USERPROFILE 'Desktop'), (Join-Path $env:USERPROFILE 'Downloads')); ^
        foreach ($r in $roots) { ^
            if (Test-Path $r) { ^
                Get-ChildItem -Path $r -Directory -Depth 2 | Where-Object { $_.FullName -ne $base -and $_.FullName -ne $outDir } | ForEach-Object { ^
                    if ((Test-Path (Join-Path $_.FullName 'SkillInfos.bin')) -and (Test-Path (Join-Path $_.FullName 'learned.bin'))) { ^
                        $bk = Join-Path $_.FullName 'backup_old_config'; New-Item -ItemType Directory -Force -Path $bk | Out-Null; ^
                        foreach ($f in $req) { $dst = Join-Path $_.FullName $f; if ((Test-Path $dst) -and -not (Test-Path (Join-Path $bk $f))) { Copy-Item $dst (Join-Path $bk $f) }; Copy-Item (Join-Path $outDir $f) $dst -Force } ^
                    } ^
                } ^
            } ^
        } ^
    }"
)

echo.
echo === [STEP 2] Starting Idris Win32 System/RAM/Cache/Input Booster ===
if exist "%~dp0idris_booster.exe" (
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
$filesRemoved = 0; [int64]$bytesFreed = 0; ^
$targets = @((Join-Path $env:LOCALAPPDATA 'NVIDIA\DXCache'), (Join-Path $env:LOCALAPPDATA 'NVIDIA\GLCache'), (Join-Path $env:LOCALAPPDATA 'D3DSCache'), (Join-Path $env:LOCALAPPDATA '24Entertainment\Naraka\Crashes')); ^
foreach ($dir in $targets) { if (Test-Path $dir) { Get-ChildItem -Path $dir -Recurse -Force -File | ForEach-Object { try { $sz = $_.Length; Remove-Item $_.FullName -Force -ErrorAction Stop; $filesRemoved++; $bytesFreed += $sz } catch {} } } }; ^
if (Test-Path $env:TEMP) { $cutoff = (Get-Date).AddHours(-1); Get-ChildItem -Path $env:TEMP -Recurse -Force -File | Where-Object { $_.LastWriteTime -lt $cutoff } | ForEach-Object { try { $sz = $_.Length; Remove-Item $_.FullName -Force -ErrorAction Stop; $filesRemoved++; $bytesFreed += $sz } catch {} } }; ^
Write-Host ('[Module A] Removed {0} files, freed {1:N2} MB.' -f $filesRemoved, ($bytesFreed / 1MB)); ^
Write-Host ('[Module B] DnsFlushResolverCache: {0}' -f [Win32Boost]::DnsFlushResolverCache()); ^
$osBefore = Get-CimInstance Win32_OperatingSystem; $freeBefore = $osBefore.FreePhysicalMemory * 1KB; ^
$regPath = 'HKCU:\Software\Policies\Google\Chrome'; if (-not (Test-Path $regPath)) { New-Item -Path $regPath -Force | Out-Null }; Set-ItemProperty -Path $regPath -Name 'BackgroundModeEnabled' -Type DWord -Value 0; ^
$bloat = @('chrome','ChromeEnterpriseCompanion','GoogleUpdate','lghub','lghub_agent','lghub_system_tray','lghub_updater'); ^
$preserve = @('Discord','steam','explorer','NarakaBladepoint','powershell','pwsh'); ^
Get-Process | ForEach-Object { if ($bloat -contains $_.ProcessName) { try { $_.Kill() } catch {} } elseif (-not ($preserve -contains $_.ProcessName) -and $_.Id -gt 4) { try { [Win32Boost]::EmptyWorkingSet($_.Handle) | Out-Null } catch {} } }; ^
$osAfter = Get-CimInstance Win32_OperatingSystem; $totalGb = ($osAfter.TotalVisibleMemorySize * 1KB) / 1GB; $freeAfter = $osAfter.FreePhysicalMemory * 1KB; ^
Write-Host ('[Module C] Total RAM: {0:N2} GB | Free before: {1:N2} GB | Free after: {2:N2} GB | Net: {3:+0.00;-0.00;0.00} GB' -f $totalGb, ($freeBefore/1GB), ($freeAfter/1GB), (($freeAfter-$freeBefore)/1GB)); ^
[Win32Boost]::timeBeginPeriod(1) | Out-Null; ^
Write-Host '[HOLD] 1.0 ms timer active & locking NarakaBladepoint to High Priority. Press Ctrl+C to exit.'; ^
try { while ($true) { Get-Process -Name 'NarakaBladepoint' -ErrorAction SilentlyContinue | ForEach-Object { try { $_.PriorityClass = 'High' } catch {} }; Start-Sleep -Seconds 5 } } finally { [Win32Boost]::timeEndPeriod(1) | Out-Null }"

:end
pause
