import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import queue
import sys
from pathlib import Path
from downloader import YouTubeMusicDownloader
from ffmpeg_manager import check_and_install_ffmpeg, FFmpegManager
from locales import locale_manager, _

# Пробуем импортировать TkinterDnD для Drag & Drop
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False


class YouTubeMusicDownloaderApp:
    def __init__(self, root):
        self.root = root
        # Register UI update callback for locale changes
        locale_manager.register_callback(self._update_ui_language)
        self.root.title(_('app_title'))
        self.root.geometry("850x850")
        self.root.resizable(True, True)
        
        # Инициализируем загрузчик
        downloads_folder = str(Path.home() / "Music" / "YouTube-Downloads")
        self.downloader = YouTubeMusicDownloader(downloads_folder)
        self.download_thread = None
        self._ui_events = queue.Queue()
        self._operation_active = False
        self._update_running = False
        
        self.setup_ui()
        self.update_progress()

        # Проверяем ffmpeg при запуске (с авто-загрузкой)
        self.root.after(1000, self._check_ffmpeg)

    def _check_ffmpeg(self):
        """Проверяет ffmpeg и предлагает скачать автоматически"""
        def on_check_complete(success):
            if success:
                self.log_message("✅ FFmpeg готов к работе!")
            else:
                self.log_message("⚠️  FFmpeg не найден. Скачивание будет недоступно.")
                self.log_message("   Перезапустите программу для повторной попытки загрузки.")

        # Проверяем и предлагаем скачать
        result = check_and_install_ffmpeg(self.root, on_check_complete)

        if result is True:
            # FFmpeg уже есть
            self.log_message("✅ FFmpeg найден")
        elif result is False:
            # Пользователь отказался от загрузки
            pass
        # Если None - загрузка идет асинхронно

    def setup_ui(self):
        """Создает интерфейс приложения"""
        
        # === Главный фрейм ===
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # === Заголовок ===
        title_label = ttk.Label(main_frame, text="🎵 YouTube Music Downloader", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=10)
        
        # === URL ввод ===
        self.url_label = ttk.Label(main_frame, text=_('url_label'), font=("Arial", 10))
        self.url_label.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        url_input_frame = ttk.Frame(main_frame)
        url_input_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        self.url_entry = ttk.Entry(url_input_frame, width=50)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.url_entry.insert(0, "https://www.youtube.com/watch?v=")
        
        # Добавляем поддержку Ctrl+V для вставки
        self.url_entry.bind('<Control-v>', self.paste_url)
        self.url_entry.bind('<Control-V>', self.paste_url)
        # Поддержка Ctrl+C для копирования
        self.url_entry.bind('<Control-c>', self.copy_url)
        self.url_entry.bind('<Control-C>', self.copy_url)
        
        self.paste_btn = ttk.Button(url_input_frame, text=_('paste'), width=12,
                              command=self.paste_url)
        self.paste_btn.pack(side=tk.LEFT, padx=5)

        # === Кнопки для очереди ===
        queue_btn_frame = ttk.Frame(url_input_frame)
        queue_btn_frame.pack(side=tk.LEFT, padx=5)

        self.add_queue_btn = ttk.Button(queue_btn_frame, text=_('add_to_queue'), width=12,
                  command=self.add_to_queue)
        self.add_queue_btn.pack(side=tk.LEFT, padx=2)
        self.start_queue_btn = ttk.Button(queue_btn_frame, text=_('start_queue'), width=12,
                  command=self.start_queue_download)
        self.start_queue_btn.pack(side=tk.LEFT, padx=2)

        # Очередь загрузок
        self.queue_label = ttk.Label(main_frame, text=f"{_('queue_label')} 0", font=("Arial", 9))
        self.queue_label.grid(row=3, column=0, sticky=tk.W, pady=2)

        # === Поиск YouTube ===
        self.search_label = ttk.Label(main_frame, text=_('search_label'), font=("Arial", 10))
        self.search_label.grid(row=4, column=0, sticky=tk.W, pady=5)

        search_frame = ttk.Frame(main_frame)
        search_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        self.search_entry = ttk.Entry(search_frame, width=50)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.search_entry.bind('<Return>', lambda e: self.search_youtube())

        ttk.Button(search_frame, text=_('search'), width=12,
                  command=self.search_youtube).pack(side=tk.LEFT, padx=5)

        # Настройки
        settings_frame = ttk.Frame(main_frame)
        settings_frame.grid(row=6, column=0, columnspan=3, sticky=tk.W, pady=5)
        
        # Селектор языка
        lang_frame = ttk.Frame(settings_frame)
        lang_frame.pack(side=tk.RIGHT, padx=10)
        ttk.Label(lang_frame, text="🌐").pack(side=tk.LEFT, padx=2)
        self.lang_var = tk.StringVar(value=locale_manager.get_locale())
        lang_combo = ttk.Combobox(lang_frame, textvariable=self.lang_var, 
                                   values=['ru', 'en'], width=5, state='readonly')
        lang_combo.pack(side=tk.LEFT)
        lang_combo.bind('<<ComboboxSelected>>', lambda e: self.change_language(self.lang_var.get()))

        self.folder_structure_var = tk.BooleanVar(value=True)
        self.folder_structure_cb = ttk.Checkbutton(settings_frame, text=_('folder_structure'),
                       variable=self.folder_structure_var,
                       command=self.toggle_folder_structure)
        self.folder_structure_cb.pack(side=tk.LEFT, padx=5)

        # Нормализация громкости
        self.volume_normalize_var = tk.BooleanVar(value=False)
        self.volume_normalize_cb = ttk.Checkbutton(settings_frame, text=_('volume_normalize'),
                       variable=self.volume_normalize_var,
                       command=self.toggle_volume_normalize)
        self.volume_normalize_cb.pack(side=tk.LEFT, padx=15)

        # Drag & Drop подсказка
        if HAS_DND:
            dnd_label = ttk.Label(settings_frame, text="📎 Drag & Drop включен", font=("Arial", 8), foreground="green")
            dnd_label.pack(side=tk.LEFT, padx=10)
            self._setup_drag_drop()

        # === Тип источника ===
        self.source_label = ttk.Label(main_frame, text=_('source_type'), font=("Arial", 10))
        self.source_label.grid(row=7, column=0, sticky=tk.W, pady=5)

        self.source_var = tk.StringVar(value="youtube")
        source_frame = ttk.Frame(main_frame)
        source_frame.grid(row=8, column=0, columnspan=3, sticky=tk.W, pady=5)
        
        self.radio_youtube = ttk.Radiobutton(source_frame, text=_('source_youtube'), variable=self.source_var,
                       value="youtube")
        self.radio_youtube.pack(side=tk.LEFT, padx=5)
        self.radio_music = ttk.Radiobutton(source_frame, text=_('source_music'),
                       variable=self.source_var, value="music")
        self.radio_music.pack(side=tk.LEFT, padx=5)
        self.radio_playlist = ttk.Radiobutton(source_frame, text=_('source_playlist'),
                       variable=self.source_var, value="playlist")
        self.radio_playlist.pack(side=tk.LEFT, padx=5)

        # === Качество ===
        self.quality_label = ttk.Label(main_frame, text=_('quality_label'), font=("Arial", 10))
        self.quality_label.grid(row=9, column=0, sticky=tk.W, pady=5)

        self.quality_var = tk.StringVar(value="192")
        quality_frame = ttk.Frame(main_frame)
        quality_frame.grid(row=10, column=0, columnspan=3, sticky=tk.W, pady=5)

        for quality in ["128", "192", "256", "320"]:
            ttk.Radiobutton(quality_frame, text=quality, variable=self.quality_var,
                          value=quality).pack(side=tk.LEFT, padx=5)

        # === Папка сохранения ===
        self.folder_label = ttk.Label(main_frame, text=_('folder_label'), font=("Arial", 10))
        self.folder_label.grid(row=11, column=0, sticky=tk.W, pady=5)

        folder_frame = ttk.Frame(main_frame)
        folder_frame.grid(row=12, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        self.folder_entry = ttk.Entry(folder_frame, width=50)
        self.folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.folder_entry.insert(0, self.downloader.get_download_path())
        self.folder_entry.config(state='readonly')
        
        self.browse_btn = ttk.Button(folder_frame, text=_('browse'), width=10,
                              command=self.browse_folder)
        self.browse_btn.pack(side=tk.LEFT, padx=5)
        
        # === Прогресс-бар ===
        self.progress_label_text = ttk.Label(main_frame, text=_('progress_label'), font=("Arial", 10))
        self.progress_label_text.grid(row=13, column=0, sticky=tk.W, pady=(10, 5))

        self.progress_var = tk.IntVar(value=0)
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var,
                                           maximum=100, length=600, mode='determinate')
        self.progress_bar.grid(row=14, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        self.progress_percent_label = ttk.Label(main_frame, text="0%", font=("Arial", 9))
        self.progress_percent_label.grid(row=14, column=2, sticky=tk.E, padx=10)

        # === Логи ===
        self.logs_label = ttk.Label(main_frame, text=_('logs_label'), font=("Arial", 10))
        self.logs_label.grid(row=15, column=0, sticky=tk.W, pady=(10, 5))

        self.log_text = scrolledtext.ScrolledText(main_frame, height=12, width=80,
                                                  font=("Courier", 8))
        self.log_text.grid(row=16, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        self.log_text.config(state=tk.DISABLED)

        # === Кнопки ===
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=17, column=0, columnspan=3, sticky=tk.W, pady=10)
        
        self.download_btn = ttk.Button(button_frame, text=_('download'), width=18,
                                       command=self.start_download)
        self.download_btn.pack(side=tk.LEFT, padx=3)
        
        self.open_folder_btn = ttk.Button(button_frame, text=_('open_folder'), width=18,
                                          command=self.open_folder)
        self.open_folder_btn.pack(side=tk.LEFT, padx=3)
        
        self.update_btn = ttk.Button(button_frame, text=_('update'), width=18,
                                     command=self.update_yt_dlp)
        self.update_btn.pack(side=tk.LEFT, padx=3)
        
        self.clear_btn = ttk.Button(button_frame, text=_('clear'), width=18,
                                    command=self.clear_logs)
        self.clear_btn.pack(side=tk.LEFT, padx=3)

        self.history_btn = ttk.Button(button_frame, text=_('history'), width=18,
                                     command=self.show_history)
        self.history_btn.pack(side=tk.LEFT, padx=3)

        # Настройки сетки
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(16, weight=1)

    def log_message(self, message):
        """Добавляет сообщение в логи"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)  # Автоскролл в конец
        self.log_text.config(state=tk.DISABLED)

    def _post_to_ui(self, callback, *args):
        self._ui_events.put((callback, args))

    def paste_url(self, event=None):
        """Вставляет URL из буфера обмена"""
        try:
            # Получаем текст из буфера обмена
            clipboard_text = self.root.clipboard_get()
            
            # Очищаем поле и вставляем текст
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, clipboard_text.strip())
            
            self.log_message(f"✓ Ссылка вставлена: {clipboard_text.strip()[:60]}...")
            return 'break'  # Предотвращаем стандартное поведение
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось вставить ссылку: {str(e)}")
            return 'break'

    def copy_url(self, event=None):
        """Копирует URL в буфер обмена"""
        try:
            url = self.url_entry.get()
            if url and url != "https://www.youtube.com/watch?v=":
                self.root.clipboard_clear()
                self.root.clipboard_append(url)
                self.log_message(f"✓ Ссылка скопирована")
            return 'break'
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось скопировать ссылку: {str(e)}")
            return 'break'

    def browse_folder(self):
        """Выбирает папку для сохранения"""
        folder = filedialog.askdirectory(title="Выберите папку для сохранения")
        if folder:
            self.downloader.set_download_path(folder)
            self.folder_entry.config(state=tk.NORMAL)
            self.folder_entry.delete(0, tk.END)
            self.folder_entry.insert(0, folder)
            self.folder_entry.config(state='readonly')
            self.log_message(f"✓ Папка изменена на: {folder}")

    def start_download(self):
        """Запускает скачивание в отдельном потоке"""
        url = self.url_entry.get().strip()
        
        if not url or url == "https://www.youtube.com/watch?v=":
            messagebox.showwarning("Ошибка", "Пожалуйста, введите ссылку YouTube!")
            return
        
        if self._operation_active or self._update_running:
            messagebox.showwarning("Внимание", "Уже идет скачивание!")
            return
        
        quality = self.quality_var.get()
        self._operation_active = True
        
        # Отключаем кнопку
        self.download_btn.config(state=tk.DISABLED)
        self.progress_var.set(0)
        
        # Запускаем скачивание в отдельном потоке
        self.download_thread = threading.Thread(target=self._download_thread,
                                               args=(url, quality),
                                               daemon=True)
        self.download_thread.start()
        
        source = "YouTube Music" if self.source_var.get() == "music" else "YouTube"
        self.log_message(f"🔄 Начинается скачивание с качеством {quality} kbps из {source}...")

    def _download_thread(self, url, quality):
        """Функция для запуска скачивания в отдельном потоке"""
        self._post_to_ui(self.log_message, "ℹ️ Получаю информацию о видео...")
        try:
            info = self.downloader.get_video_info(url)
            if info:
                duration_min = info['duration'] // 60
                self._post_to_ui(self.log_message, f"📝 Название: {info['title']}")
                self._post_to_ui(self.log_message, f"👤 Автор: {info['uploader']}")
                self._post_to_ui(self.log_message, f"⏱️ Длительность: {duration_min} мин")

            success, message = self.downloader.download_music(url, quality)
        except Exception as e:
            self._post_to_ui(self._finish_download, False, f"Не удалось выполнить загрузку: {e}")
            return

        self._post_to_ui(self._finish_download, success, message)

    def _finish_download(self, success, message):
        """Обновляет интерфейс после завершения загрузки."""
        self._operation_active = False
        self.download_btn.config(state=tk.NORMAL)
        if success:
            self.log_message(f"✅ {message}")
            messagebox.showinfo("Успех", message)
        else:
            self.log_message(f"❌ {message}")
            messagebox.showerror("Ошибка скачивания", message)

    def update_yt_dlp(self):
        """Обновляет yt-dlp"""
        if self._operation_active or self._update_running:
            messagebox.showwarning("Внимание", "Дождитесь завершения текущей операции.")
            return

        self._update_running = True
        self.update_btn.config(state=tk.DISABLED)
        self.log_message("🔄 Обновляю yt-dlp...")
        
        def update_thread():
            success = self.downloader.update_yt_dlp()
            self._post_to_ui(self._finish_update, success)
        
        threading.Thread(target=update_thread, daemon=True).start()

    def _finish_update(self, success):
        self._update_running = False
        self.update_btn.config(state=tk.NORMAL)
        if success:
            self.log_message("✅ yt-dlp успешно обновлен!")
            messagebox.showinfo("Успех", "yt-dlp обновлен! Перезагрузите приложение.")
        elif getattr(sys, 'frozen', False):
            self.log_message("⚠️ Обновление yt-dlp не поддерживается в собранной версии.")
            messagebox.showwarning("Недоступно", "Для обновления скачайте новую версию приложения.")
        else:
            self.log_message("❌ Ошибка при обновлении yt-dlp")
            messagebox.showerror("Ошибка", "Не удалось обновить yt-dlp")

    def update_progress(self):
        """Обновляет прогресс-бар"""
        while True:
            try:
                callback, args = self._ui_events.get_nowait()
            except queue.Empty:
                break
            callback(*args)

        progress = self.downloader.current_progress
        self.progress_var.set(progress)
        self.progress_percent_label.config(text=f"{progress}%")
        
        # Повторяем обновление каждые 100мс
        self.root.after(100, self.update_progress)

    def open_folder(self):
        """Открывает папку с загруженными файлами"""
        folder_path = self.downloader.get_download_path()
        if Path(folder_path).exists():
            import subprocess
            subprocess.Popen(f'explorer "{folder_path}"')
        else:
            messagebox.showerror("Ошибка", "Папка не существует!")

    def clear_logs(self):
        """Очищает логи"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def add_to_queue(self):
        """Добавляет URL в очередь"""
        url = self.url_entry.get().strip()
        if not url or url == "https://www.youtube.com/watch?v=":
            messagebox.showwarning("Ошибка", "Введите ссылку!")
            return

        quality = self.quality_var.get()
        if self.source_var.get() == "playlist" and self.downloader.is_playlist(url):
            self._handle_playlist(url, quality)
            return

        size = self.downloader.add_to_queue(url, quality)
        self.update_queue_label()
        self.log_message(f"➕ Добавлено в очередь ({size}): {url[:50]}...")

    def _handle_playlist(self, url, quality):
        """Обрабатывает плейлист"""
        self.log_message("📋 Обнаружен плейлист, получаю информацию...")
        self.add_queue_btn.config(state=tk.DISABLED)

        def playlist_thread():
            playlist_info = self.downloader.get_playlist_info(url)
            self._post_to_ui(self._show_playlist_prompt, playlist_info, quality)

        threading.Thread(target=playlist_thread, daemon=True).start()

    def _show_playlist_prompt(self, playlist_info, quality):
        self.add_queue_btn.config(state=tk.NORMAL)
        if not playlist_info:
            self.log_message("❌ Не удалось получить информацию о плейлисте")
            return

        count = playlist_info['count']
        title = playlist_info['title']

        # Спрашиваем подтверждение
        if messagebox.askyesno("Плейлист",
                               f"Плейлист: {title}\nТреков: {count}\n\nДобавить все треки в очередь?"):
            # Добавляем все треки плейлиста
            for entry in playlist_info['entries']:
                if entry['url']:
                    self.downloader.add_to_queue(entry['url'], quality)
            self.update_queue_label()
            self.log_message(f"📋 Добавлено {count} треков из плейлиста '{title}'")

    def start_queue_download(self):
        """Запускает скачивание очереди"""
        if self.downloader.get_queue_size() == 0:
            messagebox.showwarning("Очередь пуста", "Добавьте ссылки в очередь!")
            return

        if self._operation_active or self._update_running:
            messagebox.showwarning("Внимание", "Уже идет скачивание!")
            return

        self._operation_active = True
        self.download_btn.config(state=tk.DISABLED)
        self.log_message(f"▶️ Начинаю скачивание очереди ({self.downloader.get_queue_size()} треков)...")

        def queue_thread():
            def progress_callback(msg):
                self._post_to_ui(self.log_message, msg)
                self._post_to_ui(self.update_queue_label)

            try:
                results = self.downloader.process_queue(progress_callback)
            except Exception as e:
                self._post_to_ui(self._finish_queue, None, str(e))
                return

            self._post_to_ui(self._finish_queue, results, None)

        threading.Thread(target=queue_thread, daemon=True).start()

    def _finish_queue(self, results, error):
        self._operation_active = False
        self.download_btn.config(state=tk.NORMAL)
        self.update_queue_label()
        if error:
            self.log_message(f"❌ Ошибка обработки очереди: {error}")
            messagebox.showerror("Ошибка", error)
            return

        success_count = sum(1 for item in results if item['success'])
        fail_count = len(results) - success_count
        self.log_message(f"✅ Завершено: {success_count} успешно, {fail_count} ошибок")
        messagebox.showinfo("Готово", f"Скачано: {success_count} из {len(results)}")

    def update_queue_label(self):
        """Обновляет счетчик очереди"""
        size = self.downloader.get_queue_size()
        self.queue_label.config(text=f"Очередь: {size}")

    def show_history(self):
        """Показывает окно истории"""
        history_window = tk.Toplevel(self.root)
        history_window.title("📜 История загрузок")
        history_window.geometry("600x400")

        # Фрейм с кнопками
        btn_frame = ttk.Frame(history_window, padding="10")
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="🗑️ Очистить историю",
                  command=self._clear_history_callback).pack(side=tk.LEFT, padx=5)

        # Список истории
        list_frame = ttk.Frame(history_window, padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True)

        columns = ('date', 'title', 'status')
        tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)

        tree.heading('date', text='Дата')
        tree.heading('title', text='Название')
        tree.heading('status', text='Статус')

        tree.column('date', width=120)
        tree.column('title', width=350)
        tree.column('status', width=80)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Заполняем историю
        history = self.downloader.get_history()
        for entry in history:
            date = entry.get('date', '')[:16].replace('T', ' ')  # Обрезаем до минут
            title = f"{entry.get('artist', 'Unknown')} - {entry.get('title', 'Unknown')}"
            status = "✅" if entry.get('success') else "❌"
            tree.insert('', tk.END, values=(date, title, status), tags=(entry.get('url'),))

        # Контекстное меню
        def on_double_click(event):
            item = tree.selection()[0]
            url = tree.item(item, 'tags')[0]
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, url)
            history_window.destroy()
            self.log_message(f"📝 Выбрано из истории: {url[:50]}...")

        tree.bind('<Double-1>', on_double_click)

        # Сохраняем ссылку на окно
        self._history_window = history_window

    def _clear_history_callback(self):
        """Очищает историю"""
        if messagebox.askyesno("Подтверждение", "Очистить всю историю?"):
            self.downloader.clear_history()
            if hasattr(self, '_history_window'):
                self._history_window.destroy()
            self.log_message("🗑️ История очищена")

    def search_youtube(self):
        """Открывает окно поиска YouTube"""
        query = self.search_entry.get().strip()
        if not query:
            messagebox.showwarning("Ошибка", "Введите название песни для поиска!")
            return

        self.log_message(f"🔍 Ищу: {query}...")

        def search_thread():
            results = self.downloader.search_youtube(query, max_results=10)
            self._post_to_ui(self._show_search_results, results, query)

        threading.Thread(target=search_thread, daemon=True).start()

    def _show_search_results(self, results, query):
        """Показывает результаты поиска"""
        if not results:
            messagebox.showinfo("Результаты", f"Ничего не найдено для: {query}")
            return

        search_window = tk.Toplevel(self.root)
        search_window.title(f"🔍 Результаты поиска: {query}")
        search_window.geometry("700x400")

        # Фрейм с кнопками
        btn_frame = ttk.Frame(search_window, padding="10")
        btn_frame.pack(fill=tk.X)

        ttk.Label(btn_frame, text=f"Найдено: {len(results)} результатов", font=("Arial", 10)).pack(side=tk.LEFT, padx=5)

        # Список результатов
        list_frame = ttk.Frame(search_window, padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True)

        columns = ('title', 'channel', 'duration')
        tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=12)

        tree.heading('title', text='Название')
        tree.heading('channel', text='Канал')
        tree.heading('duration', text='Длительность')

        tree.column('title', width=400)
        tree.column('channel', width=150)
        tree.column('duration', width=80)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Заполняем результаты
        for result in results:
            duration_min = result.get('duration', 0) // 60 if result.get('duration') else 0
            tree.insert('', tk.END, values=(
                result['title'],
                result['uploader'],
                f"{duration_min} мин"
            ), tags=(result['url'],))

        # Кнопки действий
        action_frame = ttk.Frame(search_window, padding="10")
        action_frame.pack(fill=tk.X)

        def add_selected():
            selected = tree.selection()
            if selected:
                item = selected[0]
                url = tree.item(item, 'tags')[0]
                self.url_entry.delete(0, tk.END)
                self.url_entry.insert(0, url)
                search_window.destroy()
                self.log_message(f"📝 Выбрано: {url[:50]}...")

        def add_selected_to_queue():
            selected = tree.selection()
            if selected:
                item = selected[0]
                url = tree.item(item, 'tags')[0]
                quality = self.quality_var.get()
                size = self.downloader.add_to_queue(url, quality)
                self.update_queue_label()
                self.log_message(f"➕ Добавлено в очередь ({size}): {url[:50]}...")

        ttk.Button(action_frame, text="✓ Выбрать и закрыть", command=add_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="➕ В очередь", command=add_selected_to_queue).pack(side=tk.LEFT, padx=5)

        # Двойной клик
        def on_double_click(event):
            add_selected()

        tree.bind('<Double-1>', on_double_click)

    def _setup_drag_drop(self):
        """Настраивает Drag & Drop"""
        if not HAS_DND:
            return

        try:
            # Регистрируем окно как цель для drop
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind('<<Drop>>', self._on_drop)

            # Также регистрируем для текста
            self.root.bind('<ButtonRelease-1>', self._check_clipboard_url)
        except Exception as e:
            print(f"Ошибка настройки Drag & Drop: {e}")

    def _on_drop(self, event):
        """Обрабатывает перетаскивание файла/ссылки"""
        data = event.data
        self.log_message(f"📎 Drag & Drop: {data[:50]}...")

        # Извлекаем URL если это файл .url или просто текст
        url = self._extract_url_from_drop(data)
        if url:
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, url)
            self.log_message(f"✓ URL извлечен: {url[:50]}...")

    def _extract_url_from_drop(self, data):
        """Извлекает URL из данных drag & drop"""
        # Удаляем фигурные скобки (Windows) и пробелы
        data = data.strip().strip('{}').strip('"').strip("'")

        # Проверяем, является ли это URL
        if 'youtube.com' in data or 'youtu.be' in data:
            return data

        # Пробуем прочитать как файл .url
        if data.endswith('.url'):
            try:
                with open(data, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    # Ищем URL= в файле ярлыка
                    for line in content.split('\n'):
                        if line.startswith('URL='):
                            return line[4:].strip()
            except Exception as e:
                print(f"Ошибка чтения .url файла: {e}")

        return None

    def _check_clipboard_url(self, event=None):
        """Проверяет буфер обмена на наличие YouTube URL"""
        try:
            clipboard = self.root.clipboard_get()
            if 'youtube.com' in clipboard or 'youtu.be' in clipboard:
                # URL в буфере - можно предложить вставить
                pass
        except:
            pass

    def toggle_folder_structure(self):
        """Переключает организацию папок"""
        self.downloader.use_folder_structure = self.folder_structure_var.get()
        status = "включена" if self.downloader.use_folder_structure else "отключена"
        self.log_message(f"📁 Структура папок {status}: Исполнитель/Альбом/Трек.mp3")

    def toggle_volume_normalize(self):
        """Переключает нормализацию громкости"""
        self.downloader.use_volume_normalize = self.volume_normalize_var.get()
        status = "включена" if self.downloader.use_volume_normalize else "отключена"
        self.log_message(f"🔊 Нормализация громкости {status} (стандарт EBU R128)")
        if self.downloader.use_volume_normalize:
            self.log_message("   Параметры: I=-16 LUFS, TP=-1.5 dB, LRA=11 LU")

    def change_language(self, lang):
        """Меняет язык интерфейса"""
        if locale_manager.set_locale(lang):
            self.log_message(f"🌐 Language changed to: {lang.upper()}")

    def _update_ui_language(self):
        """Обновляет тексты UI при смене языка"""
        # Обновляем заголовок окна
        self.root.title(_('app_title'))
        
        # Обновляем метки (если они существуют)
        if hasattr(self, 'url_label'):
            self.url_label.config(text=_('url_label'))
        if hasattr(self, 'search_label'):
            self.search_label.config(text=_('search_label'))
        if hasattr(self, 'quality_label'):
            self.quality_label.config(text=_('quality_label'))
        if hasattr(self, 'folder_label'):
            self.folder_label.config(text=_('folder_label'))
        if hasattr(self, 'progress_label_text'):
            self.progress_label_text.config(text=_('progress_label'))
        if hasattr(self, 'logs_label'):
            self.logs_label.config(text=_('logs_label'))
        if hasattr(self, 'queue_label'):
            # Update queue label while preserving the count
            current_text = self.queue_label.cget('text')
            count = current_text.split()[-1] if current_text else '0'
            self.queue_label.config(text=f"{_('queue_label')} {count}")
        if hasattr(self, 'source_label'):
            self.source_label.config(text=_('source_type'))
        
        # Обновляем кнопки
        if hasattr(self, 'paste_btn'):
            self.paste_btn.config(text=_('paste'))
        if hasattr(self, 'browse_btn'):
            self.browse_btn.config(text=_('browse'))
        if hasattr(self, 'download_btn'):
            self.download_btn.config(text=_('download'))
        if hasattr(self, 'update_btn'):
            self.update_btn.config(text=_('update'))
        if hasattr(self, 'clear_btn'):
            self.clear_btn.config(text=_('clear'))
        if hasattr(self, 'history_btn'):
            self.history_btn.config(text=_('history'))
        if hasattr(self, 'open_folder_btn'):
            self.open_folder_btn.config(text=_('open_folder'))
        if hasattr(self, 'add_queue_btn'):
            self.add_queue_btn.config(text=_('add_to_queue'))
        if hasattr(self, 'start_queue_btn'):
            self.start_queue_btn.config(text=_('start_queue'))
        
        # Обновляем чекбоксы
        if hasattr(self, 'folder_structure_cb'):
            self.folder_structure_cb.config(text=_('folder_structure'))
        if hasattr(self, 'volume_normalize_cb'):
            self.volume_normalize_cb.config(text=_('volume_normalize'))
        
        # Обновляем радио-кнопки
        if hasattr(self, 'radio_youtube'):
            self.radio_youtube.config(text=_('source_youtube'))
        if hasattr(self, 'radio_music'):
            self.radio_music.config(text=_('source_music'))
        if hasattr(self, 'radio_playlist'):
            self.radio_playlist.config(text=_('source_playlist'))


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeMusicDownloaderApp(root)
    root.mainloop()
