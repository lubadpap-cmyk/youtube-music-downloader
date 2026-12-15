import os
import sys
import tempfile
import queue
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from downloader import DATA, Cancelled, YouTubeMusicDownloader, parse_link, read, save, track, library_ids
from locales import translate

try:
    from tkinterdnd2 import DND_FILES, DND_TEXT, TkinterDnD
except (ImportError, OSError):
    TkinterDnD = None

TITLE = 'YouTube Music Downloader'
MODES = ['YouTube', 'YouTube Music', 'Playlist']
RATES = ['128', '192', '256', '320']
DEFAULTS = dict(lang='ru', mode=0, quality='192', normalize=False, sort=True, dark=False,
                folder=str(Path.home() / 'Music' / 'YouTube-Downloads'))


def duration(seconds):
    if not isinstance(seconds, (int, float)) or seconds < 0:
        return '—'
    mins, secs = divmod(int(seconds), 60)
    return f'{mins}:{secs:02}'


def drop_url(data):
    value = data.strip().strip('{}"').splitlines()[0] if data.strip() else ''
    if value.lower().endswith('.url') and not value.startswith(('\\\\', '//')):
        try:
            with Path(value).open('rb') as f:
                raw = f.read(65536)
            encoding = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
            value = next((s[4:].strip() for s in raw.decode(encoding, 'replace').splitlines()
                          if s.lower().startswith('url=')), '')
        except OSError:
            return ''
    return value if any(parse_link(value)) else ''


def settings(data):
    config = DEFAULTS.copy()
    for key, value in read(data / 'settings.json', {}).items():
        if key in config and type(value) is type(config[key]):
            config[key] = value
    for key, choices in [('lang', ('ru', 'en')), ('mode', range(3)), ('quality', RATES)]:
        if config[key] not in choices:
            config[key] = DEFAULTS[key]
    if not Path(config['folder']).is_absolute():
        config['folder'] = DEFAULTS['folder']
    return config


def queue_rows(rows, seen=None, quality=None):
    seen = set() if seen is None else set(seen)
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('url'), str):
            continue
        video, _ = parse_link(row['url'])
        if not video or video in seen:
            continue
        seen.add(video)
        rate = quality or row.get('quality')
        yield dict(url=track(video, 'music.youtube.com' in row['url']),
                   title=str(row.get('title') or ''), artist=str(row.get('artist') or ''),
                   quality=rate if rate in RATES else '192')


class YouTubeMusicDownloaderApp:
    def __init__(self, root, data=DATA):
        self.root, self.data = root, data
        self.worker = YouTubeMusicDownloader(data=data)
        self.events = queue.Queue()
        self.busy = self.ready = self.closing = False
        self.jobs = list(queue_rows(read(data / 'queue.json', [])))
        self.active = []
        self.direct = []
        self.style = ttk.Style(root)
        self.light_theme = self.style.theme_use()
        self.results = []
        self.history = [x for x in read(data / 'history.json', []) if isinstance(x, dict) and x.get('url')][-50:]
        self.logs = []
        self.var = {}
        for key, value in settings(data).items():
            cls = {bool: tk.BooleanVar, int: tk.IntVar, str: tk.StringVar}[type(value)]
            self.var[key] = cls(root, value=value)
            self.var[key].trace_add('write', self.persist)
        self.url, self.query = tk.StringVar(root), tk.StringVar(root)
        self.percent = tk.IntVar(root)
        self.status = tk.StringVar(root)
        root.title(TITLE)
        root.geometry('950x700')
        root.minsize(820, 600)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.build()
        root.after(60, self.poll)
        root.after(100, self.check)

    def t(self, key):
        return translate(self.var['lang'].get(), key)

    def config(self):
        return {key: var.get() for key, var in self.var.items()}

    def persist(self, *_):
        try:
            save(self.data / 'settings.json', self.config())
        except OSError as exc:
            self.log(f"{self.t('Settings could not be saved')} · {exc}")

    def theme(self):
        dark = self.var['dark'].get()
        style = self.style
        bg, panel, fg, hover, accent = '#171b23', '#252c38', '#f1f4fa', '#39475e', '#3567c5'
        if dark and 'night' not in style.theme_names():
            style.theme_create('night', parent='clam')
        style.theme_use('night' if dark else self.light_theme)
        if dark:
            style.configure('.', background=bg, foreground=fg, fieldbackground=panel,
                            troughcolor=panel, bordercolor=hover, lightcolor=hover,
                            darkcolor=hover, arrowcolor=fg, selectbackground=accent,
                            selectforeground=fg, insertcolor=fg)
            style.map('.', foreground=[('disabled', '#939fb3')])
            for name in ('TButton', 'TNotebook.Tab', 'Treeview.Heading', 'TCombobox'):
                style.configure(name, background=panel, padding=5)
                style.map(name, background=[('selected', accent), ('active', hover), ('!disabled', panel)],
                          foreground=[('disabled', '#939fb3'), ('!disabled', fg)])
            for name in ('TCheckbutton', 'TRadiobutton'):
                style.map(name, background=[('active', hover)], indicatorbackground=[('selected', accent), ('!selected', panel)])
            for name in ('TEntry', 'TCombobox'):
                style.map(name, fieldbackground=[('readonly', panel)], foreground=[('readonly', fg)])
            style.configure('Treeview', background=panel, rowheight=26)
            style.map('Treeview', background=[('selected', accent)], foreground=[('selected', fg)])
            style.configure('Horizontal.TProgressbar', background=accent)
        self.root.configure(background=bg if dark else 'SystemButtonFace')
        self.log_box.configure(background=panel if dark else 'white', foreground=fg if dark else 'black')
        for key, color in [('background', panel if dark else 'white'), ('foreground', fg if dark else 'black')]:
            self.root.option_add('*TCombobox*Listbox.' + key, color)

    def build(self, event=None):
        t = self.t
        old = self.tabs.index('current') if hasattr(self, 'tabs') else 0
        if hasattr(self, 'frame'):
            self.frame.destroy()
        frame = self.frame = ttk.Frame(self.root, padding=14)
        frame.pack(fill='both', expand=True)

        def row(parent=frame):
            f = ttk.Frame(parent)
            f.pack(fill='x', pady=4)
            return f

        def button(parent, key, fn):
            b = ttk.Button(parent, text=t(key), command=fn)
            b.pack(side='left', padx=3)
            return b

        def entry(parent, key, var):
            ttk.Label(parent, text=t(key), width=10).pack(side='left')
            e = ttk.Entry(parent, textvariable=var)
            e.pack(side='left', fill='x', expand=True, padx=3)
            return e

        top = row()
        ttk.Label(top, text=TITLE, font=('Segoe UI', 15, 'bold')).pack(side='left')
        lang = ttk.Combobox(top, values=['ru', 'en'], textvariable=self.var['lang'], state='readonly', width=5)
        lang.pack(side='right', padx=3)
        lang.bind('<<ComboboxSelected>>', self.build)
        self.update_button = button(top, 'Update yt-dlp', self.update)
        ttk.Checkbutton(top, text=t('Dark theme'), variable=self.var['dark'],
                        command=self.theme).pack(side='right', padx=10)
        source = row()
        for i, label in enumerate(MODES):
            ttk.Radiobutton(source, text=t(label), variable=self.var['mode'], value=i).pack(side='left', padx=6)
        link = row()
        self.url_entry = entry(link, 'Link', self.url)
        self.url_entry.bind('<Return>', lambda e: self.submit(True))
        button(link, 'Paste', self.paste)
        self.preview_buttons = [button(link, 'Preview', self.preview)]
        button(link, 'Add to queue', lambda: self.submit(False))
        self.run_button = button(link, 'Download', lambda: self.submit(True))
        try:
            for widget in (self.root, self.url_entry):
                widget.drop_target_register(DND_TEXT, DND_FILES)
                widget.dnd_bind('<<Drop>>', self.drop)
            hint = 'Drop a link or .url file'
        except (AttributeError, tk.TclError, RuntimeError) as exc:
            hint = 'Drag and drop unavailable'
            self.logs.append(str(exc))
        ttk.Label(source, text=t(hint)).pack(side='right')
        search = row()
        entry(search, 'Search', self.query).bind('<Return>', lambda e: self.search())
        self.search_button = button(search, 'Search', self.search)
        options = row()
        ttk.Label(options, text='MP3 · kbps').pack(side='left')
        ttk.Combobox(options, values=RATES, state='readonly', width=5,
                     textvariable=self.var['quality']).pack(side='left', padx=8)
        for key, label in [('sort', 'Artist / album folders'), ('normalize', 'Normalize volume')]:
            ttk.Checkbutton(options, text=t(label), variable=self.var[key]).pack(side='left', padx=8)
        dest = row()
        entry(dest, 'Folder', self.var['folder']).configure(state='readonly')
        button(dest, 'Browse', self.browse)
        button(dest, 'Open', self.open_folder)
        self.tabs = ttk.Notebook(frame)
        self.tabs.pack(fill='both', expand=True, pady=6)
        self.tables = []
        for i, (label, columns) in enumerate([
                ('Queue', ['Title', 'Artist', 'kbps']), ('Results', ['Title', 'Artist', 'Duration']),
                ('History', ['Title', 'Artist', 'Date', 'Status']), ('Log', [])]):
            tab = ttk.Frame(self.tabs, padding=6)
            self.tabs.add(tab, text=t(label))
            bar = row(tab)
            if i == 0:
                self.queue_button = button(bar, 'Start queue', self.start_queue)
                for key, delta in [('Up', -1), ('Down', 1), ('Remove', 0)]:
                    button(bar, key, lambda d=delta: self.edit_queue(d))
            if i in (1, 2):
                button(bar, 'Add to queue', lambda n=i: self.select(n, True))
            if i < 3:
                button(bar, 'Use link', lambda n=i: self.select(n, False))
                self.preview_buttons.append(button(bar, 'Preview', lambda n=i: self.preview(n)))
            if i != 1:
                button(bar, 'Clear', lambda n=i: self.clear(n))
            scroll = ttk.Scrollbar(tab)
            scroll.pack(side='right', fill='y')
            if i == 3:
                widget = self.log_box = tk.Text(tab, height=6, wrap='word', state='disabled')
            else:
                widget = ttk.Treeview(tab, columns=columns, show='headings', height=6)
                for j, col in enumerate(columns):
                    widget.heading(col, text=t(col))
                    widget.column(col, width=[320, 150, 125, 95][j], stretch=j < 2)
                widget.bind('<Double-1>', lambda e, n=i: self.select(n, False))
                self.tables.append(widget)
            widget.pack(fill='both', expand=True)
            widget.configure(yscrollcommand=scroll.set)
            scroll.configure(command=widget.yview)
        self.tabs.select(old)
        bottom = row()
        self.cancel_button = button(bottom, 'Cancel', self.cancel)
        ttk.Progressbar(bottom, variable=self.percent, maximum=100, length=180).pack(side='left', padx=6)
        ttk.Label(bottom, textvariable=self.status).pack(side='left', fill='x', expand=True)
        self.theme()
        self.refresh()
        self.show_logs()
        self.controls()
        if not self.busy:
            self.status.set(t('Ready' if self.ready else 'Checking tools…'))

    def controls(self):
        for b in [self.run_button, self.queue_button, self.search_button, *self.preview_buttons]:
            b.configure(state='normal' if self.ready and not self.busy else 'disabled')
        self.cancel_button.configure(state='normal' if self.busy == 'media' else 'disabled')
        self.update_button.configure(text=self.t('Update yt-dlp' if self.ready else 'Install tools'),
                                     state='disabled' if self.busy else 'normal')

    def save_queue(self):
        try:
            save(self.data / 'queue.json', self.active + self.direct + self.jobs)
        except OSError as exc:
            self.error(exc)

    def refresh(self):
        self.tabs.tab(0, text=f"{self.t('Queue')} ({len(self.jobs)})")
        for n, items in enumerate([self.jobs, self.results, self.history[::-1]]):
            table = self.tables[n]
            table.delete(*table.get_children())
            for i, item in enumerate(items):
                values = [item.get('title') or item['url'], item.get('artist', '')]
                if n == 0:
                    values.append(item['quality'])
                elif n == 1:
                    values.append(duration(item.get('duration')))
                else:
                    values.extend([item.get('date', '')[:16].replace('T', ' '),
                                   self.t('Saved' if item.get('success') else 'Unavailable')])
                table.insert('', 'end', iid=str(i), values=values)

    def show_logs(self):
        self.log_box.configure(state='normal')
        self.log_box.delete('1.0', 'end')
        self.log_box.insert('end', '\n'.join(self.logs))
        self.log_box.see('end')
        self.log_box.configure(state='disabled')

    def log(self, msg):
        self.logs.append(str(msg))
        self.logs = self.logs[-300:]
        self.show_logs()

    def error(self, exc):
        self.status.set(self.t('Error'))
        self.log(exc)
        self.tabs.select(3)

    def paste(self):
        try:
            self.url.set(self.root.clipboard_get().strip())
        except tk.TclError:
            self.status.set(self.t('Enter a YouTube link'))

    def drop(self, event):
        value = drop_url(event.data)
        if value:
            self.url.set(value)
            return 'copy'
        self.status.set(self.t('Enter a YouTube link'))
        return 'refuse_drop'

    def browse(self):
        folder = filedialog.askdirectory(initialdir=self.var['folder'].get())
        if folder:
            self.var['folder'].set(folder)

    def open_folder(self):
        try:
            path = Path(self.var['folder'].get())
            path.mkdir(parents=True, exist_ok=True)
            os.startfile(path)
        except OSError as exc:
            self.error(exc)

    def post(self, fn, *args):
        self.events.put((fn, args))

    def poll(self):
        try:
            while not self.events.empty():
                fn, args = self.events.get_nowait()
                fn(*args)
        except Exception as exc:
            self.error(exc)
        finally:
            if self.closing and not self.busy:
                self.root.destroy()
            else:
                self.root.after(60, self.poll)

    def launch(self, key, work, done, tools=False, failed=None):
        if self.busy or (not tools and not self.ready):
            self.status.set(self.t('Current task in progress' if self.busy else 'Installation required'))
            return
        self.busy = 'tools' if tools else 'media'
        self.worker.stop.clear()
        self.percent.set(0)
        self.status.set(self.t(key))
        self.controls()

        def finish(result, error):
            self.busy = False
            self.controls()
            if error is None:
                done(result)
            elif failed:
                failed(error)
            elif isinstance(error, Cancelled):
                self.status.set(self.t('Cancelled'))
            else:
                self.error(error)

        def run():
            try:
                result = work()
            except Exception as exc:
                self.post(finish, None, exc)
            else:
                self.post(finish, result, None)
        threading.Thread(target=run, daemon=True).start()

    def check(self):
        def offer(exc):
            self.log(exc)
            self.status.set(self.t('Installation required'))
            self.update()
        self.launch('Checking tools…', self.worker.tools.check, self.checked, tools=True, failed=offer)

    def checked(self, _):
        self.ready = True
        self.controls()
        self.status.set(self.t('Ready'))
        self.log('FFmpeg 9.1 · yt-dlp ' + self.worker.tools.version()[0] + ' · SHA-256 ✓')

    def update(self):
        key = ('Check for updates and install the latest official yt-dlp release?' if self.ready else
               'Install verified FFmpeg 9.1 and yt-dlp from GitHub? Missing or damaged tools will be replaced.')
        if not messagebox.askyesno(TITLE, self.t(key)):
            return
        tools = self.worker.tools
        operation = tools.update if self.ready else tools.install

        def work():
            operation(lambda s: self.post(self.status.set, s))
            tools.check()
        self.launch('Updating…' if self.ready else 'Installing…', work, self.checked, tools=True)

    def cancel(self):
        if self.busy == 'media':
            self.status.set(self.t('Stopping…'))
            self.cancel_button.configure(state='disabled')
            self.worker.cancel()

    def close(self):
        if self.busy == 'tools':
            self.status.set(self.t('Wait for installation or update to finish'))
        elif not self.busy:
            self.root.destroy()
        elif messagebox.askyesno(TITLE, self.t('Stop the current task and exit?')):
            self.closing = True
            self.cancel()

    def preview(self, tab=None):
        url = self.url.get().strip()
        if tab is not None:
            selection = self.tables[tab].selection()
            if not selection:
                self.status.set(self.t('Select a track'))
                return
            url = [self.jobs, self.results, self.history[::-1]][tab][int(selection[0])]['url']
        video, _ = parse_link(url)
        if not video:
            self.status.set(self.t('Enter a YouTube link'))
            return
        target = track(video, 'music.youtube.com' in url)
        playing = self.t('Playing preview · up to 30 seconds')
        self.launch('Loading preview…',
                    lambda: self.worker.preview(target, lambda: self.post(self.status.set, playing)),
                    lambda _: self.status.set(self.t('Ready')))

    def search(self):
        query = self.query.get().strip()
        if not query:
            self.status.set(self.t('Enter a search term'))
            return
        music = self.var['mode'].get() == 1

        def show(rows):
            self.results = rows
            self.refresh()
            self.tabs.select(1)
            self.status.set(self.t('Ready' if rows else 'No results'))
        self.launch('Searching…', lambda: self.worker.entries(query, music), show)

    def submit(self, now):
        url = self.url.get().strip()
        video, playlist = parse_link(url)
        mode = self.var['mode'].get()
        if mode == 2 and not playlist:
            self.status.set(self.t('Enter a playlist link'))
            return
        if not video and not playlist:
            self.status.set(self.t('Enter a YouTube link'))
            return
        if video and playlist and mode != 2:
            choice = messagebox.askyesnocancel(TITLE, self.t(
                'This link includes a playlist. Download or add the entire playlist? Choose No for one track.'))
            if choice is None:
                return
            if not choice:
                playlist = ''
        quality = self.var['quality'].get()
        if not playlist:
            self.enqueue([dict(url=track(video, mode == 1))], now, quality)
            return

        def confirm(rows):
            self.status.set(self.t('Ready' if rows else 'No results'))
            if rows and messagebox.askyesno(TITLE, f"{self.t('Tracks')} · {len(rows)}\n{self.t('Continue?')}"):
                self.enqueue(rows, now, quality)
        self.launch('Reading playlist…', lambda: self.worker.entries(playlist, mode == 1, True), confirm)

    def enqueue(self, rows, now=False, quality=None):
        seen = {parse_link(job['url'])[0] for job in self.active + self.direct + self.jobs}
        items = list(queue_rows(rows, seen, quality or self.var['quality'].get()))
        if len(items) < len(rows):
            message = f"{self.t('Already queued')} · {len(rows)-len(items)}"
            self.log(message)
            if not self.busy:
                self.status.set(message)
        if not items:
            return
        if now:
            self.download(items, False)
        else:
            self.jobs.extend(items)
            self.save_queue()
            self.refresh()
            self.tabs.select(0)

    def select(self, n, add):
        selected = sorted(map(int, self.tables[n].selection()))
        if not selected:
            self.status.set(self.t('Select a track'))
            return
        rows = [self.jobs, self.results, self.history[::-1]][n]
        if add:
            items = []
            for i in selected:
                row = rows[i]
                video, _ = parse_link(row['url'])
                if video:
                    items.append(dict(row, url=track(video, 'music.youtube.com' in row['url'])))
            if items:
                self.enqueue(items)
            else:
                self.status.set(self.t('Enter a YouTube link'))
        else:
            self.url.set(rows[selected[0]]['url'])
            self.url_entry.focus_set()

    def edit_queue(self, delta):
        selected = sorted(map(int, self.tables[0].selection()))
        if not selected:
            return
        if delta == 0:
            for i in reversed(selected):
                self.jobs.pop(i)
        else:
            if selected[0] + delta < 0 or selected[-1] + delta >= len(self.jobs):
                return
            for i in (selected if delta < 0 else reversed(selected)):
                self.jobs[i], self.jobs[i+delta] = self.jobs[i+delta], self.jobs[i]
        self.refresh()
        self.save_queue()
        if delta:
            self.tables[0].selection_set([str(i+delta) for i in selected])

    def clear(self, n):
        if n == 3:
            self.logs.clear()
            self.show_logs()
            return
        if messagebox.askyesno(TITLE, self.t('Clear queue?' if not n else 'Clear history?')):
            if n == 0:
                self.jobs.clear()
                self.save_queue()
            else:
                self.history.clear()
                save(self.data / 'history.json', [])
            self.refresh()

    def start_queue(self):
        if self.jobs:
            self.download(self.jobs, True)
        else:
            self.status.set(self.t('Select a track'))

    def download(self, items, queued):
        if self.busy or not self.ready:
            return
        config = self.config()
        completed = errors = skipped = 0
        library = None
        if not queued:
            self.direct = items

        def next_item():
            nonlocal completed, errors
            if not items:
                self.status.set(f"{self.t('Saved')} · {completed-errors-skipped}    "
                                f"{self.t('Already saved')} · {skipped}    {self.t('Failed')} · {errors}")
                if errors:
                    self.tabs.select(3)
                return
            item = items.pop(0)
            self.active = [item]
            self.save_queue()
            if queued:
                self.refresh()
            label = item.get('title') or item['url']

            def progress(value, speed=None, eta=None):
                self.percent.set(value)
                stage = self.t('Converting' if value >= 95 else 'Downloading')
                details = ''
                if speed is not None:
                    details += f' · {speed/1048576:.2f} {self.t("MiB/s")}'
                if eta is not None:
                    details += f' · {self.t("Remaining")} {duration(eta)}'
                self.status.set(f'{completed+1}/{completed+1+len(items)} · {stage} {value}%{details} · {label}')

            def finish(row=None, error=None):
                nonlocal completed, errors, skipped
                self.active = []
                if isinstance(error, Cancelled):
                    self.jobs[:0] = [item, *self.direct]
                    self.direct = []
                    self.save_queue()
                    self.refresh()
                    self.percent.set(0)
                    self.status.set(self.t('Cancelled'))
                    return
                completed += 1
                duplicate = not error and row.get('skipped')
                if duplicate:
                    skipped += 1
                    self.log(f"{self.t('Already saved')} · {row['path']}")
                    self.percent.set(0)
                elif error:
                    errors += 1
                    self.percent.set(0)
                    self.log(f"{self.t('Error')} · {label}\n{self.t(str(error))}")
                    row = dict(url=item['url'], title=label, success=False, date=datetime.now().isoformat())
                else:
                    self.log(f"{self.t('Saved')} · {row['path']}")
                if not duplicate:
                    self.history = [h for h in self.history if h['url'] != row['url']][-49:] + [row]
                    try:
                        save(self.data / 'history.json', self.history)
                    except OSError as exc:
                        self.error(exc)
                self.save_queue()
                self.refresh()
                if self.worker.stop.is_set():
                    if not queued:
                        self.jobs[:0] = items
                        self.direct = []
                        self.save_queue()
                        self.refresh()
                    self.status.set(self.t('Cancelled'))
                elif not self.closing:
                    next_item()

            def work():
                nonlocal library
                if library is None:
                    library = library_ids(config['folder'], self.worker.stop, self.data)
                video = parse_link(item['url'])[0]
                path = library.get(video)
                if path and path.is_file() and path.stat().st_size:
                    return dict(skipped=True, path=str(path))
                row = self.worker.download_music(item, config, lambda *args: self.post(progress, *args))
                library[video] = Path(row['path'])
                return row
            self.launch('Downloading', work, finish, failed=lambda exc: finish(error=exc))
            if self.busy:
                progress(0)
        next_item()


def create_root():
    if TkinterDnD:
        try:
            return TkinterDnD.Tk()
        except (RuntimeError, tk.TclError):
            if tk._default_root is not None:
                tk._default_root.destroy()
    return tk.Tk()


if __name__ == '__main__':
    root = create_root()
    if '--self-test' in sys.argv:
        root.withdraw()
        with tempfile.TemporaryDirectory() as tmp:
            app = YouTubeMusicDownloaderApp(root, Path(tmp))
            app.worker.tools.check()
            versions = []
            app.worker.run(['--version'], versions.append)
            if app.worker.tools.version()[0] not in versions:
                sys.exit(4)
            if not getattr(root, 'TkdndVersion', None) or app.logs:
                sys.exit(2)
            app.var['lang'].set('en')
            app.build()
            app.url.set('https://youtu.be/abcdefghijk')
            app.submit(False)
            if len(app.jobs) != 1:
                sys.exit(3)
            root.destroy()
        sys.exit(0)
    app = YouTubeMusicDownloaderApp(root)
    root.mainloop()
