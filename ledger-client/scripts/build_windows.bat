@echo off
setlocal
cd /d %~dp0\..
python -m pip install -U pyinstaller
pyinstaller --noconfirm packaging\pyinstaller_windows.spec
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%
echo.
echo Build complete.
echo Output: dist\MeshtasticDisasterOps.exe
endlocal
