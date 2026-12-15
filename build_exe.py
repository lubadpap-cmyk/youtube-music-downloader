"""Build the Windows app. Verified tools are optional for an offline first run."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from ffmpeg_manager import FFmpegManager, FF


def main():
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed',
                    '--name', 'YouTubeMusicDownloader', '--collect-all', 'tkinterdnd2',
                    '--noconfirm', '--clean', '--noupx', 'main.py'], check=True)
    target = Path('dist')
    shutil.copyfile('README.txt', target / 'README_INSTALL.txt')
    tools = FFmpegManager()
    if tools.folder.is_dir():
        tools.check()
        dest = target / 'tools'
        dest.mkdir(exist_ok=True)
        for name in [*FF, tools.engine.name]:
            shutil.copyfile(tools.folder / name, dest / name)
        (dest / 'version.json').write_text(tools.record.read_text('utf8') if tools.record.exists()
                                           else json.dumps(tools.version()), 'utf8')
        FFmpegManager(dest).check()


if __name__ == '__main__':
    main()

