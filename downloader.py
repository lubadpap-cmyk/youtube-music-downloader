import json
import os
import re
import subprocess
import tempfile
import threading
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


class Cancelled(Exception):
    pass


class YouTubeMusicDownloader:
    def __init__(self, tools=None):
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

    def download_music(self, item, settings, progress):
        folder = Path(settings['folder'])
        folder.mkdir(parents=True, exist_ok=True)
        prefix = ('%(artist,uploader|Unknown)s/%(album,playlist_title|Singles)s/'
                  if settings['sort'] else '%(artist,uploader|Unknown)s - ')
        args = ['--no-playlist', '--no-simulate', '--no-overwrites', '--newline',
                '--progress', '--progress-delta', '0.3',
                '--progress-template', 'download:P%(progress._percent_str)s',
                '--progress-template', 'postprocess:C%(progress.status)s',
                '--print', 'after_move:%(.{filepath,title,artist,uploader})j',
                '-f', 'bestaudio/best', '-x', '--audio-format', 'mp3',
                '--audio-quality', item['quality'] + 'K', '--embed-metadata',
                '--embed-thumbnail', '--windows-filenames', '-P', str(folder),
                '-o', prefix + '%(title)s [%(id)s].%(ext)s']
        if settings['normalize']:
            args += ['--postprocessor-args', 'ExtractAudio+ffmpeg_o:-af loudnorm=I=-16:TP=-1.5:LRA=11']
        result = {}

        def receive(line):
            if line.startswith('{'):
                result.update(json.loads(line))
            elif line.startswith('C'):
                progress(95)
            elif match := re.match(r'P\s*([\d.]+)%', line):
                progress(min(90, int(float(match[1]) * .9)))

        # Only move a finished file to the library. Cancellation discards partial conversions.
        with tempfile.TemporaryDirectory(dir=folder, prefix='.yt-work-') as work:
            self.run(args + ['-P', 'temp:' + work, '--', item['url']], receive)
        path = Path(result.get('filepath') or '')
        if path.suffix.lower() != '.mp3' or not path.is_file() or not path.stat().st_size:
            raise RuntimeError('No MP3 produced')
        progress(100)
        return dict(url=item['url'], title=result.get('title') or path.stem,
                    artist=result.get('artist') or result.get('uploader') or '',
                    success=True, date=datetime.now().isoformat(), path=str(path))
