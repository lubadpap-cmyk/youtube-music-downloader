@echo off
chcp 65001 >nul
echo ========================================
echo 🎵 YouTube Music Downloader - Builder
echo ========================================
echo.

:: Проверяем Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python не найден! Установите Python 3.10+
    echo https://python.org/downloads
    pause
    exit /b 1
)

:: Проверяем main.py
if not exist main.py (
    echo ❌ Файл main.py не найден!
    echo Запустите этот файл из папки проекта.
    pause
    exit /b 1
)

echo 📦 Установка зависимостей...
python -m pip install -r requirements-dev.txt -q

echo 🔨 Сборка .exe файла...
python build_exe.py

if errorlevel 1 (
    echo.
    echo ❌ Сборка завершилась с ошибкой
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✅ Готово! Файл в папке dist\
echo ========================================
pause

