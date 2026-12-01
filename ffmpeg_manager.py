"""
Менеджер для автоматической загрузки и установки FFmpeg
"""
import os
import sys
import hashlib
import queue
import re
import shutil
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import threading
from urllib.parse import urlparse


class FFmpegManager:
    """Управляет загрузкой и установкой FFmpeg"""

    FFMPEG_ARCHIVE_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.7z"
    FFMPEG_CHECKSUM_URL = f"{FFMPEG_ARCHIVE_URL}.sha256"
    FFMPEG_VERSION_URL = f"{FFMPEG_ARCHIVE_URL}.ver"
    SEVEN_ZIP_RELEASE_API = "https://api.github.com/repos/ip7z/7zip/releases/latest"

    def __init__(self, target_dir=None):
        if target_dir:
            self.target_dir = Path(target_dir)
        else:
            # Для .exe - рядом с exe, для Python - в папке проекта
            if getattr(sys, 'frozen', False):
                self.target_dir = Path(sys.executable).parent
            else:
                self.target_dir = Path(__file__).parent

        self.ffmpeg_path = self.target_dir / "ffmpeg.exe"
        self.download_window = None
        self.progress_var = None

    def is_installed(self):
        """Проверяет установлен ли ffmpeg"""
        if self.ffmpeg_path.exists():
            return True

        # Проверяем в PATH
        import subprocess
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=2)
            return result.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def download_ffmpeg(self, parent_window=None, callback=None):
        """Загружает ffmpeg с показом прогресса"""
        if self.is_installed():
            if callback:
                callback(True)
            return True

        # Создаем окно загрузки
        if parent_window:
            self._show_download_window(parent_window, callback)
        else:
            # Загрузка без GUI
            self._download_in_background(callback)

        return None  # Асинхронно

    def _show_download_window(self, parent, callback):
        """Показывает окно с прогрессом загрузки"""
        window = tk.Toplevel(parent)
        window.title("📥 Загрузка FFmpeg")
        window.geometry("400x150")
        window.resizable(False, False)
        window.transient(parent)
        window.grab_set()

        # Центрируем окно
        window.update_idletasks()
        x = (window.winfo_screenwidth() // 2) - (400 // 2)
        y = (window.winfo_screenheight() // 2) - (150 // 2)
        window.geometry(f"+{x}+{y}")

        # UI
        ttk.Label(window, text="FFmpeg не найден. Загрузка...", font=("Arial", 11)).pack(pady=10)

        self.progress_var = tk.DoubleVar(value=0)
        progress = ttk.Progressbar(window, variable=self.progress_var, maximum=100, length=350)
        progress.pack(pady=5)

        status_label = ttk.Label(window, text="Подключение...", font=("Arial", 9))
        status_label.pack(pady=5)

        self.download_window = window
        ui_events = queue.Queue()

        def process_events():
            while True:
                try:
                    event, value = ui_events.get_nowait()
                except queue.Empty:
                    break

                if event == "status":
                    status_label.config(text=value)
                elif event == "progress":
                    self.progress_var.set(value)
                elif event == "finished":
                    self._finish_download(window, value, callback)
                    return

            if window.winfo_exists():
                window.after(50, process_events)

        # Запускаем загрузку в фоне
        def download_thread():
            success = self._download_with_progress(
                status_callback=lambda text: ui_events.put(("status", text)),
                progress_callback=lambda value: ui_events.put(("progress", value)),
            )
            ui_events.put(("finished", success))

        window.protocol("WM_DELETE_WINDOW", lambda: None)
        window.after(50, process_events)
        threading.Thread(target=download_thread, daemon=True).start()

    def _download_with_progress(self, status_callback=None, progress_callback=None):
        """Загружает ffmpeg с обновлением прогресса"""
        if status_callback:
            status_callback("Скачивание FFmpeg (~35 MB)...")
        return self._download_and_install(progress_callback, status_callback)

    def _download_and_install(self, progress_callback=None, status_callback=None):
        """Downloads the official Gyan essentials archive and verifies its checksum."""
        temp_exe = None
        try:
            import tempfile

            self.target_dir.mkdir(parents=True, exist_ok=True)
            version = self._get_release_version()
            expected_hash = self._get_expected_hash(self.FFMPEG_CHECKSUM_URL)

            with tempfile.TemporaryDirectory(prefix='ffmpeg-install-') as work_dir:
                work_path = Path(work_dir)
                archive_path = work_path / 'ffmpeg.7z'
                extractor_path = work_path / '7zr.exe'
                if status_callback:
                    status_callback(f"Скачивание FFmpeg {version} (~35 MB)...")
                actual_hash = self._download_archive(
                    self.FFMPEG_ARCHIVE_URL,
                    archive_path,
                    progress_callback,
                )
                if actual_hash != expected_hash:
                    raise ValueError("Контрольная сумма FFmpeg не совпала")

                if status_callback:
                    status_callback("Проверка архива и распаковка...")
                self._download_7zip_extractor(extractor_path)
                extracted_ffmpeg = self._extract_ffmpeg(
                    archive_path,
                    work_path / 'extract',
                    extractor_path,
                )
                with tempfile.NamedTemporaryFile(
                    dir=self.target_dir,
                    prefix='.ffmpeg-',
                    suffix='.exe',
                    delete=False,
                ) as temp:
                    temp_exe = temp.name
                    with extracted_ffmpeg.open('rb') as source:
                        shutil.copyfileobj(source, temp)

                os.replace(temp_exe, self.ffmpeg_path)
                temp_exe = None

            if progress_callback:
                progress_callback(100)
            return True

        except Exception as e:
            print(f"Ошибка загрузки FFmpeg: {e}")
            return False
        finally:
            if temp_exe and Path(temp_exe).exists():
                Path(temp_exe).unlink()

    def _get_release_version(self):
        request = urllib.request.Request(
            self.FFMPEG_VERSION_URL,
            headers={'User-Agent': 'YouTubeMusicDownloader'},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            version = response.read(128).decode('ascii').strip()
        if not re.fullmatch(r'\d+(?:\.\d+)+', version):
            raise ValueError("Не удалось определить версию FFmpeg")
        return version

    @staticmethod
    def _get_expected_hash(url):
        request = urllib.request.Request(
            url,
            headers={'User-Agent': 'YouTubeMusicDownloader'},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            checksum = response.read(256).decode('ascii').strip().split()[0].lower()
        if not re.fullmatch(r'[0-9a-f]{64}', checksum):
            raise ValueError("Некорректная SHA-256 контрольная сумма FFmpeg")
        return checksum

    @staticmethod
    def _download_archive(url, destination, progress_callback=None):
        request = urllib.request.Request(
            url,
            headers={'User-Agent': 'YouTubeMusicDownloader'},
        )
        digest = hashlib.sha256()
        downloaded = 0
        with urllib.request.urlopen(request, timeout=60) as response:
            try:
                total_size = int(response.headers.get('Content-Length', 0))
            except (TypeError, ValueError):
                total_size = 0
            with open(destination, 'wb') as archive_file:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    archive_file.write(chunk)
                    digest.update(chunk)
                    downloaded += len(chunk)
                    if total_size > 0 and progress_callback:
                        progress_callback(min(99, downloaded * 100 / total_size))
        return digest.hexdigest()

    @staticmethod
    def _download_7zip_extractor(destination):
        import json

        request = urllib.request.Request(
            FFmpegManager.SEVEN_ZIP_RELEASE_API,
            headers={
                'Accept': 'application/vnd.github+json',
                'User-Agent': 'YouTubeMusicDownloader',
            },
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            release = json.loads(response.read().decode('utf-8'))

        asset = next(
            (item for item in release.get('assets', []) if item.get('name') == '7zr.exe'),
            None,
        )
        if not asset:
            raise RuntimeError("В релизе 7-Zip не найден 7zr.exe")

        asset_url = asset.get('browser_download_url', '')
        parsed_url = urlparse(asset_url)
        if (
            parsed_url.scheme != 'https'
            or parsed_url.hostname != 'github.com'
            or not parsed_url.path.startswith('/ip7z/7zip/releases/download/')
        ):
            raise ValueError("Неизвестный источник 7-Zip")

        expected_digest = asset.get('digest', '').lower()
        if not re.fullmatch(r'sha256:[0-9a-f]{64}', expected_digest):
            raise ValueError("Для 7-Zip отсутствует корректная SHA-256 сумма")

        actual_digest = FFmpegManager._download_archive(asset_url, destination)
        if f"sha256:{actual_digest}" != expected_digest:
            raise ValueError("Контрольная сумма 7-Zip не совпала")

    @staticmethod
    def _extract_ffmpeg(archive_path, destination, extractor_path):
        import subprocess

        listing = subprocess.run(
            [str(extractor_path), 'l', '-slt', str(archive_path)],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=60,
            check=True,
        )
        member = next(
            (
                line[len('Path = '):].strip()
                for line in listing.stdout.splitlines()
                if line.startswith('Path = ')
                and FFmpegManager._is_ffmpeg_member(line[len('Path = '):].strip())
            ),
            None,
        )
        if not member:
            raise RuntimeError("В архиве не найден bin/ffmpeg.exe")

        destination = Path(destination)
        destination.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                str(extractor_path),
                'x',
                str(archive_path),
                f'-o{destination}',
                member,
                '-y',
            ],
            capture_output=True,
            timeout=120,
            check=True,
        )

        parts = member.replace('\\', '/').split('/')
        extraction_root = Path(destination).resolve()
        extracted = extraction_root.joinpath(*parts)
        resolved = extracted.resolve()
        common_path = os.path.commonpath((str(extraction_root), str(resolved)))
        if os.path.normcase(common_path) != os.path.normcase(str(extraction_root)):
            raise ValueError("Путь FFmpeg выходит за каталог распаковки")
        if extracted.is_symlink() or not extracted.is_file():
            raise ValueError("Файл FFmpeg в архиве некорректен")
        return extracted

    @staticmethod
    def _is_ffmpeg_member(name):
        normalized = name.replace('\\', '/')
        parts = normalized.split('/')
        return (
            len(parts) >= 3
            and not normalized.startswith('/')
            and ':' not in parts[0]
            and not any(part in ('', '.', '..') for part in parts)
            and parts[-2:] == ['bin', 'ffmpeg.exe']
        )

    def _finish_download(self, window, success, callback):
        """Завершает загрузку"""
        window.destroy()

        if success:
            messagebox.showinfo("✅ Успех", "FFmpeg успешно загружен!")
        else:
            messagebox.showerror(
                "❌ Ошибка",
                "Не удалось загрузить FFmpeg автоматически.\n\n"
                "Скачайте проверенную сборку с официальной страницы:\n"
                "https://www.gyan.dev/ffmpeg/builds/\n\n"
                "Распакуйте ffmpeg.exe из essentials-архива в папку с программой."
            )

        if callback:
            callback(success)

    def _download_in_background(self, callback):
        """Загружает без GUI"""
        def download_thread():
            success = self._download_and_install()
            if callback:
                callback(success)

        threading.Thread(target=download_thread, daemon=True).start()

    def get_ffmpeg_path(self):
        """Возвращает путь к ffmpeg или 'ffmpeg' если в PATH"""
        if self.ffmpeg_path.exists():
            return str(self.ffmpeg_path)

        # Проверяем PATH
        import subprocess
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=2)
            if result.returncode == 0:
                return 'ffmpeg'
        except (OSError, subprocess.SubprocessError):
            pass

        return str(self.ffmpeg_path) if self.ffmpeg_path.exists() else 'ffmpeg'


def check_and_install_ffmpeg(parent_window=None, callback=None):
    """
    Проверяет ffmpeg и предлагает установить если нет
    Возвращает True если ffmpeg доступен, False если нет
    """
    manager = FFmpegManager()

    if manager.is_installed():
        if callback:
            callback(True)
        return True

    # Спрашиваем пользователя
    if parent_window:
        result = messagebox.askyesno(
            "📥 Требуется FFmpeg",
            "Для работы программы нужен FFmpeg (~35 MB).\n\n"
            "Скачать и установить автоматически?\n\n"
            "(FFmpeg необходим для конвертации видео в MP3)"
        )

        if result:
            manager.download_ffmpeg(parent_window, callback)
            return None  # Асинхронно
        else:
            messagebox.showwarning(
                "⚠️ Предупреждение",
                "Без FFmpeg скачивание не будет работать.\n\n"
                "Вы можете скачать FFmpeg позже:\n"
                "https://www.gyan.dev/ffmpeg/builds/"
            )
            if callback:
                callback(False)
            return False
    else:
        # Без GUI - пробуем фоновую загрузку
        manager.download_ffmpeg(None, callback)
        return None


if __name__ == "__main__":
    # Тест
    root = tk.Tk()
    root.withdraw()
    check_and_install_ffmpeg(root, lambda s: print(f"Результат: {s}"))
    root.mainloop()
