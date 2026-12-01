"""
Менеджер для автоматической загрузки и установки FFmpeg
"""
import os
import sys
import zipfile
import queue
import shutil
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import threading


class FFmpegManager:
    """Управляет загрузкой и установкой FFmpeg"""

    # URL для скачивания FFmpeg (essentials build - минимальный)
    FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"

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
            status_callback("Скачивание FFmpeg (~80 MB)...")
        return self._download_and_install(progress_callback, status_callback)

    def _download_and_install(self, progress_callback=None, status_callback=None):
        """Скачивает архив и устанавливает только ffmpeg.exe."""
        temp_zip = None
        temp_exe = None
        try:
            import tempfile

            self.target_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(suffix='.zip', delete=False) as temp:
                temp_zip = temp.name

            # Загружаем с прогрессом
            def download_progress(block_num, block_size, total_size):
                if total_size > 0 and progress_callback:
                    downloaded = block_num * block_size
                    percent = min(100, (downloaded / total_size) * 100)
                    progress_callback(percent)

            urllib.request.urlretrieve(
                self.FFMPEG_URL,
                temp_zip,
                reporthook=download_progress
            )

            if status_callback:
                status_callback("Распаковка...")
            with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
                for member in zip_ref.infolist():
                    parts = member.filename.replace('\\', '/').split('/')
                    if member.is_dir() or '..' in parts or parts[-2:] != ['bin', 'ffmpeg.exe']:
                        continue

                    with zip_ref.open(member, 'r') as source:
                        with tempfile.NamedTemporaryFile(
                            dir=self.target_dir,
                            prefix='.ffmpeg-',
                            suffix='.exe',
                            delete=False,
                        ) as temp:
                            temp_exe = temp.name
                            shutil.copyfileobj(source, temp)

                    os.replace(temp_exe, self.ffmpeg_path)
                    temp_exe = None
                    if progress_callback:
                        progress_callback(100)
                    return True

            raise RuntimeError("В архиве не найден bin/ffmpeg.exe")

        except Exception as e:
            print(f"Ошибка загрузки FFmpeg: {e}")
            return False
        finally:
            for temp_path in (temp_zip, temp_exe):
                if temp_path and Path(temp_path).exists():
                    Path(temp_path).unlink()

    def _finish_download(self, window, success, callback):
        """Завершает загрузку"""
        window.destroy()

        if success:
            messagebox.showinfo("✅ Успех", "FFmpeg успешно загружен!")
        else:
            messagebox.showerror(
                "❌ Ошибка",
                "Не удалось загрузить FFmpeg автоматически.\n\n"
                "Пожалуйста, скачайте вручную:\n"
                "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip\n\n"
                "И распакуйте ffmpeg.exe в папку с программой."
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
            "Для работы программы нужен FFmpeg (~80 MB).\n\n"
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
