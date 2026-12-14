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
title Idris All-in-One 1-Click Optimizer - Net Cafe Ready

set "RUNNER_MODE=NONE"
set "PY_CMD="

if exist "%~dp0tuner.exe" (
    set "RUNNER_MODE=EXE"
    echo [INFO] Uu tien 1: Phat hien tuner.exe doc lap.
    goto :runner_ready
)

if not exist "%~dp0tuner.py" goto :check_netcafe

python -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "RUNNER_MODE=PY"
    set "PY_CMD=python"
    echo [INFO] Uu tien 2: Phat hien python he thong va tuner.py.
    goto :runner_ready
)

py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 (
    set "RUNNER_MODE=PY"
    set "PY_CMD=py -3"
    echo [INFO] Uu tien 2: Phat hien py -3 he thong va tuner.py.
    goto :runner_ready
)

:check_netcafe
if not exist "%~dp0tuned_output\config.cfg" goto :missing_runner_and_bundle
if not exist "%~dp0tuned_output\SkillInfos.bin" goto :missing_runner_and_bundle
if not exist "%~dp0tuned_output\ComboInfos.bin" goto :missing_runner_and_bundle
if not exist "%~dp0tuned_output\learned.bin" goto :missing_runner_and_bundle
if not exist "%~dp0tuned_output\Style.bin" goto :missing_runner_and_bundle
set "RUNNER_MODE=NETCAFE"
echo [INFO] May khong co Python - Su dung bo 5 file cau hinh da xuat san trong tuned_output\
goto :runner_ready

:missing_runner_and_bundle
echo [LOI] Khong tim thay tuner.exe, Python va thieu du 5 tep trong tuned_output\
goto :fail

:runner_ready
echo.
echo [1/5] Chuan bi bo 5 file cau hinh toi uu...
if "%RUNNER_MODE%"=="EXE" goto :step1_exe
if "%RUNNER_MODE%"=="PY" goto :step1_py
echo [INFO] Che do Quan Net - Dung truc tiep bo 5 file da xuat san trong tuned_output\
goto :step2

:step1_exe
if not exist "%~dp0config.cfg" goto :step1_skip
if not exist "%~dp0SkillInfos.bin" goto :step1_skip
"%~dp0tuner.exe" --idris-full-loop-v4
if errorlevel 1 (
    echo [LOI] tuner.exe --idris-full-loop-v4 that bai.
    goto :fail
)
goto :step2

:step1_py
if not exist "%~dp0config.cfg" goto :step1_skip
if not exist "%~dp0SkillInfos.bin" goto :step1_skip
%PY_CMD% "%~dp0tuner.py" --idris-full-loop-v4
if errorlevel 1 (
    echo [LOI] tuner.py --idris-full-loop-v4 that bai.
    goto :fail
)
goto :step2

:step1_skip
echo [INFO] Bo qua tao lai preset vi su dung san tuned_output\

:step2
echo.
echo [2/5] Ap dung Potato Graphics, Steam Launch Options va chep bo 5 file...
if "%RUNNER_MODE%"=="EXE" (
    "%~dp0tuner.exe" --potato-fps --auto-setup
    if errorlevel 1 (
        echo [LOI] tuner.exe --potato-fps --auto-setup that bai.
        goto :fail
    )
    goto :step3
)
if "%RUNNER_MODE%"=="PY" (
    %PY_CMD% "%~dp0tuner.py" --potato-fps --auto-setup
    if errorlevel 1 (
        echo [LOI] tuner.py --potato-fps --auto-setup that bai.
        goto :fail
    )
    goto :step3
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue';$q=[char]34;$base=(Get-Location).Path;$regBak=Join-Path $base 'gfx_backup.reg';if(-not (Test-Path $regBak)){reg export 'HKCU\Software\24Entertainment\Naraka' $regBak /y | Out-Null};$rp='HKCU:\Software\24Entertainment\Naraka';if(Test-Path $rp){$props=Get-ItemProperty -Path $rp;foreach($p in $props.PSObject.Properties){$n=$p.Name.ToLower();if($n -match 'quality|shadow|antialiasing|postprocess|motionblur|bloom|ambientocclusion|volumetric|reflection'){Set-ItemProperty -Path $rp -Name $p.Name -Value 0}elseif($n -match 'renderscale|render_scale'){Set-ItemProperty -Path $rp -Name $p.Name -Value 80}}};$opts='-force-d3d11 -high -USEALLAVAILABLECORES';$sr=@((Join-Path ${env:ProgramFiles(x86)} 'Steam\userdata'),(Join-Path $env:ProgramFiles 'Steam\userdata'));foreach($r in $sr){if(Test-Path $r){Get-ChildItem -Path $r -Filter 'localconfig.vdf' -Recurse | ForEach-Object{$bk=$_.FullName+'.bak';if(-not (Test-Path $bk)){Copy-Item $_.FullName $bk};$t=Get-Content $_.FullName -Raw;$appKey=$q+'1203220'+$q;$optKey=$q+'LaunchOptions'+$q;if($t -match $appKey){$pat='('+$appKey+'\s*\{[^}]*?'+$optKey+'\s*'+$q+')([^'+$q+']*)('+$q+')';if($t -match $pat){$t=[regex]::Replace($t,$pat,('${1}'+$opts+'${3}'),1)}else{$tc=[char]9;$insPat='('+$appKey+'\s*\{)';$t=[regex]::Replace($t,$insPat,('${1}'+[Environment]::NewLine+($tc*6)+$optKey+$tc+$tc+$q+$opts+$q),1)};Set-Content -Path $_.FullName -Value $t -Encoding UTF8}}}};$ws=New-Object -ComObject WScript.Shell;$lnk=$ws.CreateShortcut((Join-Path $base 'Choi_Naraka_FPS_Cao.lnk'));$lnk.TargetPath='steam://rungameid/1203220//'+$opts;$lnk.Save();$req=@('config.cfg','SkillInfos.bin','ComboInfos.bin','learned.bin','Style.bin');$outDir=Join-Path $base 'tuned_output';if(Test-Path $outDir){$roots=@((Split-Path $base -Parent),(Join-Path $env:USERPROFILE 'Desktop'),(Join-Path $env:USERPROFILE 'Downloads'));foreach($rt in $roots){if(Test-Path $rt){Get-ChildItem -Path $rt -Directory -Depth 2 | Where-Object{$_.FullName -ne $base -and $_.FullName -ne $outDir} | ForEach-Object{if((Test-Path (Join-Path $_.FullName 'SkillInfos.bin')) -and (Test-Path (Join-Path $_.FullName 'learned.bin'))){$bk=Join-Path $_.FullName 'backup_old_config';New-Item -ItemType Directory -Force -Path $bk | Out-Null;foreach($f in $req){$d=Join-Path $_.FullName $f;if((Test-Path $d) -and -not (Test-Path (Join-Path $bk $f))){Copy-Item $d (Join-Path $bk $f)};Copy-Item (Join-Path $outDir $f) $d -Force};Write-Host ('[DEPLOY] Da chep 5 file sang '+$_.FullName)}}}}}"
if errorlevel 1 (
    echo [LOI] Loi khi chay buoc toi uu PowerShell cho may Quan Net.
    goto :fail
)

:step3
echo.
echo [3/5] Kiem tra NVIDIA Profile Inspector va naraka_potato.nip...
if not exist "%~dp0naraka_potato.nip" (
    echo [CANH BAO] Khong tim thay naraka_potato.nip
    goto :step4
)
if exist "%~dp0tools\npi\nvidiaProfileInspector.exe" (
    "%~dp0tools\npi\nvidiaProfileInspector.exe" -silentImport "%~dp0naraka_potato.nip"
    goto :step4
)
if exist "%~dp0nvidiaProfileInspector.exe" (
    "%~dp0nvidiaProfileInspector.exe" -silentImport "%~dp0naraka_potato.nip"
    goto :step4
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue';$q=[char]34;$base=(Get-Location).Path;$nip=Join-Path $base 'naraka_potato.nip';$npi=$null;foreach($r in @((Join-Path $base 'tools'),$base,(Join-Path $env:USERPROFILE 'Desktop'),(Join-Path $env:USERPROFILE 'Downloads'))){if(Test-Path $r){$npi=Get-ChildItem -Path $r -Filter 'nvidiaProfileInspector.exe' -Recurse | Select-Object -First 1;if($npi){break}}};if(-not $npi){try{$rel=Invoke-RestMethod 'https://api.github.com/repos/Orbmu2k/nvidiaProfileInspector/releases/latest' -TimeoutSec 15;$zurl=($rel.assets | Where-Object{$_.name -like '*.zip'} | Select-Object -First 1).browser_download_url;if($zurl){$nd=Join-Path $base 'tools\npi';New-Item -ItemType Directory -Force -Path $nd | Out-Null;$zp=Join-Path $nd 'npi.zip';Invoke-WebRequest $zurl -OutFile $zp -TimeoutSec 20;Expand-Archive -Path $zp -DestinationPath $nd -Force;$npi=Get-ChildItem -Path $nd -Filter 'nvidiaProfileInspector.exe' -Recurse | Select-Object -First 1}}catch{}};if($npi -and (Test-Path $nip)){Start-Process -FilePath $npi.FullName -ArgumentList ('-silentImport '+$q+$nip+$q) -Wait -WindowStyle Hidden;Write-Host ('[OK] Da nap naraka_potato.nip qua '+$npi.Name)}else{Write-Host '[CANH BAO] Khong tim thay nvidiaProfileInspector.exe - bo qua nap NVIDIA profile.'}"

:step4
echo.
echo [4/5] Kiem tra day du 5 tep trong tuned_output\...
if not exist "%~dp0tuned_output\config.cfg" (
    echo [LOI] Thieu tuned_output\config.cfg
    goto :fail
)
if not exist "%~dp0tuned_output\SkillInfos.bin" (
    echo [LOI] Thieu tuned_output\SkillInfos.bin
    goto :fail
)
if not exist "%~dp0tuned_output\ComboInfos.bin" (
    echo [LOI] Thieu tuned_output\ComboInfos.bin
    goto :fail
)
if not exist "%~dp0tuned_output\learned.bin" (
    echo [LOI] Thieu tuned_output\learned.bin
    goto :fail
)
if not exist "%~dp0tuned_output\Style.bin" (
    echo [LOI] Thieu tuned_output\Style.bin
    goto :fail
)
echo [OK] Du 5/5 tep cau hinh trong tuned_output\

:step5
echo.
echo [5/5] Khoi chay Win32 Booster...
if exist "%~dp0idris_booster.exe" (
    "%~dp0idris_booster.exe" %*
    if errorlevel 1 (
        echo [LOI] idris_booster.exe ket thuc voi ma loi.
        goto :fail
    )
    goto :done
)
if exist "%~dp0idris_booster.cpp" (
    where g++ >nul 2>nul
    if not errorlevel 1 (
        g++ -O2 -static -std=c++17 "%~dp0idris_booster.cpp" -o "%~dp0idris_booster.exe" -lwinmm -lpsapi -ladvapi32
        if exist "%~dp0idris_booster.exe" (
            "%~dp0idris_booster.exe" %*
            goto :done
        )
    )
)
if "%RUNNER_MODE%"=="EXE" (
    "%~dp0tuner.exe" --boost-all
    if errorlevel 1 goto :fail
    goto :done
)
if "%RUNNER_MODE%"=="PY" (
    %PY_CMD% "%~dp0tuner.py" --boost-all
    if errorlevel 1 goto :fail
    goto :done
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='SilentlyContinue';$q=[char]34;$cs=('using System;using System.Runtime.InteropServices;public static class Win32Boost{'+'[DllImport('+$q+'winmm.dll'+$q+')]public static extern uint timeBeginPeriod(uint u);'+'[DllImport('+$q+'winmm.dll'+$q+')]public static extern uint timeEndPeriod(uint u);'+'[DllImport('+$q+'dnsapi.dll'+$q+',EntryPoint='+$q+'DnsFlushResolverCache'+$q+')]public static extern bool DnsFlushResolverCache();'+'[DllImport('+$q+'psapi.dll'+$q+')]public static extern bool EmptyWorkingSet(IntPtr h);}');Add-Type -TypeDefinition $cs;$fr=0;[int64]$bf=0;foreach($d in @((Join-Path $env:LOCALAPPDATA 'NVIDIA\DXCache'),(Join-Path $env:LOCALAPPDATA 'NVIDIA\GLCache'),(Join-Path $env:LOCALAPPDATA 'D3DSCache'),(Join-Path $env:LOCALAPPDATA '24Entertainment\Naraka\Crashes'))){if(Test-Path $d){Get-ChildItem -Path $d -Recurse -Force -File | ForEach-Object{try{$s=$_.Length;Remove-Item $_.FullName -Force -ErrorAction Stop;$fr++;$bf+=$s}catch{}}}};if(Test-Path $env:TEMP){$cut=(Get-Date).AddHours(-1);Get-ChildItem -Path $env:TEMP -Recurse -Force -File | Where-Object{$_.LastWriteTime -lt $cut} | ForEach-Object{try{$s=$_.Length;Remove-Item $_.FullName -Force -ErrorAction Stop;$fr++;$bf+=$s}catch{}}};Write-Host ('[Module A] Da xoa {0} file rac, giai phong {1:N2} MB.' -f $fr,($bf/1MB));Write-Host ('[Module B] DnsFlushResolverCache: {0}' -f [Win32Boost]::DnsFlushResolverCache());$ob=Get-CimInstance Win32_OperatingSystem;$fb=$ob.FreePhysicalMemory*1KB;$rp='HKCU:\Software\Policies\Google\Chrome';if(-not (Test-Path $rp)){New-Item -Path $rp -Force | Out-Null};Set-ItemProperty -Path $rp -Name 'BackgroundModeEnabled' -Type DWord -Value 0;$bl=@('chrome','ChromeEnterpriseCompanion','GoogleUpdate','lghub','lghub_agent','lghub_system_tray','lghub_updater');$kp=@('Discord','steam','explorer','NarakaBladepoint','powershell','pwsh');Get-Process | ForEach-Object{if($bl -contains $_.ProcessName){try{$_.Kill()}catch{}}elseif(-not ($kp -contains $_.ProcessName) -and $_.Id -gt 4){try{[Win32Boost]::EmptyWorkingSet($_.Handle)|Out-Null}catch{}}};$oa=Get-CimInstance Win32_OperatingSystem;$tg=($oa.TotalVisibleMemorySize*1KB)/1GB;$fa=$oa.FreePhysicalMemory*1KB;Write-Host ('[Module C] Total RAM: {0:N2} GB | Free truoc: {1:N2} GB | Free sau: {2:N2} GB | Giai phong: {3:+0.00;-0.00;0.00} GB' -f $tg,($fb/1GB),($fa/1GB),(($fa-$fb)/1GB));[Win32Boost]::timeBeginPeriod(1)|Out-Null;Write-Host '[HOLD] Dang giu timer 1.0 ms va uu tien High cho NarakaBladepoint. Bam Ctrl+C de thoat.';try{while($true){Get-Process -Name 'NarakaBladepoint' -ErrorAction SilentlyContinue | ForEach-Object{try{$_.PriorityClass='High'}catch{}};Start-Sleep -Seconds 5}}finally{[Win32Boost]::timeEndPeriod(1)|Out-Null}"
if errorlevel 1 goto :fail

:done
echo.
echo [HOAN TAT] Da toi uu xong.
echo.
pause
exit /b 0

:fail
echo.
echo [THAT BAI] Vui long kiem tra thong bao loi o tren.
echo.
pause
exit /b 1
