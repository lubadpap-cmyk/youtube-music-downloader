@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo YouTube Music Downloader - Windows build
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PY=python"
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    set "PY=py -3"
    py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
    if errorlevel 1 (
        echo Python 3.10 or newer is required. See https://www.python.org/downloads/
        goto failed
    )
)
for %%F in (main.py build_exe.py requirements.txt requirements-dev.txt README.txt) do (
    if not exist "%%F" (
        echo Missing file: %%F
        goto failed
    )
)
echo Installing build dependencies...
%PY% -m pip install --disable-pip-version-check -r requirements-dev.txt
if errorlevel 1 goto failed
echo Building application...
%PY% build_exe.py
if errorlevel 1 goto failed
if not exist "dist\YouTubeMusicDownloader.exe" goto failed
echo Build complete: dist\YouTubeMusicDownloader.exe
popd
if /i not "%~1"=="--no-pause" pause
exit /b 0

:failed
echo Build failed. See the error above.
popd
if /i not "%~1"=="--no-pause" pause
exit /b 1
