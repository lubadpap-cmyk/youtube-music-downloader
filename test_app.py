from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch

import main
from downloader import parse_link, Cancelled, YouTubeMusicDownloader, transfer_stats, read
from ffmpeg_manager import verify, FFmpegManager


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_links(self):
        self.assertEqual(parse_link('https://music.youtube.com/watch?v=abcdefghijk&list=PL_12'), ('abcdefghijk', 'PL_12'))
        self.assertEqual(parse_link('https://www.youtube.com/playlist?list=PL_12'), ('', 'PL_12'))
        self.assertEqual(parse_link('https://youtu.be/abcdefghijk?t=5'), ('abcdefghijk', ''))
        self.assertFalse(main.drop_url('https://youtube.com.example.org/watch?v=abcdefghijk'))
        self.assertEqual(main.duration(None), '—')

    def test_reject_wrong_digest(self):
        file = self.folder / 'file'
        file.write_bytes(b'wrong')
        with self.assertRaises(ValueError):
            verify(file, '0'*64)

    def test_install_and_repair(self):
        tools = FFmpegManager(self.folder)
        def local(url, dest, digest, report):
            source = Path('build/check' if dest.suffix == '.zip' else 'tools') / dest.name
            import shutil
            shutil.copyfile(source, dest)
            verify(dest, digest)
        if not Path('build/check/ffmpeg.zip').exists():
            self.skipTest('requires local test archive')
        with patch('ffmpeg_manager.download', local):
            tools.install(print)
            tools.engine.write_bytes(b'bad')
            with self.assertRaises(ValueError):
                tools.check()
            tools.install(print)
            tools.check()

    def test_cancel_process(self):
        d = YouTubeMusicDownloader()
        seen = []
        def run():
            try:
                d.run(['--version'], print)
            except Cancelled:
                seen.append(True)
        worker = threading.Thread(target=run)
        worker.start()
        limit = time.monotonic()+10
        while not d.job.handle and worker.is_alive() and time.monotonic()<limit:
            time.sleep(.005)
        d.cancel()
        worker.join(10)
        self.assertEqual(seen, [True])

    def test_window(self):
        r = main.create_root()
        r.withdraw()
        self.addCleanup(r.destroy)
        a = main.YouTubeMusicDownloaderApp(r, self.folder)
        self.assertFalse(a.logs)
        self.assertTrue(r.TkdndVersion)
        self.assertTrue(a.url_entry.dnd_bind('<<Drop>>'))
        link = 'https://youtu.be/abcdefghijk'
        shortcut = self.folder / 'a b.url'
        shortcut.write_text('[InternetShortcut]\nURL='+link, 'utf-16')
        self.assertEqual(a.drop(SimpleNamespace(data='{'+str(shortcut)+'}')), 'copy')
        self.assertEqual(a.url.get(), link)
        for key, value in [('lang','en'), ('mode',1), ('quality','320'), ('normalize',True),
                           ('sort',False), ('folder',str(self.folder))]:
            a.var[key].set(value)
        a.build()
        self.assertEqual(a.config(), main.settings(self.folder))
        a.submit(False)
        self.assertIn('music.youtube.com', a.jobs[0]['url'])
        a.url.set('https://youtu.be/12345678901')
        a.submit(False)
        a.tables[0].selection_set('1')
        a.edit_queue(-1)
        self.assertIn('12345678901', a.jobs[0]['url'])
        a.edit_queue(0)
        self.assertEqual(len(a.jobs), 1)
        a.ready = True
        a.launch = lambda key, work, done, **kw: kw['failed'](Cancelled())
        a.start_queue()
        self.assertEqual(len(a.jobs), 1)
        self.assertEqual(a.status.get(), 'Cancelled')

    def test_clean_names_and_database(self):
        import json
        from downloader import library_ids
        library = self.folder / 'Music'
        data = self.folder / 'local'
        d = YouTubeMusicDownloader(data=data)
        settings = dict(folder=str(library), sort=False, normalize=False)
        work_dirs = []

        def produce(args, receive):
            work = Path(args[args.index('-P') + 1])
            work_dirs.append(work)
            self.assertFalse(work.is_relative_to(library))
            self.assertNotIn('%(id)', args[args.index('-o') + 1])
            path = work / 'Кино - Хочу перемен.mp3'
            path.write_bytes(b'audio')
            receive(json.dumps(dict(filepath=str(path))))

        with patch.object(d, 'run', produce):
            for video in ('abcdefghijk', '12345678901'):
                d.download_music(dict(url='https://youtu.be/' + video, quality='192'),
                                 settings, lambda *_: None)
        self.assertTrue(all(not w.exists() for w in work_dirs))
        self.assertEqual(sorted(p.name for p in library.iterdir()),
                         ['Кино - Хочу перемен (2).mp3', 'Кино - Хочу перемен.mp3'])
        self.assertTrue((data / 'library.sqlite3').is_file())
        indexed = library_ids(library, d.stop, data)
        self.assertEqual(indexed['abcdefghijk'].name, 'Кино - Хочу перемен.mp3')
        indexed['abcdefghijk'].rename(library / 'renamed.mp3')
        indexed['12345678901'].unlink()
        self.assertEqual(library_ids(library, d.stop, data), {'abcdefghijk': library / 'renamed.mp3'})

    def test_speed(self):
        self.assertEqual(transfer_stats('P 50.0%|1048576.0|65'), (45, 1048576, 65))
        self.assertEqual(transfer_stats('PNA|NA|NA'), (0, None, None))

    def test_queue_and_theme(self):
        root = main.create_root()
        root.withdraw()
        self.addCleanup(root.destroy)
        app = main.YouTubeMusicDownloaderApp(root, self.folder)
        app.var['dark'].set(True)
        app.theme()
        app.var['quality'].set('256')
        app.enqueue([dict(url='https://youtu.be/abcdefghijk'),
                     dict(url='https://music.youtube.com/watch?v=abcdefghijk')])
        self.assertEqual(len(app.jobs), 1)
        app.frame.destroy()
        restored = main.YouTubeMusicDownloaderApp(root, self.folder)
        self.assertEqual(restored.style.theme_use(), 'night')
        self.assertEqual(restored.jobs, app.jobs)
        self.assertEqual(restored.jobs[0]['quality'], '256')
        restored.var['dark'].set(False)
        restored.theme()
        restored.ready = True
        restored.var['folder'].set(str(self.folder))
        path = self.folder / 'song [abcdefghijk].mp3'
        path.write_bytes(b'test')
        restored.launch = lambda key, work, done, **kw: done(work())
        with patch.object(restored.worker, 'download_music') as fetch:
            restored.start_queue()
            fetch.assert_not_called()
            self.assertEqual(read(self.folder/'queue.json', ['missing']), [])
            path.unlink()
            fetch.return_value = dict(url=app.jobs[0]['url'], path=str(path), success=True)
            restored.enqueue(app.jobs, now=True)
            fetch.assert_called_once()

    def test_preview_cancel(self):
        d = YouTubeMusicDownloader()
        import wave
        def fake_run(args, callback):
            dest = Path(args[args.index('-P')+1]) / 'preview.wav'
            with wave.open(str(dest), 'wb') as file:
                file.setparams((1,2,8000,0,'NONE','NONE'))
                file.writeframes(bytes(16000))
        with patch.object(d, 'run', fake_run), patch('downloader.winsound.PlaySound') as audio:
            with self.assertRaises(Cancelled):
                d.preview('https://youtu.be/abcdefghijk', d.cancel)
            audio.assert_called_with(None, 0)
            self.assertFalse(Path(audio.call_args_list[0].args[0]).exists())

    def test_playlist(self):
        d = YouTubeMusicDownloader()
        with patch.object(d, 'run') as run:
            run.side_effect = lambda cmd, cb: cb('{"id":"abcdefghijk","duration":null}')
            self.assertEqual(len(d.entries('PL_12', playlist=True)), 1)
            self.assertEqual(run.call_args.args[0][-1], 'https://www.youtube.com/playlist?list=PL_12')


if __name__ == '__main__':
    unittest.main()

