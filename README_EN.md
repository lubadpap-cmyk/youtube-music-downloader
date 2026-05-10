<div align="center">

# 🎵 YouTube Music Downloader

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Windows](https://img.shields.io/badge/Windows-10%2F11-brightgreen.svg)]()
[![Release](https://img.shields.io/github/v/release/lubadpap-cmyk/youtube-music-downloader)](../../releases)

**A user-friendly desktop application for downloading music from YouTube and YouTube Music in high-quality MP3 format with metadata, album artwork, and automatic FFmpeg installation.**

Perfect for music lovers who want to build their offline music library with proper organization and audio quality.

[🚀 Download](#-installation) • [📖 Features](#-features) • [🛠️ Build](#-building-exe) • [🌐 Русский](README.md) • [📄 License](LICENSE)

</div>

---

## 📋 About

YouTube Music Downloader is a free, open-source GUI application that makes downloading music from YouTube simple and efficient. Built with Python and tkinter, it features a clean interface, smart organization, and professional audio processing.

### Why choose this downloader?
- ✅ **No FFmpeg hassle** — auto-downloads on first run
- ✅ **Smart organization** — Artist/Album/Track structure
- ✅ **Professional audio** — EBU R128 volume normalization
- ✅ **Bilingual** — English & Russian interface
- ✅ **Playlist support** — Download entire playlists in one go
- ✅ **Modern UI** — Drag & drop, search, download queue

---

## 📸 Screenshots

*Application interface with search, download queue, and history support*

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🎵 **MP3 Download** | YouTube and YouTube Music in high quality |
| 🔍 **Built-in Search** | Search songs without browser |
| 📎 **Drag & Drop** | Drop links directly into the window |
| ⬇️ **Download Queue** | Add multiple URLs and download sequentially |
| 📋 **Playlists** | Download all tracks from a playlist |
| 📜 **History** | List of downloads with "Download again" button |
| 📁 **Folder Structure** | `Artist/Album/Track.mp3` organization |
| 🔊 **Volume Normalization** | EBU R128 standard via FFmpeg |
| 🎨 **Metadata** | ID3 tags and album artwork |
| 🔄 **Fallback Formats** | Automatic alternative format selection on errors |

### Audio Quality
- 128 kbps — economical
- **192 kbps — standard (recommended)**
- 256 kbps — high quality
- 320 kbps — maximum quality

---

## 🚀 Installation

### For Windows Users (Recommended)

1. Download the latest release from [Releases](../../releases)
2. Run `YouTubeMusicDownloader.exe`
3. On first launch, the app will automatically download FFmpeg (~80 MB)
4. Done!

> 💡 **FFmpeg downloads automatically!** Just run the .exe file.

### For Developers (from source)

**Requirements:**
- Python 3.8+
- FFmpeg (for MP3 conversion)

**Installation:**
```bash
# Clone repository
git clone https://github.com/lubadpap-cmyk/youtube-music-downloader.git
cd youtube-music-downloader

# Install dependencies
pip install -r requirements.txt

# Install FFmpeg
# Windows: winget install Gyan.FFmpeg or download from https://ffmpeg.org/download.html
# macOS:   brew install ffmpeg
# Linux:   sudo apt-get install ffmpeg
```

**Run:**
```bash
python main.py
```

---

## 🛠️ Building .exe

### Automatic Build

```bash
# Install PyInstaller
pip install pyinstaller

# Build
python build_exe.py
# or simply
call build.bat
```

### Manual Build

```bash
pyinstaller --onefile --windowed --name YouTubeMusicDownloader --collect-all yt_dlp main.py
```

**Result:** `dist/YouTubeMusicDownloader.exe`

### 📦 Distribution

**Option 1 — .exe only (online):**
Send just the `YouTubeMusicDownloader.exe` file — FFmpeg will download automatically.

**Option 2 — With FFmpeg (offline):**
```
📦 YouTubeMusicDownloader/
├── YouTubeMusicDownloader.exe
├── ffmpeg.exe  ← place alongside for offline use
└── README.txt
```

---

## 📂 Project Structure

```
youtube-music-downloader/
├── main.py                 # Main file (GUI)
├── downloader.py           # Download logic
├── ffmpeg_manager.py       # Auto-download FFmpeg
├── build_exe.py           # Build script
├── build.bat              # Quick build for Windows
├── requirements.txt        # Main dependencies
├── requirements-dev.txt   # Development dependencies
├── README.md              # Russian documentation
├── README_EN.md           # English documentation (this file)
├── LICENSE                # MIT License
└── .gitignore             # Git exclusions
```

### Where Downloaded Files Are Saved

Default location:
```
Windows: C:\Users\[NAME]\Music\YouTube-Downloads\
Linux:   ~/Music/YouTube-Downloads/
macOS:   ~/Music/YouTube-Downloads/
```

With folder structure enabled:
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

## 🔗 Usage Examples

### URLs
- `https://www.youtube.com/watch?v=dQw4w9WgXcQ`
- `https://music.youtube.com/watch?v=dQw4w9WgXcQ`
- `https://youtube.com/shorts/dQw4w9WgXcQ`
- `https://www.youtube.com/playlist?list=PLAYLIST_ID`

### Hotkeys
- `Ctrl+V` — Paste URL
- `Ctrl+C` — Copy URL
- `Enter` in search field — Search

---

## 🐛 Troubleshooting

### FFmpeg Not Found
The app will automatically download FFmpeg on first launch. If this fails:
1. Download manually: https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip
2. Extract `ffmpeg.exe` to the app folder
3. Restart

### Error 403 / "Forbidden"
YouTube updated their protection. Try:
1. Click "🔄 Update" button in the app
2. Or update yt-dlp: `pip install -U yt-dlp`

### App Won't Start on Windows
Install [Microsoft Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

1. 🐛 [Report a bug](../../issues/new)
2. 💡 [Suggest an enhancement](../../issues/new)
3. 📝 [Submit a Pull Request](../../pulls)

### TODO / Ideas for Improvement
- [ ] macOS and Linux support
- [ ] Dark theme interface
- [ ] YouTube Music API integration for playlists
- [ ] Auto-update feature
- [ ] Proxy support

---

## 🌐 Languages

This app supports multiple languages:
- 🇷🇺 Russian (Русский)
- 🇬🇧 English

Language can be changed in the app settings.

---

## 📄 License

This project is licensed under [MIT](LICENSE).

**Disclaimer:** This program is intended for personal use only. Please respect copyright laws.

---

<div align="center">

**⭐ Like this project? Star it on GitHub!**

[🔝 Back to Top](#-youtube-music-downloader)

</div>
