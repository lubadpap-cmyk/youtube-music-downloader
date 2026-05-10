import os
import sys
import re
import yt_dlp
import json
from pathlib import Path
from urllib.parse import urlparse, parse_qs

# Импортируем менеджер FFmpeg
try:
    from ffmpeg_manager import FFmpegManager
    HAS_FFMPEG_MANAGER = True
except ImportError:
    HAS_FFMPEG_MANAGER = False


class YouTubeMusicDownloader:
    def __init__(self, download_path="Downloads"):
        self.download_path = Path(download_path)
        self.download_path.mkdir(parents=True, exist_ok=True)
        self.is_downloading = False
        self.current_progress = 0
        self.cookies_file = Path.home() / ".yt-dlp" / "cookies.txt"
        self._ensure_node_in_path()

        # Очередь загрузок
        self.download_queue = []
        self.queue_progress = {"current": 0, "total": 0, "item": ""}

        # История загрузок
        self.history_file = Path.home() / ".yt-music-downloader" / "history.json"
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self.history = self._load_history()

        # Настройка организации папок
        self.use_folder_structure = True  # Организовать по Исполнитель/Альбом

        # Настройка нормализации громкости
        self.use_volume_normalize = False  # Нормализация громкости через FFmpeg loudnorm

        # Инициализация менеджера FFmpeg
        if HAS_FFMPEG_MANAGER:
            self.ffmpeg_manager = FFmpegManager()
        else:
            self.ffmpeg_manager = None

    def _ensure_node_in_path(self):
        """Добавляет Node.js в PATH если найден"""
        possible_paths = [
            Path("C:/Program Files/nodejs"),
            Path("C:/Program Files (x86)/nodejs"),
            Path.home() / "nodejs",
        ]
        for node_folder in possible_paths:
            if node_folder.exists():
                path_env = os.environ.get("PATH", "")
                if str(node_folder) not in path_env:
                    os.environ["PATH"] = f"{path_env}{os.pathsep}{node_folder}"
                break

    def _get_ffmpeg_path(self):
        """Находит путь к ffmpeg — сначала в текущей папке, затем в PATH"""
        import subprocess

        # 1. Используем FFmpegManager если доступен
        if self.ffmpeg_manager:
            return self.ffmpeg_manager.get_ffmpeg_path()

        # 2. Ищем в текущей папке (рядом с .exe)
        exe_dir = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
        local_ffmpeg = exe_dir / "ffmpeg.exe"
        if local_ffmpeg.exists():
            return str(local_ffmpeg)

        # 3. Ищем в PATH
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=2)
            if result.returncode == 0:
                return 'ffmpeg'  # В PATH
        except:
            pass

        # 4. Стандартные пути
        standard_paths = [
            Path("C:/ffmpeg/bin/ffmpeg.exe"),
            Path("C:/Program Files/ffmpeg/bin/ffmpeg.exe"),
            Path("C:/Program Files (x86)/ffmpeg/bin/ffmpeg.exe"),
        ]
        for path in standard_paths:
            if path.exists():
                return str(path)

        return 'ffmpeg'  # По умолчанию — надеемся на PATH

    def _load_history(self):
        """Загружает историю из файла"""
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def _save_history(self):
        """Сохраняет историю в файл"""
        try:
            # Храним только последние 50 записей
            history_to_save = self.history[-50:] if len(self.history) > 50 else self.history
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(history_to_save, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения истории: {e}")

    def add_to_history(self, url, title, artist, success):
        """Добавляет запись в историю"""
        from datetime import datetime
        entry = {
            'url': url,
            'title': title,
            'artist': artist,
            'success': success,
            'date': datetime.now().isoformat()
        }
        # Удаляем дубликаты по URL
        self.history = [h for h in self.history if h.get('url') != url]
        self.history.append(entry)
        self._save_history()

    def get_history(self):
        """Возвращает историю в обратном порядке (новые сначала)"""
        return list(reversed(self.history))

    def clear_history(self):
        """Очищает историю"""
        self.history = []
        self._save_history()

    def is_playlist(self, url):
        """Проверяет, является ли URL плейлистом"""
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        return 'list' in query and query['list']

    def get_playlist_info(self, url):
        """Получает информацию о плейлисте"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,
                'socket_timeout': 10,
                'extractor_args': {
                    'youtube': {
                        'player_client': ['web', 'android', 'tv_embedded'],
                    }
                },
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                entries = info.get('entries', [])
                return {
                    'title': info.get('title', 'Unknown Playlist'),
                    'uploader': info.get('uploader', 'Unknown'),
                    'count': len(entries),
                    'entries': [{'url': e.get('url', e.get('webpage_url', '')), 'title': e.get('title', 'Unknown')} for e in entries if e]
                }
        except Exception as e:
            print(f"Ошибка получения плейлиста: {e}")
            return None

    def add_to_queue(self, url, quality='192'):
        """Добавляет URL в очередь"""
        self.download_queue.append({'url': url, 'quality': quality})
        return len(self.download_queue)

    def clear_queue(self):
        """Очищает очередь"""
        self.download_queue.clear()
        self.queue_progress = {"current": 0, "total": 0, "item": ""}

    def get_queue_size(self):
        """Возвращает размер очереди"""
        return len(self.download_queue)

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes', 0) or d.get('total_bytes_estimate', 0)
            downloaded_bytes = d.get('downloaded_bytes', 0)
            if total_bytes > 0:
                self.current_progress = int((downloaded_bytes / total_bytes) * 100)
                speed = d.get('_speed_str', 'N/A')
                eta = d.get('_eta_str', 'N/A')
                print(f"Скачивание: {self.current_progress}% | Скорость: {speed} | Осталось: {eta}")
        elif d['status'] == 'finished':
            print("Скачивание завершено, обработка...")
            self.current_progress = 100

    def _sanitize_url(self, url):
        url = url.strip()
        parsed = urlparse(url)
        query = parse_qs(parsed.query)

        if 'music.youtube.com' in parsed.netloc and 'v' in query and query['v']:
            return f"https://www.youtube.com/watch?v={query['v'][0]}"

        if 'v' in query and query['v']:
            return f"https://www.youtube.com/watch?v={query['v'][0]}"

        if parsed.netloc in ('youtu.be', 'www.youtu.be') and parsed.path:
            video_id = parsed.path.lstrip('/')
            return f"https://www.youtube.com/watch?v={video_id}"

        if '/shorts/' in parsed.path:
            video_id = parsed.path.split('/shorts/')[-1].split('/')[0]
            return f"https://www.youtube.com/watch?v={video_id}"

        return url

    def _get_download_opts(self, quality, format_str):
        """Создает опции скачивания с указанным форматом"""
        js_runtime_path = None
        # Ищем Node.js в стандартных путях
        for node_path in [
            Path("C:/Program Files/nodejs/node.exe"),
            Path("C:/Program Files (x86)/nodejs/node.exe"),
            Path.home() / "nodejs/node.exe",
        ]:
            if node_path.exists():
                js_runtime_path = str(node_path)
                break

        # Шаблон имени файла в зависимости от настройки организации
        base_path = str(self.download_path).replace('\\', '/')
        if self.use_folder_structure:
            # Структура: Исполнитель/Альбом/Трек.mp3
            outtmpl = f"{base_path}/%(artist,uploader)s/%(album,playlist_title)s/%(title)s.%(ext)s"
        else:
            # Простая структура: Исполнитель - Трек.mp3
            outtmpl = f"{base_path}/%(artist,uploader)s - %(title)s.%(ext)s"

        opts = {
            'format': format_str,
            'writethumbnail': True,
            'embedthumbnail': True,
            'addmetadata': True,
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': quality,
                },
                {
                    'key': 'FFmpegMetadata',
                    'add_metadata': True,
                },
                {
                    'key': 'EmbedThumbnail',
                    'already_have_thumbnail': False,
                },
            ],
            'outtmpl': outtmpl,
            'quiet': False,
            'no_warnings': False,
            'progress_hooks': [self.progress_hook],
            'socket_timeout': 30,
            'retries': 10,
            'skip_unavailable_fragments': True,
            'ignore_errors': False,
            'age_limit': None,
            'extractor_args': {
                'youtube': {
                    'player_client': ['web', 'android', 'tv_embedded'],
                }
            },
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            },
        }

        if js_runtime_path:
            opts['js_runtimes'] = {'node': {'path': js_runtime_path}}

        if self.cookies_file.exists():
            opts['cookiefile'] = str(self.cookies_file)

        return opts

    def download_music(self, url, quality='192'):
        """Скачивает одно видео/аудио"""
        if not url.strip():
            return False, "URL не может быть пустым"

        if 'youtube' not in url.lower() and 'youtu.be' not in url.lower():
            return False, "Ссылка должна быть с YouTube"

        self.is_downloading = True
        self.current_progress = 0
        original_url = url
        url = self._sanitize_url(url)

        # Форматы для fallback
        formats_to_try = [
            ('bestaudio*', 'лучший аудио формат'),
            ('bestaudio/best', 'альтернативный аудио формат'),
            ('ba[ext=m4a]', 'm4a аудио формат'),
            ('worstaudio', 'резервный аудио формат'),
        ]

        last_error = None

        for fmt, fmt_desc in formats_to_try:
            try:
                print(f"Пробую формат: {fmt_desc} ({fmt})")
                opts = self._get_download_opts(quality, fmt)

                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    title = info.get('title', 'Unknown')
                    artist = info.get('artist') or info.get('uploader', 'Unknown Artist')

                    # Нормализация громкости если включена
                    if self.use_volume_normalize:
                        downloaded_file = self._find_downloaded_file(info, self.download_path)
                        if downloaded_file:
                            self.normalize_volume(downloaded_file)

                    self.is_downloading = False
                    self.add_to_history(original_url, title, artist, True)
                    return True, f"✓ '{artist} - {title}' успешно скачана! (формат: {fmt_desc})"

            except Exception as e:
                last_error = str(e)
                print(f"Формат {fmt} не сработал: {last_error[:100]}")
                continue

        self.is_downloading = False
        self.add_to_history(original_url, "Unknown", "Unknown Artist", False)

        # Обработка финальной ошибки
        if "403" in last_error or "Forbidden" in last_error:
            return False, "❌ Ошибка доступа (403). Попробуйте обновить yt-dlp кнопкой 'Обновить'"
        elif "Sign in to confirm" in last_error or "age-restricted" in last_error:
            return False, "❌ Видео защищено авторизацией или возрастным ограничением"
        elif "ffmpeg" in last_error.lower():
            return False, "❌ ffmpeg не установлен. Скачайте с https://ffmpeg.org/download.html"
        elif "Video unavailable" in last_error:
            return False, "❌ Видео недоступно или удалено"
        elif "Requested format is not available" in last_error:
            return False, "❌ Все форматы недоступны. Попробуйте другое видео или обновите yt-dlp."
        else:
            first_line = last_error.split('\n')[0]
            return False, f"❌ Ошибка: {first_line[:120]}"

    def process_queue(self, progress_callback=None):
        """Обрабатывает очередь загрузок"""
        total = len(self.download_queue)
        self.queue_progress = {"current": 0, "total": total, "item": ""}

        results = []

        while self.download_queue:
            item = self.download_queue[0]
            self.queue_progress["current"] += 1
            self.queue_progress["item"] = item['url']

            if progress_callback:
                progress_callback(f"[{self.queue_progress['current']}/{total}] Скачиваю...")

            success, message = self.download_music(item['url'], item['quality'])
            results.append({'url': item['url'], 'success': success, 'message': message})

            if self.download_queue:
                self.download_queue.pop(0)

        self.queue_progress = {"current": 0, "total": 0, "item": ""}
        return results

    def get_download_path(self):
        return str(self.download_path.absolute())

    def set_download_path(self, path):
        self.download_path = Path(path)
        self.download_path.mkdir(parents=True, exist_ok=True)

    def get_video_info(self, url):
        try:
            url = self._sanitize_url(url)
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'socket_timeout': 10,
                'extractor_args': {
                    'youtube': {
                        'player_client': ['web', 'android', 'tv_embedded'],
                    }
                },
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return {
                    'title': info.get('title', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', 'Unknown'),
                }
        except Exception:
            return None

    def search_youtube(self, query, max_results=10):
        """Ищет видео на YouTube по запросу"""
        try:
            search_query = f"ytsearch{max_results}:{query}"
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'socket_timeout': 10,
                'extract_flat': True,
                'extractor_args': {
                    'youtube': {
                        'player_client': ['web', 'android', 'tv_embedded'],
                    }
                },
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                result = ydl.extract_info(search_query, download=False)
                entries = result.get('entries', [])
                return [{
                    'title': e.get('title', 'Unknown'),
                    'url': f"https://www.youtube.com/watch?v={e.get('id', '')}",
                    'duration': e.get('duration', 0),
                    'uploader': e.get('uploader', 'Unknown')
                } for e in entries if e]
        except Exception as e:
            print(f"Ошибка поиска: {e}")
            return []

    def _get_artist_album_template(self, info):
        """Создает путь Исполнитель/Альбом/Трек на основе метаданных"""
        artist = info.get('artist') or info.get('uploader', 'Unknown Artist')
        album = info.get('album') or 'Unknown Album'
        title = info.get('title', 'Unknown Track')

        # Очищаем имена от недопустимых символов
        def sanitize_filename(name):
            import re
            # Удаляем недопустимые символы для Windows
            name = re.sub(r'[<>:"/\\|?*]', '', name)
            return name.strip()[:100]  # Ограничиваем длину

        artist = sanitize_filename(artist)
        album = sanitize_filename(album)
        title = sanitize_filename(title)

        return artist, album, title

    def normalize_volume(self, filepath):
        """Нормализует громкость аудио файла через FFmpeg loudnorm"""
        import subprocess
        import tempfile
        import shutil

        filepath = Path(filepath)
        if not filepath.exists():
            print(f"Файл не найден для нормализации: {filepath}")
            return False

        # Получаем путь к ffmpeg
        ffmpeg_path = self._get_ffmpeg_path()

        # Создаем временный файл
        temp_file = tempfile.mktemp(suffix=filepath.suffix)

        try:
            # FFmpeg loudnorm фильтр для нормализации к стандарту EBU R128
            # I=-16 - интегральная громкость (LUFS)
            # TP=-1.5 - максимальный true peak (dB)
            # LRA=11 - громкостной диапазон (LU)
            cmd = [
                ffmpeg_path, '-y',
                '-i', str(filepath),
                '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                '-c:a', 'libmp3lame',
                '-q:a', '2',
                '-metadata', 'normalized=true',
                temp_file
            ]

            print(f"🔊 Нормализую громкость: {filepath.name}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 минут максимум
            )

            if result.returncode == 0:
                # Заменяем оригинальный файл
                shutil.move(temp_file, filepath)
                print(f"✅ Громкость нормализована: {filepath.name}")
                return True
            else:
                print(f"❌ Ошибка нормализации: {result.stderr[:200]}")
                if Path(temp_file).exists():
                    Path(temp_file).unlink()
                return False

        except subprocess.TimeoutExpired:
            print("⏱️ Таймаут нормализации (5 минут)")
            if Path(temp_file).exists():
                Path(temp_file).unlink()
            return False
        except Exception as e:
            print(f"❌ Ошибка нормализации: {e}")
            if Path(temp_file).exists():
                Path(temp_file).unlink()
            return False

    def _find_downloaded_file(self, info, base_path):
        """Находит скачанный файл по информации из yt-dlp"""
        title = info.get('title', 'Unknown')
        artist = info.get('artist') or info.get('uploader', 'Unknown Artist')

        # Возможные пути к файлу
        if self.use_folder_structure:
            # Структура: Исполнитель/Альбом/Трек.mp3
            album = info.get('album') or info.get('playlist_title') or 'Unknown Album'
            possible_paths = [
                Path(base_path) / self._sanitize_path(artist) / self._sanitize_path(album) / f"{self._sanitize_path(title)}.mp3",
                Path(base_path) / artist / album / f"{title}.mp3",
            ]
        else:
            possible_paths = [
                Path(base_path) / f"{self._sanitize_path(artist)} - {self._sanitize_path(title)}.mp3",
                Path(base_path) / f"{artist} - {title}.mp3",
            ]

        # Ищем файл
        for path in possible_paths:
            if path.exists():
                return path

        # Ищем по шаблону
        base = Path(base_path)
        for pattern in ["*.mp3", "**/*.mp3"]:
            files = list(base.glob(pattern))
            if files:
                # Берем самый новый файл
                return max(files, key=lambda p: p.stat().st_mtime)

        return None

    def _sanitize_path(self, name):
        """Очищает имя для использования в пути"""
        # Удаляем недопустимые символы для Windows
        name = re.sub(r'[<>:"/\\|?*]', '', str(name))
        return name.strip()[:100]

    def update_yt_dlp(self):
        try:
            import subprocess
            subprocess.run(['pip', 'install', '--upgrade', 'yt-dlp'],
                           capture_output=True, timeout=60)
            return True
        except Exception:
            return False
