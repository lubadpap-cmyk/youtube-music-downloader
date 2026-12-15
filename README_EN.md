<div align="center">

# YouTube Music Downloader

**A Windows desktop app for saving audio from YouTube and YouTube Music as MP3.**

Search, playlists, a download queue, album artwork, and metadata in one simple interface.

[Download](../../releases/latest) · [Features](#features) · [Installation](#installation) · [Build](#build) · [Русский](README.md)

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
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

1. Download the latest build from [Releases](../../releases/latest).
2. Run `YouTubeMusicDownloader.exe`.
3. If prompted, allow the app to download FFmpeg.

### Run from source

Python 3.10 or newer and Windows 10/11 are required.

Run in the project directory

```powershell
python -m pip install -r requirements.txt
python main.py
```

Use a writable folder on Windows x64. The installer checks SHA-256 for Gyan FFmpeg 9.1, FFprobe and yt-dlp. Python reads the ZIP directly. Some videos require Node.js on PATH.

## Build

```powershell
python -m pip install -r requirements-dev.txt
python build_exe.py
```

The executable is created at `dist\YouTubeMusicDownloader.exe`. Keep the tools directory next to the executable. Use Update yt-dlp in the app for both source and packaged versions.

## Playback and queue

Preview plays up to 30 seconds from a link or a selected result, queue entry or history item. Cancel stops playback. The temporary clip is removed afterwards. Preview requires an internet connection.

The dark theme and pending queue survive restarts. Choose Start queue to resume. Transfer speed and estimated remaining download time appear when available. Duplicate checks use YouTube IDs in the queue and a local SQLite database in `%USERPROFILE%/.yt-music-downloader/library.sqlite3`. Older [ID].mp3 filenames are still recognized within the selected folder and subfolders. Conversion runs in `%TEMP%`. New filenames omit IDs and use numbered suffixes for collisions.

## Download location

By default, files are saved to:

```text
%USERPROFILE%\Music\YouTube-Downloads
```

Change the folder in the app. When artist/album organization is enabled, downloads are placed in matching subfolders.

## Troubleshooting

Use Install tools to repair missing or damaged files. Check the Log tab for details. Update yt-dlp checks the latest stable GitHub release and verifies SHA-256 before replacing the executable.

## Project documents

- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [MIT License](LICENSE)

> Use this app in accordance with applicable laws, platform terms, and the rights of content creators.
