=== ФАЙЛЫ ДЛЯ ПУБЛИКАЦИИ НА GITHUB ===

Эта папка содержит все файлы, которые нужно опубликовать на GitHub.

СПИСОК ФАЙЛОВ (16 штук):

Основной код (4):
  - main.py              # GUI приложение
  - downloader.py        # Логика скачивания
  - ffmpeg_manager.py    # Авто-загрузка FFmpeg
  - locales.py          # Локализация RU/EN

Сборка (2):
  - build.bat           # Быстрая сборка Windows
  - build_exe.py        # Скрипт сборки

Зависимости (2):
  - requirements.txt    # Основные
  - requirements-dev.txt # Для разработки

Документация (6):
  - README.md           # Русская документация
  - README_EN.md        # Английская документация
  - LICENSE             # MIT лицензия
  - CHANGELOG.md        # История изменений
  - CONTRIBUTING.md     # Руководство для контрибьюторов
  - SECURITY.md         # Политика безопасности

Конфигурация (2):
  - .gitignore          # Исключения Git
  - .github/            # Шаблоны GitHub
      - ISSUE_TEMPLATE/
          - bug_report.md
          - feature_request.md
      - pull_request_template.md
      - workflows/
          - python-app.yml

=== КОМАНДЫ ДЛЯ ПУБЛИКАЦИИ ===

cd for-github
git init
git add .
git commit -m "Initial release: YouTube Music Downloader v1.0"
git remote add origin https://github.com/lubadpap-cmyk/youtube-music-downloader.git
git branch -M main
git push -u origin main

=== ИЛИ из корневой папки ===

git init
git add main.py downloader.py ffmpeg_manager.py locales.py
git add build.bat build_exe.py
git add requirements.txt requirements-dev.txt
git add README.md README_EN.md LICENSE CHANGELOG.md CONTRIBUTING.md SECURITY.md
git add .gitignore
git add .github/
git commit -m "Initial release: YouTube Music Downloader v1.0"
git remote add origin https://github.com/lubadpap-cmyk/youtube-music-downloader.git
git branch -M main
git push -u origin main
