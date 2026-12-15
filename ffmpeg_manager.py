"""Pinned Windows tools. Never search the current directory or PATH for FFmpeg."""
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

APP = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
FF_URL = 'https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip'
ZIP_HASH = 'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd'
FF = {
    'ffmpeg.exe': 'ed8f66cb877087a96f5bbb40a2944f0e764f2ad8870d5cb647360d912e62bc07',
    'ffprobe.exe': 'df0199f606faa88e9ad192732a7c3987acfb647663534c297772e17730611a08',
}
BASE = '2026.12.12'
BASE_HASH = '4ecf269cf8d492df9a1e5c8b52658a2b531bb18cb7739045229707fa3d8c76b6'
RELEASES = 'https://github.com/yt-dlp/yt-dlp/releases/download/'


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f'SHA-256 ≠ {expected} ({path.name})')


def download(url, path, expected, report):
    with urllib.request.urlopen(url, timeout=45) as response, path.open('wb') as out:
        if not response.url.startswith('https://'):
            raise ValueError('HTTPS')
        while block := response.read(1024 * 1024):
            out.write(block)
            report(f'{path.name} · {out.tell() // 1048576} MiB')
    verify(path, expected)


class FFmpegManager:
    def __init__(self, directory=APP / 'tools'):
        self.folder = directory
        self.ffmpeg = directory / 'ffmpeg.exe'
        self.engine = directory / 'yt-dlp.exe'
        self.record = directory / 'version.json'

    def version(self):
        if not self.record.exists():
            return BASE, BASE_HASH
        version, digest = json.loads(self.record.read_text('utf8'))
        if not re.fullmatch(r'\d{4}\.\d\d\.\d\d(?:\.\d+)?', version) or version < BASE:
            raise ValueError('yt-dlp version.json')
        return version, BASE_HASH if version == BASE else digest

    def check(self):
        for name, digest in FF.items():
            verify(self.folder / name, digest)
        verify(self.engine, self.version()[1])

    def install(self, report):
        self.folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.folder) as tmp:
            stage = Path(tmp)
            try:
                for name, digest in FF.items():
                    verify(self.folder / name, digest)
            except (FileNotFoundError, ValueError):
                archive = stage / 'ffmpeg.zip'
                download(FF_URL, archive, ZIP_HASH, report)
                with zipfile.ZipFile(archive) as z:
                    for name, digest in FF.items():
                        with z.open('ffmpeg-9.1-essentials_build/bin/' + name) as src:
                            with (stage / name).open('wb') as dst:
                                shutil.copyfileobj(src, dst)
                        verify(stage / name, digest)
                for name in FF:
                    os.replace(stage / name, self.folder / name)
            try:
                verify(self.engine, self.version()[1])
            except (FileNotFoundError, ValueError, TypeError):
                self.replace_engine(stage, BASE, BASE_HASH, report)
        self.check()

    def replace_engine(self, stage, version, digest, report):
        binary = stage / self.engine.name
        download(f'{RELEASES}{version}/yt-dlp.exe', binary, digest, report)
        record = stage / self.record.name
        record.write_text(json.dumps([version, digest]), 'utf8')
        os.replace(binary, self.engine)
        os.replace(record, self.record)

    def update(self, report):
        url = 'https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest'
        with urllib.request.urlopen(url, timeout=20) as response:
            release = json.load(response)
        version = release['tag_name']
        if not re.fullmatch(r'\d{4}\.\d\d\.\d\d(?:\.\d+)?', version):
            raise ValueError(version)
        if version <= self.version()[0]:
            return self.version()[0]
        asset = next(a for a in release['assets'] if a['name'] == 'yt-dlp.exe')
        digest = asset.get('digest') or ''
        if (asset['browser_download_url'] != f'{RELEASES}{version}/yt-dlp.exe'
                or not re.fullmatch(r'sha256:[a-f0-9]{64}', digest)):
            raise ValueError('yt-dlp SHA-256')
        with tempfile.TemporaryDirectory(dir=self.folder) as tmp:
            self.replace_engine(Path(tmp), version, digest[7:], report)
        return version
