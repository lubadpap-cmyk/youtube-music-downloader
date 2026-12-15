import json
import os
import re
import shutil
import sqlite3
from contextlib import closing
import subprocess
import tempfile
import threading
import wave
import winsound
from pathlib import Path
from urllib.parse import parse_qs, urlparse, quote_plus
from datetime import datetime

from ffmpeg_manager import FFmpegManager
from process_job import Job

DATA = Path.home() / '.yt-music-downloader'
HOSTS = {'youtu.be', 'www.youtu.be', 'youtube.com', 'www.youtube.com',
         'music.youtube.com', 'm.youtube.com'}


def read(path, default):
    try:
        value = json.loads(path.read_text('utf8'))
        if isinstance(value, type(default)):
            return value
    except (OSError, ValueError):
        pass
    return default


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(json.dumps(value, ensure_ascii=False, indent=2).encode('utf8'))
    os.replace(tmp.name, path)


def parse_link(url):
    try:
        p = urlparse(url.strip())
        if p.scheme not in ('http', 'https') or p.hostname not in HOSTS:
            return '', ''
        query = parse_qs(p.query)
        video = query.get('v', [''])[0]
        parts = p.path.strip('/').split('/')
        if p.hostname.endswith('youtu.be'):
            video = parts[0]
        elif parts[0] in ('shorts', 'live', 'embed') and len(parts) > 1:
            video = parts[1]
        playlist = query.get('list', [''])[0]
        return (video if re.fullmatch(r'[\w-]{11}', video, re.ASCII) else '',
                playlist if re.fullmatch(r'[\w-]+', playlist, re.ASCII) else '')
    except ValueError:
        return '', ''


def track(video, music):
    return 'https://' + ('music' if music else 'www') + '.youtube.com/watch?v=' + video


def file_key(path):
    info = path.stat()
    identity = f'{info.st_dev}:{info.st_ino}' if info.st_ino else os.path.normcase(path.absolute())
    return f'{identity}:{info.st_size}:{info.st_mtime_ns}'


def library_ids(folder, stop, data=DATA):
    found = {}
    known = {}
    database = data / 'library.sqlite3'
    if database.is_file():
        with closing(sqlite3.connect(database)) as db:
            known = dict(db.execute('SELECT file_key, video FROM tracks'))
    for base, dirs, files in os.walk(folder):
        if stop.is_set():
            raise Cancelled()
        dirs[:] = [d for d in dirs if not d.startswith('.yt-work-')]
        for name in files:
            if not name.lower().endswith('.mp3'):
                continue
            if stop.is_set():
                raise Cancelled()
            path = Path(base) / name
            try:
                video = known.get(file_key(path)) if known else None
                if not video:
                    match = re.search(r'\[([A-Za-z0-9_-]{11})\]$', path.stem)
                    if match and path.stat().st_size:
                        video = match[1]
                if video:
                    found[video] = path
            except OSError:
                continue
    return found


def move_unique(source, target):
    """Windows rename never replaces an existing file, even during concurrent downloads."""
    target.parent.mkdir(parents=True, exist_ok=True)
    candidate = target
    number = 1
    while True:
        try:
            if source.stat().st_dev == target.parent.stat().st_dev:
                return source.rename(candidate)
            # Exclusive creation on another drive protects existing tracks.
            with source.open('rb') as src, candidate.open('xb') as dst:
                try:
                    shutil.copyfileobj(src, dst)
                    dst.flush()
                except OSError:
                    dst.close()
                    candidate.unlink(missing_ok=True)
                    raise
            return candidate
        except FileExistsError:
            number += 1
            candidate = target.with_name(f'{target.stem} ({number}){target.suffix}')


def transfer_stats(line):
    percent, speed, eta = line[1:].split('|')
    value = re.search(r'[\d.]+', percent)
    rate = float(speed) if re.fullmatch(r'\d+(?:\.\d+)?', speed) else None
    remaining = int(eta) if eta.isdigit() else None
    return (min(90, int(float(value[0]) * .9)) if value else 0, rate, remaining)


class Cancelled(Exception):
    pass


class YouTubeMusicDownloader:
    def __init__(self, tools=None, data=DATA):
        self.data = data
        self.tools = tools or FFmpegManager()
        self.stop = threading.Event()
        self.job = Job()

    def cancel(self):
        self.stop.set()
        self.job.cancel()

    def run(self, args, line_callback):
        if self.stop.is_set():
            raise Cancelled()
        self.tools.check()
        if self.stop.is_set():
            raise Cancelled()
        cmd = [str(self.tools.engine), '--ignore-config', '--no-plugin-dirs',
               '--encoding', 'utf-8', '--no-colors', '--socket-timeout', '20',
               '--ffmpeg-location', str(self.tools.ffmpeg), '--js-runtimes', 'node']
        cookies = Path.home() / '.yt-dlp/cookies.txt'
        if cookies.is_file():
            cmd.extend(['--cookies', str(cookies)])
        errors = []
        with subprocess.Popen(cmd + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, encoding='utf8', errors='replace',
                              env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT='1'),
                              creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            with self.job.attach(proc):
                if self.stop.is_set():
                    self.job.cancel()
                for line in proc.stdout:
                    line = line.strip()
                    if line.startswith(('ERROR:', 'WARNING:')):
                        errors.append(line)
                    elif line:
                        line_callback(line)
                code = proc.wait()
        if self.stop.is_set() and code:
            raise Cancelled()
        if code:
            raise RuntimeError('\n'.join(errors[-3:]) or f'yt-dlp ({code})')

    def entries(self, query, music=False, playlist=False):
        results = []
        if playlist:
            target = 'https://www.youtube.com/playlist?list=' + query
        else:
            target = ('https://music.youtube.com/search?q=' + quote_plus(query) + '#songs'
                      if music else 'ytsearch15:' + query)

        def collect(line):
            if not line.startswith('{'):
                return
            item = json.loads(line)
            video = str(item.get('id', ''))
            if re.fullmatch(r'[\w-]{11}', video, re.ASCII):
                results.append(dict(url=track(video, music), title=item.get('title') or video,
                                    artist=item.get('uploader') or item.get('channel') or '',
                                    duration=item.get('duration')))

        limit = [] if playlist else ['--playlist-end', '15']
        self.run(['--flat-playlist', '--dump-json', '--yes-playlist', *limit, '--', target], collect)
        return results

    def preview(self, url, playing):
        with tempfile.TemporaryDirectory(prefix='yt-preview-') as tmp:
            self.run(['--no-playlist', '--download-sections', '*0-30',
                      '-f', 'bestaudio/best', '-x', '--audio-format', 'wav',
                      '-P', tmp, '-o', 'preview.%(ext)s', '--', url], lambda _: None)
            if self.stop.is_set():
                raise Cancelled()
            path = Path(tmp) / 'preview.wav'
            with wave.open(str(path), 'rb') as audio:
                seconds = min(30, audio.getnframes() / audio.getframerate())
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            try:
                playing()
                if self.stop.wait(seconds):
                    raise Cancelled()
            finally:
                winsound.PlaySound(None, 0)

    def download_music(self, item, settings, progress):
        folder = Path(settings['folder'])
        folder.mkdir(parents=True, exist_ok=True)
        prefix = ('%(artist,uploader|Unknown)s/%(album,playlist_title|Singles)s/'
                  if settings['sort'] else '%(artist,uploader|Unknown)s - ')
        args = ['--no-playlist', '--no-simulate', '--no-overwrites', '--newline',
                '--progress', '--progress-delta', '0.3',
                '--progress-template', 'download:P%(progress._percent_str)s|%(progress.speed)s|%(progress.eta)s',
                '--progress-template', 'postprocess:C%(progress.status)s',
                '--print', 'after_move:%(.{filepath,title,artist,uploader})j',
                '-f', 'bestaudio/best', '-x', '--audio-format', 'mp3',
                '--audio-quality', item['quality'] + 'K', '--embed-metadata',
                '--embed-thumbnail', '--windows-filenames',
                '-o', prefix + '%(title)s.%(ext)s']
        if settings['normalize']:
            args += ['--postprocessor-args', 'ExtractAudio+ffmpeg_o:-af loudnorm=I=-16:TP=-1.5:LRA=11']
        result = {}

        def receive(line):
            if line.startswith('{'):
                result.update(json.loads(line))
            elif line.startswith('C'):
                progress(95)
            elif line.startswith('P') and line.count('|') == 2:
                progress(*transfer_stats(line))

        # Only move a finished file to the library. Cancellation discards partial conversions.
        with tempfile.TemporaryDirectory(prefix='yt-work-') as work:
            self.run(args + ['-P', work, '--', item['url']], receive)
            if self.stop.is_set():
                raise Cancelled()
            source = Path(result.get('filepath') or '').resolve()
            if source.suffix.lower() != '.mp3' or not source.is_file() or not source.stat().st_size:
                raise RuntimeError('No MP3 produced')
            target = folder / source.relative_to(Path(work).resolve())
            video, _ = parse_link(item['url'])
            if video:
                self.data.mkdir(parents=True, exist_ok=True)
                with closing(sqlite3.connect(self.data / 'library.sqlite3')) as db, db:
                    db.execute('CREATE TABLE IF NOT EXISTS tracks (file_key TEXT PRIMARY KEY, video TEXT NOT NULL)')
                    path = move_unique(source, target)
                    db.execute('INSERT OR REPLACE INTO tracks VALUES (?, ?)', (file_key(path), video))
            else:
                path = move_unique(source, target)
        progress(100)
        return dict(url=item['url'], title=result.get('title') or path.stem,
                    artist=result.get('artist') or result.get('uploader') or '',
                    success=True, date=datetime.now().isoformat(), path=str(path))
