@echo off
setlocal
pushd "%~dp0"

:menu
cls
echo 1. Start TypeSense
echo 2. Stop TypeSense
echo 3. Exit
echo.
set "choice="
set /p "choice=Enter your choice: "

if "%choice%"=="1" goto start_typesense
if "%choice%"=="2" goto stop_typesense
if "%choice%"=="3" goto exit_launcher
echo.
echo Invalid choice.
pause
goto menu

:start_typesense
if not exist "%~dp0typesense_app.py" (
    echo.
    echo TypeSense desktop application entry point was not found:
    echo "%~dp0typesense_app.py"
    pause
    goto menu
)
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
    echo.
    echo The isolated Python GUI launcher was not found:
    echo "%~dp0.venv\Scripts\pythonw.exe"
    pause
    goto menu
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $root=(Get-Location).Path; $app=[IO.Path]::GetFullPath((Join-Path $root 'typesense_app.py')); $pidFile=Join-Path $root '.typesense.pid'; $mutex=[Threading.Mutex]::new($false,'Local\TypeSenseLauncher'); if(-not $mutex.WaitOne(0)){ Write-Host 'A TypeSense start/stop action is already in progress.'; exit 2 }; try { $entry=Get-Content -LiteralPath $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1; $valid=$false; if($entry){ $parts=$entry -split '\|'; if($parts.Count -eq 2){ try { $old=Get-Process -Id ([int]$parts[0]) -ErrorAction Stop; $valid=($old.StartTime.ToUniversalTime().Ticks -eq [long]$parts[1]) } catch { $valid=$false } } }; if($valid){ Write-Host 'TypeSense is already running.'; exit 0 }; Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue; $python=Join-Path $root '.venv\Scripts\pythonw.exe'; $p=Start-Process -FilePath $python -ArgumentList ('\"{0}\"' -f $app) -WorkingDirectory $root -PassThru; Start-Sleep -Milliseconds 500; $child=Get-Process -Id $p.Id -ErrorAction Stop; $record='{0}|{1}' -f $p.Id,$child.StartTime.ToUniversalTime().Ticks; $record | Set-Content -LiteralPath $pidFile -Encoding ascii; Write-Host ('TypeSense started (PID '+$p.Id+').') } catch { Write-Host ('Could not start TypeSense: '+$_.Exception.Message); exit 1 } finally { $mutex.ReleaseMutex(); $mutex.Dispose() }"
echo.
pause
goto menu

:stop_typesense
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $root=(Get-Location).Path; $pidFile=Join-Path $root '.typesense.pid'; $mutex=[Threading.Mutex]::new($false,'Local\TypeSenseLauncher'); if(-not $mutex.WaitOne(0)){ Write-Host 'A TypeSense start/stop action is already in progress.'; exit 2 }; try { $entry=Get-Content -LiteralPath $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1; $valid=$false; $proc=$null; if($entry){ $parts=$entry -split '\|'; if($parts.Count -eq 2){ try { $proc=Get-Process -Id ([int]$parts[0]) -ErrorAction Stop; $valid=($proc.StartTime.ToUniversalTime().Ticks -eq [long]$parts[1]) } catch { $valid=$false } } }; if(-not $valid){ Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue; Write-Host 'TypeSense is already stopped.'; exit 0 }; [void]$proc.CloseMainWindow(); if(-not $proc.WaitForExit(10000)){ $proc.Kill(); [void]$proc.WaitForExit(5000) }; Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue; if(Get-Process -Id $proc.Id -ErrorAction SilentlyContinue){ Write-Host 'TypeSense did not exit cleanly.'; exit 1 }; Write-Host ('TypeSense stopped (PID '+$proc.Id+').') } catch { Write-Host ('Could not stop TypeSense: '+$_.Exception.Message); exit 1 } finally { $mutex.ReleaseMutex(); $mutex.Dispose() }"
echo.
pause
goto menu

:exit_launcher
popd
exit /b 0
