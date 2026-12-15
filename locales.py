"""English labels also serve as stable translation keys."""
RU = {
    'Dark theme': 'Тёмная тема', 'Preview': 'Послушать',
    'Loading preview…': 'Загружаю фрагмент…',
    'Playing preview · up to 30 seconds': 'Воспроизведение · до 30 секунд',
    'Remaining': 'Осталось', 'MiB/s': 'МиБ/с',
    'Already queued': 'Уже в очереди', 'Already saved': 'Уже скачано',
    'Paste': 'Вставить', 'Add to queue': 'В очередь', 'Download': 'Скачать',
    'Start queue': 'Запустить очередь', 'Cancel': 'Отменить', 'Search': 'Поиск',
    'Link': 'Ссылка', 'Playlist': 'Плейлист', 'Folder': 'Папка', 'Browse': 'Выбрать',
    'Open': 'Открыть', 'Artist / album folders': 'Папки по исполнителю и альбому',
    'Normalize volume': 'Выровнять громкость', 'Update yt-dlp': 'Обновить yt-dlp',
    'Queue': 'Очередь', 'Results': 'Результаты', 'History': 'История', 'Log': 'Журнал',
    'Clear': 'Очистить', 'Up': 'Выше', 'Down': 'Ниже', 'Remove': 'Удалить',
    'Use link': 'Выбрать ссылку', 'Title': 'Название', 'Artist': 'Исполнитель',
    'Duration': 'Длительность', 'Date': 'Дата', 'Status': 'Статус',
    'Ready': 'Готово', 'Checking tools…': 'Проверка компонентов…',
    'Install tools': 'Установить компоненты', 'Error': 'Ошибка',
    'Install verified FFmpeg 9.1 and yt-dlp from GitHub? Missing or damaged tools will be replaced.':
    'Установить проверенные FFmpeg 9.1 и yt-dlp с GitHub? Недостающие или повреждённые файлы будут заменены.',
    'Installation required': 'Нужна установка компонентов',
    'Drop a link or .url file': 'Перетащите ссылку или файл .url',
    'Drag and drop unavailable': 'Перетаскивание недоступно',
    'Enter a YouTube link': 'Введите ссылку YouTube',
    'This link includes a playlist. Download or add the entire playlist? Choose No for one track.':
    'В ссылке есть плейлист. Обработать его целиком? Выберите «Нет» для одного трека.',
    'Enter a playlist link': 'Введите ссылку с плейлистом',
    'No results': 'Ничего не найдено', 'Searching…': 'Идёт поиск…',
    'Reading playlist…': 'Получаю плейлист…', 'Tracks': 'Треков',
    'Continue?': 'Продолжить?', 'Downloading': 'Загрузка', 'Converting': 'Обработка',
    'Cancelled': 'Отменено', 'Stopping…': 'Остановка…', 'Saved': 'Сохранено',
    'Failed': 'Ошибок', 'Check for updates and install the latest official yt-dlp release?':
    'Проверить обновления и установить последний официальный релиз yt-dlp?',
    'Updating…': 'Обновление…', 'Installing…': 'Установка…',
    'Stop the current task and exit?': 'Прервать операцию и выйти?',
    'Clear history?': 'Очистить историю?', 'Clear queue?': 'Очистить очередь?',
    'Select a track': 'Выберите трек', 'Enter a search term': 'Введите запрос',
    'Wait for installation or update to finish': 'Дождитесь окончания установки или обновления',
    'No MP3 produced': 'MP3 не создан', 'Current task in progress': 'Дождитесь завершения операции',
    'Settings could not be saved': 'Не удалось сохранить настройки',
    'Unavailable': 'Недоступно', 'Playlists require the Playlist mode or a link with list=':
    'Для плейлиста выберите режим «Плейлист» или ссылку с list=',
}


def translate(language, text):
    return RU.get(text, text) if language == 'ru' else text
