from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch

import main
from downloader import parse_link, Cancelled, YouTubeMusicDownloader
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

    def test_playlist(self):
        d = YouTubeMusicDownloader()
        with patch.object(d, 'run') as run:
            run.side_effect = lambda cmd, cb: cb('{"id":"abcdefghijk","duration":null}')
            self.assertEqual(len(d.entries('PL_12', playlist=True)), 1)
            self.assertEqual(run.call_args.args[0][-1], 'https://www.youtube.com/playlist?list=PL_12')


if __name__ == '__main__':
    unittest.main()

