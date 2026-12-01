<div align="center">

# YouTube Music Downloader

**A Windows desktop app for saving audio from YouTube and YouTube Music as MP3.**

Search, playlists, a download queue, album artwork, and metadata in one simple interface.

[Download](https://github.com/lubadpap-cmyk/youtube-music-downloader/releases/latest) · [Features](#features) · [Installation](#installation) · [Build](#build) · [Русский](README.md)

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://python.org)
[![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D4.svg)](https://www.microsoft.com/windows)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

</div>

---

## Contents

- [Features](#features)
- [Installation](#installation)
- [Build](#build)
- [Download location](#download-location)
- [Troubleshooting](#troubleshooting)
- [Project documents](#project-documents)

## Features

| Feature | Description |
|---|---|
| MP3 downloads | Choose an encoder bitrate from 128 to 320 kbps |
| Search | Find videos without leaving the app |
| Playlists and queue | Add individual tracks or entire playlists |
| Metadata | Save tags and artwork when available |
| File organization | Sort into artist and album folders, or use one folder |
| Volume normalization | Optional FFmpeg audio processing |
| History | Review downloads and select a link again |
| Interface | English and Russian; drag and drop when the optional support is installed |

## Installation

### Windows release

1. Download the latest build from [Releases](https://github.com/lubadpap-cmyk/youtube-music-downloader/releases/latest).
2. Run `YouTubeMusicDownloader.exe`.
3. If prompted, allow the app to download FFmpeg.

### Run from source

Python 3.8 or newer and Windows 10/11 are required.

```powershell
git clone https://github.com/lubadpap-cmyk/youtube-music-downloader.git
cd youtube-music-downloader
python -m pip install -r requirements.txt
python main.py
```

FFmpeg is required to convert audio. The app can offer to download the essentials build from Gyan, a Windows build source linked by FFmpeg's download page (about 35 MB), and verifies its SHA-256 checksum before installation. The small 7-Zip extractor is downloaded from the official 7-Zip GitHub release and is also SHA-256 verified.

## Build

```powershell
python -m pip install -r requirements-dev.txt
python build_exe.py
```

The executable is created at `dist\YouTubeMusicDownloader.exe`. To update yt-dlp in a packaged build, download the latest app release.

## Download location

By default, files are saved to:

```text
%USERPROFILE%\Music\YouTube-Downloads
```

Change the folder in the app. When artist/album organization is enabled, downloads are placed in matching subfolders.

## Troubleshooting

### FFmpeg not found

Restart the app and accept the automatic installation prompt, or download the essentials build from [FFmpeg's Windows builds page](https://www.gyan.dev/ffmpeg/builds/). The app checks the archive's SHA-256 before installation. You can place `ffmpeg.exe` next to the app or add it to `PATH`.

### Error 403 or a video will not download

When running from source, update yt-dlp in the same Python environment:

```powershell
python -m pip install --upgrade yt-dlp
```

For the packaged `.exe`, download the latest build from [Releases](https://github.com/lubadpap-cmyk/youtube-music-downloader/releases/latest).

## Project documents

- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [MIT License](LICENSE)

> Use this app in accordance with applicable laws, platform terms, and the rights of content creators.
