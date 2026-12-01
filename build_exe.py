#!/usr/bin/env python3
"""
Скрипт для сборки YouTube Music Downloader в .exe файл
"""
import subprocess
import sys
import shutil
import os
from pathlib import Path


def check_pyinstaller():
    """Проверяет установлен ли PyInstaller"""
    try:
        import PyInstaller
        return True
    except ImportError:
        return False


def install_pyinstaller():
    """Устанавливает PyInstaller"""
    print("📦 Устанавливаю PyInstaller...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
        print("✅ PyInstaller установлен")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка установки PyInstaller: {e}")
        return False


def create_hook_file():
    """Создает hook файл для tkinterdnd2"""
    hook_content = '''
from PyInstaller.utils.hooks import collect_all

# Собираем все данные tkinterdnd2
datas, binaries, hiddenimports = collect_all('tkinterdnd2')
'''
    hooks_dir = Path("hooks")
    hooks_dir.mkdir(exist_ok=True)
    hook_file = hooks_dir / "hook-tkinterdnd2.py"
    hook_file.write_text(hook_content, encoding='utf-8')
    print(f"✅ Hook файл создан: {hook_file}")
    return str(hook_file)


def build_exe():
    """Собирает .exe файл"""
    print("🔨 Начинаю сборку .exe файла...")
    print("=" * 60)

    # Проверяем PyInstaller
    if not check_pyinstaller():
        if not install_pyinstaller():
            print("❌ Не удалось установить PyInstaller")
            return False

    # Создаем hook для tkinterdnd2
    hook_file = create_hook_file()

    # FFmpeg будет скачан автоматически при первом запуске
    # или пользователь может положить ffmpeg.exe рядом с программой
    print("ℹ️  FFmpeg будет скачан автоматически при первом запуске (~35 MB)")
    print("   Или пользователь может положить ffmpeg.exe рядом с .exe")

    # Формируем команду PyInstaller
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",  # Один файл
        "--windowed",  # GUI приложение (без консоли)
        "--name", "YouTubeMusicDownloader",
        "--icon", "NONE",  # Можно добавить иконку: --icon=icon.ico
        "--add-data", f"{hook_file};hooks",  # Hook файл
        "--hidden-import", "yt_dlp",
        "--hidden-import", "yt_dlp.extractor",
        "--hidden-import", "yt_dlp.postprocessor",
        "--hidden-import", "tkinterdnd2",
        "--hidden-import", "tkinter",
        "--hidden-import", "ffmpeg_manager",
        "--hidden-import", "locales",
        "--collect-all", "yt_dlp",  # Все данные yt_dlp
        "--clean",  # Очистить кэш
        "--noconfirm",  # Не спрашивать подтверждение
    ]

    # FFmpeg будет скачан автоматически при первом запуске
    # Пользователь также может положить ffmpeg.exe рядом с программой

    # Добавляем главный файл
    cmd.append("main.py")

    print("\n📋 Команда сборки:")
    print(" ".join(cmd))
    print("\n" + "=" * 60)

    # Запускаем сборку
    try:
        result = subprocess.run(cmd, check=True)
        print("\n" + "=" * 60)
        print("✅ Сборка завершена успешно!")
        print(f"📁 Файл создан: dist\\YouTubeMusicDownloader.exe")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Ошибка сборки: {e}")
        return False


def create_install_instructions(ffmpeg_included=False):
    """Создает инструкцию по установке"""
    instructions = """=== YouTube Music Downloader ===

✅ ГОТОВО К ЗАПУСКУ!

Просто запустите YouTubeMusicDownloader.exe

При первом запуске программа автоматически скачает FFmpeg (~35 MB).
Это необходимо для конвертации видео в MP3.

Функции:
• Скачивание музыки с YouTube/YouTube Music
• 🔍 Поиск YouTube прямо в приложении
• 📎 Drag & Drop ссылок
• ⬇️ Очередь загрузок
• 📋 Скачивание плейлистов
• 📜 История скачиваний
• 🔊 Нормализация громкости (EBU R128)
• 📁 Структура папок: Исполнитель/Альбом/Трек.mp3

Если автоматическая загрузка не сработала:
1. Скачайте essentials build: https://www.gyan.dev/ffmpeg/builds/
2. Проверьте SHA-256 по ссылке рядом с архивом и распакуйте ffmpeg.exe в папку с программой
"""

    readme_path = Path("dist") / "README_INSTALL.txt"
    readme_path.write_text(instructions, encoding='utf-8')
    print(f"📄 Инструкция создана: {readme_path}")

    # Копируем полную инструкцию если она есть
    full_instructions = Path("INSTRUCTIONS_FOR_EXE.txt")
    if full_instructions.exists():
        import shutil
        dest = Path("dist") / "INSTRUCTIONS.txt"
        shutil.copy(full_instructions, dest)
        print(f"📄 Полная инструкция скопирована: {dest}")


def main():
    print("🎵 YouTube Music Downloader - Builder")
    print("=" * 60)

    # Проверяем наличие main.py
    if not Path("main.py").exists():
        print("❌ Файл main.py не найден!")
        print("   Запустите этот скрипт из папки проекта.")
        return 1

    # Собираем
    success = build_exe()

    if success:
        # Создаем инструкцию
        create_install_instructions()

        print("\n" + "=" * 60)
        print("📦 РЕЗУЛЬТАТ:")
        print("   Файл: dist\\YouTubeMusicDownloader.exe")
        print("   Инструкция: dist\\README_INSTALL.txt")
        print("\n💡 Совет: Для распространения заархивируйте папку dist")
        print("=" * 60)
        return 0
    else:
        print("\n❌ Сборка не удалась")
        return 1


if __name__ == "__main__":
    sys.exit(main())
