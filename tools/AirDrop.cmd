@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
chcp 65001 >nul
set "AC_DROP_SETUP=%~dp0setup-airdrop.ps1"
set "AC_DROP_PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
:menu
"%AC_DROP_PS%" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0check-airdrop.ps1" -View Menu
if errorlevel 1 goto failed
"%SystemRoot%\System32\choice.exe" /C 12340 /N /M "Select [1/2/3/4/0]: "
if errorlevel 5 goto done
if errorlevel 4 (
  set "AC_DROP_ACTION=Update"
  goto confirm
)
if errorlevel 3 goto check
if errorlevel 2 (set "AC_DROP_ACTION=Uninstall") else if errorlevel 1 (set "AC_DROP_ACTION=Install") else goto done
:confirm
"%AC_DROP_PS%" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0check-airdrop.ps1" -View %AC_DROP_ACTION%
if errorlevel 1 goto failed
"%SystemRoot%\System32\choice.exe" /C YN /N /M "Confirm [Y/N]: "
if errorlevel 3 goto done
if errorlevel 2 goto menu
if not errorlevel 1 goto done
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "$ErrorActionPreference='Stop'; $a='-NoProfile -ExecutionPolicy RemoteSigned -File '+[char]34+$env:AC_DROP_SETUP+[char]34+' -Action '+$env:AC_DROP_ACTION+' -Interactive'; $p=Start-Process -FilePath ($PSHOME+'\powershell.exe') -Verb RunAs -ArgumentList $a -Wait -PassThru;exit $p.ExitCode"
if errorlevel 1 echo Action cancelled or not completed.
goto menu
:check
"%AC_DROP_PS%" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0check-airdrop.ps1" -View Check
if errorlevel 1 goto failed
goto menu
:failed
echo Check failed. Verify package files and PowerShell policy.
pause
:done
popd
endlocal
