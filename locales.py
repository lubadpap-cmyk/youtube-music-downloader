"""
System for localization / Локализация приложения
"""

# English translations
EN = {
    # Window title
    'app_title': '🎵 YouTube Music Downloader',
    
    # Labels
    'url_label': 'YouTube URL:',
    'search_label': '🔍 Or enter song name:',
    'source_type': 'Link type:',
    'quality_label': 'Audio quality (kbps):',
    'folder_label': 'Save folder:',
    'progress_label': 'Progress:',
    'logs_label': 'Logs:',
    'queue_label': 'Queue:',
    
    # Buttons
    'paste': '📋 Paste',
    'add_to_queue': '➕ To Queue',
    'start_queue': '▶️ Queue',
    'search': '🔍 Search',
    'browse': 'Browse',
    'download': '📥 Download',
    'open_folder': '📁 Folder',
    'update': '🔄 Update',
    'clear': '🗑️ Clear',
    'history': '📜 History',
    
    # Settings
    'folder_structure': '📁 Structure: Artist/Album',
    'volume_normalize': '🔊 Volume Normalization (EBU R128)',
    'dnd_enabled': '📎 Drag & Drop enabled',
    
    # Source types
    'source_youtube': 'Regular YouTube',
    'source_music': 'YouTube Music (may require auth)',
    'source_playlist': '📋 Playlist',
    
    # Messages
    'downloading': 'Downloading',
    'completed': 'completed successfully',
    'error': 'Error',
    'copied': 'copied',
    'pasted': 'pasted',
    'added_to_queue': 'Added to queue',
    'queue_finished': 'Queue finished',
    
    # FFmpeg
    'ffmpeg_found': '✅ FFmpeg ready!',
    'ffmpeg_not_found': '⚠️ FFmpeg not found. Download will be unavailable.',
    'ffmpeg_download_title': '📥 FFmpeg Required',
    'ffmpeg_download_msg': 'FFmpeg (~80 MB) is needed for the app to work.\n\nDownload automatically?',
    
    # History
    'history_title': '📜 Download History',
    'clear_history': '🗑️ Clear History',
    'download_again': '📥 Download Again',
    'history_cleared': '🗑️ History cleared',
    
    # Search
    'search_title': '🔍 Search Results:',
    'search_results_count': 'Found: {count} results',
    'select_and_close': '✓ Select & Close',
    'duration_min': '{min} min',
    
    # Dialogs
    'confirm': 'Confirm',
    'warning': 'Warning',
    'error_occurred': 'An error occurred',
    'url_empty': 'URL cannot be empty',
    'invalid_url': 'Link must be from YouTube',
    'confirm_clear_history': 'Clear entire history?',
    
    # File dialog
    'select_folder': 'Select folder',
}

# Russian translations
RU = {
    # Window title
    'app_title': '🎵 YouTube Music Downloader',
    
    # Labels
    'url_label': 'Ссылка YouTube:',
    'search_label': '🔍 Или введите название песни:',
    'source_type': 'Тип ссылки:',
    'quality_label': 'Качество аудио (kbps):',
    'folder_label': 'Папка сохранения:',
    'progress_label': 'Прогресс:',
    'logs_label': 'Логи:',
    'queue_label': 'Очередь:',
    
    # Buttons
    'paste': '📋 Вставить',
    'add_to_queue': '➕ В очередь',
    'start_queue': '▶️ Очередь',
    'search': '🔍 Искать',
    'browse': 'Обзор',
    'download': '📥 Скачать',
    'open_folder': '📁 Папка',
    'update': '🔄 Обновить',
    'clear': '🗑️ Очистить',
    'history': '📜 История',
    
    # Settings
    'folder_structure': '📁 Структура: Исполнитель/Альбом',
    'volume_normalize': '🔊 Нормализация громкости (EBU R128)',
    'dnd_enabled': '📎 Drag & Drop включен',
    
    # Source types
    'source_youtube': 'Обычный YouTube',
    'source_music': 'YouTube Music (может требовать авторизацию)',
    'source_playlist': '📋 Плейлист',
    
    # Messages
    'downloading': 'Скачивается',
    'completed': 'успешно скачана',
    'error': 'Ошибка',
    'copied': 'скопирована',
    'pasted': 'вставлена',
    'added_to_queue': 'Добавлено в очередь',
    'queue_finished': 'Очередь завершена',
    
    # FFmpeg
    'ffmpeg_found': '✅ FFmpeg готов к работе!',
    'ffmpeg_not_found': '⚠️ FFmpeg не найден. Скачивание будет недоступно.',
    'ffmpeg_download_title': '📥 Требуется FFmpeg',
    'ffmpeg_download_msg': 'Для работы программы нужен FFmpeg (~80 MB).\n\nСкачать автоматически?',
    
    # History
    'history_title': '📜 История скачиваний',
    'clear_history': '🗑️ Очистить историю',
    'download_again': '📥 Скачать снова',
    'history_cleared': '🗑️ История очищена',
    
    # Search
    'search_title': '🔍 Результаты поиска:',
    'search_results_count': 'Найдено: {count} результатов',
    'select_and_close': '✓ Выбрать и закрыть',
    'duration_min': '{min} мин',
    
    # Dialogs
    'confirm': 'Подтверждение',
    'warning': 'Предупреждение',
    'error_occurred': 'Произошла ошибка',
    'url_empty': 'URL не может быть пустым',
    'invalid_url': 'Ссылка должна быть с YouTube',
    'confirm_clear_history': 'Очистить всю историю?',
    
    # File dialog
    'select_folder': 'Выберите папку',
}

# All locales
LOCALES = {
    'en': EN,
    'ru': RU,
}

# Default locale
DEFAULT_LOCALE = 'ru'


def get_text(key, locale=None, **kwargs):
    """
    Get localized text
    
    Usage:
        get_text('download')  # Returns 'Скачать' or 'Download'
        get_text('duration_min', min=5)  # Returns '5 мин' or '5 min'
    """
    if locale is None:
        locale = DEFAULT_LOCALE
    
    # Get translation or return key if not found
    locale_dict = LOCALES.get(locale, LOCALES[DEFAULT_LOCALE])
    text = locale_dict.get(key, key)
    
    # Format with kwargs if provided
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, ValueError):
            pass  # Return text without formatting if keys missing
    
    return text


class LocaleManager:
    """Manages application locale"""
    
    def __init__(self, default_locale='ru'):
        self.current_locale = default_locale
        self._callbacks = []  # UI update callbacks
    
    def set_locale(self, locale):
        """Change locale and notify all UI components"""
        if locale in LOCALES:
            self.current_locale = locale
            # Notify all registered UI components
            for callback in self._callbacks:
                callback()
            return True
        return False
    
    def get_locale(self):
        """Get current locale code"""
        return self.current_locale
    
    def get_text(self, key, **kwargs):
        """Get text for current locale"""
        return get_text(key, self.current_locale, **kwargs)
    
    def register_callback(self, callback):
        """Register UI update callback"""
        if callback not in self._callbacks:
            self._callbacks.append(callback)
    
    def unregister_callback(self, callback):
        """Unregister UI update callback"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)
    
    def get_available_locales(self):
        """Get list of available locales"""
        return list(LOCALES.keys())


# Global locale manager instance
locale_manager = LocaleManager(DEFAULT_LOCALE)


# Shortcuts for convenience
def _(key, **kwargs):
    """Shorthand for locale_manager.get_text()"""
    return locale_manager.get_text(key, **kwargs)
