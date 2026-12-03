@echo off
setlocal
pushd "%~dp0" || exit /b 1
py -3.15 "%~dp0build_win_exe.py"
set "BUILD_RESULT=%ERRORLEVEL%"
if not "%BUILD_RESULT%"=="0" echo Build failed. See the error above.
if "%BUILD_RESULT%"=="0" echo Open win_exe\AppleCast.exe. Keep its folders with it.
pause
popd
exit /b %BUILD_RESULT%
