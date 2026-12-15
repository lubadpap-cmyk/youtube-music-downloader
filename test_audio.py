import http.server
import tempfile
import threading
import subprocess
from pathlib import Path
from functools import partial
from unittest.mock import patch
from downloader import YouTubeMusicDownloader


def smoke():
    d = YouTubeMusicDownloader()
    d.tools.check()
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / 'tone.m4a'
        subprocess.run([str(d.tools.ffmpeg), '-loglevel', 'error', '-f', 'lavfi',
                        '-i', 'sine=frequency=440:duration=3', str(source)], check=True)
        handler = partial(http.server.SimpleHTTPRequestHandler, directory=folder)
        with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                item = dict(url=f'http://127.0.0.1:{server.server_port}/tone.m4a', quality='192')
                with patch('downloader.winsound.PlaySound') as sound:
                    d.preview(item['url'], lambda: print('Preview ready'))
                    assert sound.call_count == 2
                    assert not Path(sound.call_args_list[0].args[0]).exists()
                for normalize in (True, False):
                    settings = dict(folder=str(Path(folder)/str(normalize)), sort=normalize, normalize=normalize)
                    row = d.download_music(item, settings, print)
                    print(row)
                    subprocess.run([str(d.tools.folder/'ffprobe.exe'), '-v', 'error',
                                    '-show_entries', 'stream=codec_name,bit_rate', row['path']], check=True)
            finally:
                server.shutdown()


if __name__ == '__main__':
    smoke()
