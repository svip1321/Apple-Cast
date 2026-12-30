@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
echo Checking AirDrop discovery before rebuilding the original native window controls...
if exist "tests\test_airdrop_discovery.py" (
    py -3.15 -B -m unittest discover -s tests -p "test_airdrop_discovery.py" -q
    if errorlevel 1 (
        echo AirDrop discovery checks failed. Existing builds are unchanged.
        popd
        pause
        exit /b 1
    )
)
if exist "runtime\msys64\ucrt64\bin\uxplay-animated.next" (
    echo Using staged mirror engine for this build.
) else (
    echo Using current mirror engine for this build.
)
echo Building and verifying the current Apple Cast source, native window controls and AirDrop package...
py -3.15 -B "%~dp0build_win_exe.py"
set "BUILD_RESULT=%ERRORLEVEL%"
if not "%BUILD_RESULT%"=="0" echo Build failed. See the error above.
if "%BUILD_RESULT%"=="0" echo Folder version: win_exe\AppleCast.exe ^(keep its folders^)
if "%BUILD_RESULT%"=="0" echo Single file for another PC: win_exe\portable\AppleCast.exe
if "%BUILD_RESULT%"=="0" echo AirDrop: use option 3 to check compatibility, option 4 to update the installed service.
pause
popd
exit /b %BUILD_RESULT%
