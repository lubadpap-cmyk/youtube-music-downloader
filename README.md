<div align="center">

# 🎵 YouTube Music Downloader

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Windows](https://img.shields.io/badge/Windows-10%2F11-brightgreen.svg)]()
[![Release](https://img.shields.io/github/v/release/lubadpap-cmyk/youtube-music-downloader)](../../releases)

**Бесплатное приложение с графическим интерфейсом для скачивания музыки с YouTube и YouTube Music в MP3 высокого качества с метаданными, обложками альбомов и автоматической установкой FFmpeg.**

Идеально для любителей музыки, которые хотят собрать свою офлайн коллекцию с правильной организацией и качеством звука.

[🚀 Скачать](#-установка) • [📖 Возможности](#-возможности) • [🛠️ Сборка](#-сборка-exe) • [🌐 English](README_EN.md) • [📄 Лицензия](LICENSE)

</div>

---

## 📋 О проекте

YouTube Music Downloader — это бесплатное open-source приложение с графическим интерфейсом, которое делает скачивание музыки с YouTube простым и эффективным. Написано на Python с использованием tkinter, имеет чистый интерфейс, умную организацию файлов и профессиональную обработку аудио.

### Почему этот загрузчик?
- ✅ **Без заморочек с FFmpeg** — скачивается автоматически при первом запуске
- ✅ **Умная организация** — структура Исполнитель/Альбом/Трек
- ✅ **Профессиональное аудио** — нормализация громкости EBU R128
- ✅ **Двуязычный** — интерфейс на Русском и Английском
- ✅ **Поддержка плейлистов** — качайте целые плейлисты за раз
- ✅ **Современный UI** — drag & drop, поиск, очередь загрузок

---

## 📸 Скриншоты

*Интерфейс программы с поддержкой поиска, очереди загрузок и истории*

---

## ✨ Возможности

| Функция | Описание |
|---------|----------|
| 🎵 **Скачивание MP3** | YouTube и YouTube Music в высоком качестве |
| 🔍 **Встроенный поиск** | Ищите песни без браузера |
| 📎 **Drag & Drop** | Перетаскивайте ссылки прямо в окно |
| ⬇️ **Очередь загрузок** | Добавляйте несколько URL и качайте по очереди |
| 📋 **Плейлисты** | Скачивайте все треки из плейлиста |
| 📜 **История** | Список скачанного с кнопкой "Скачать снова" |
| 📁 **Структура папок** | `Исполнитель/Альбом/Трек.mp3` |
| 🔊 **Нормализация громкости** | Стандарт EBU R128 через FFmpeg |
| 🎨 **Метаданные** | ID3 теги и обложки альбомов |
| 🔄 **Fallback форматы** | Автоматический выбор альтернативного формата при ошибках |
| 🌐 **Мультиязычность** | Русский и Английский языки |

### Качество аудио
- 128 kbps — экономичное
- **192 kbps — стандартное (рекомендуется)**
- 256 kbps — высокое
- 320 kbps — максимальное

---

## 🚀 Установка

### Для пользователей Windows (рекомендуется)

1. Скачайте последний релиз из [Releases](../../releases)
2. Запустите `YouTubeMusicDownloader.exe`
3. При первом запуске программа автоматически скачает FFmpeg (~80 MB)
4. Готово!

> 💡 **FFmpeg загружается автоматически!** Просто запустите .exe файл.

### Для разработчиков (из исходников)

**Требования:**
- Python 3.8+
- FFmpeg (для конвертации в MP3)

**Установка:**
```bash
# Клонирование репозитория
git clone https://github.com/lubadpap-cmyk/youtube-music-downloader.git
cd youtube-music-downloader

# Установка зависимостей
pip install -r requirements.txt

# Установка FFmpeg
# Windows: winget install Gyan.FFmpeg или скачать с https://ffmpeg.org/download.html
# macOS:   brew install ffmpeg
# Linux:   sudo apt-get install ffmpeg
```

**Запуск:**
```bash
python main.py
```

---

## 🛠️ Сборка .exe

### Автоматическая сборка

```bash
# Установка PyInstaller
pip install pyinstaller

# Сборка
python build_exe.py
# или просто
call build.bat
```

### Ручная сборка

```bash
pyinstaller --onefile --windowed --name YouTubeMusicDownloader --collect-all yt_dlp main.py
```

**Результат:** `dist/YouTubeMusicDownloader.exe`

### � Распространение

**Вариант 1 — Только .exe (онлайн):**
Отправьте один файл `YouTubeMusicDownloader.exe` — FFmpeg скачается автоматически.

**Вариант 2 — С FFmpeg (офлайн):**
```
📦 YouTubeMusicDownloader/
├── YouTubeMusicDownloader.exe
├── ffmpeg.exe  ← положите рядом для офлайн-использования
└── README.txt
```

---

## �📂 Структура проекта

```
youtube-music-downloader/
├── main.py                 # Главный файл (GUI)
├── downloader.py           # Логика скачивания
├── ffmpeg_manager.py       # Авто-загрузка FFmpeg
├── locales.py             # Локализация (RU/EN)
├── build_exe.py           # Скрипт сборки
├── build.bat              # Быстрая сборка для Windows
├── requirements.txt        # Основные зависимости
├── requirements-dev.txt   # Зависимости для разработки
├── README.md              # Документация (RU)
├── README_EN.md           # Документация (EN)
├── LICENSE                # MIT License
└── .gitignore             # Исключения для Git
```

### Где сохраняются скачанные файлы

По умолчанию:
```
Windows: C:\Users\[ИМЯ]\Music\YouTube-Downloads\
Linux:   ~/Music/YouTube-Downloads/
macOS:   ~/Music/YouTube-Downloads/
```

С включенной структурой папок:
```
YouTube-Downloads/
├── The Beatles/
│   ├── Abbey Road/
│   │   └── Come Together.mp3
│   └── Let It Be/
│       └── Across The Universe.mp3
└── Queen/
    └── A Night at the Opera/
        └── Bohemian Rhapsody.mp3
```

---

## 🔗 Примеры использования

### Ссылки
- `https://www.youtube.com/watch?v=dQw4w9WgXcQ`
- `https://music.youtube.com/watch?v=dQw4w9WgXcQ`
- `https://youtube.com/shorts/dQw4w9WgXcQ`
- `https://www.youtube.com/playlist?list=PLAYLIST_ID`

### Горячие клавиши
- `Ctrl+V` — Вставить ссылку
- `Ctrl+C` — Копировать ссылку
- `Enter` в поле поиска — Искать

### Смена языка
Выберите язык в выпадающем списке 🌐 в верхней части окна (RU/EN).

---

## 🐛 Устранение неполадок

### FFmpeg не найден
Программа автоматически скачает FFmpeg при первом запуске. Если это не сработало:
1. Скачайте вручную: https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip
2. Распакуйте `ffmpeg.exe` в папку с программой
3. Перезапустите

### Ошибка 403 / "Forbidden"
YouTube обновил защиту. Попробуйте:
1. Нажать кнопку "🔄 Обновить" в программе
2. Или обновите yt-dlp: `pip install -U yt-dlp`

### Программа не запускается на Windows
Установите [Microsoft Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

---

## 🤝 Участие в проекте

Мы приветствуем вклад в проект! Вот как вы можете помочь:

1. 🐛 [Сообщить об ошибке](../../issues/new)
2. 💡 [Предложить улучшение](../../issues/new)
3. 📝 [Отправить Pull Request](../../pulls)

### TODO / Идеи для улучшения
- [ ] Поддержка macOS и Linux
- [ ] Темная тема интерфейса
- [ ] Интеграция с YouTube Music API для плейлистов
- [ ] Автоматическое обновление программы
- [ ] Поддержка прокси

---

## 📄 Лицензия

Этот проект распространяется под лицензией [MIT](LICENSE).

**Отказ от ответственности:** Эта программа предназначена только для личного использования. Уважайте авторские права.

---

<div align="center">

**⭐ Понравился проект? Поставьте звезду на GitHub!**

[🔝 Вернуться к началу](#-youtube-music-downloader)

</div>
