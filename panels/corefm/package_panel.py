"""Assemble a panel kit from named files only. Never copy device exports."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]


def pack(component, name, filename, files, artwork, extras):
    folder = 'panels/' + component + '/'
    here = ROOT / folder
    state = here / 'state'
    prefix = filename.rsplit('-', 1)[0] + '/'
    dest = state / (filename + '.zip')
    script = 'install.py' if component == 'corefm' else 'device.py'
    with ZipFile(dest, 'w', compression=ZIP_DEFLATED, compresslevel=9) as z:
        def add(src, key):
            if not src.is_file() or src.is_symlink() or src.name.startswith('.'):
                raise ValueError(f'Unexpected package input {src}')
            z.write(src, prefix + key)

        for key in files:
            add(here / key, folder + key)
        for key in ('src/OFL.txt', 'src/ter-u16n.bdf', 'atlas.py', 'words.py',
                    'build.py', 'deploy.py', 'record.py', 'inputs.json', 'versions.json'):
            path = 'themes/terminus-8x16/' + key
            add(ROOT / path, path)
        hashes = {}
        for key in artwork:
            path = state / 'assets' / (key + '.png')
            add(path, folder + 'state/assets/' + path.name)
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        z.writestr(prefix + folder + 'state/artwork.json', json.dumps(hashes, indent=2))
        for src, key in extras:
            add(src, key)
        for action in ('install', 'restore'):
            entry = ZipInfo(prefix + action.title() + '-' + name + '.command')
            entry.external_attr = 0o100755 << 16
            z.writestr(entry, f'''#!/bin/zsh
cd "${{0:A:h}}/{folder}" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
python3 -u {script} {action} --no-capture
''')
        z.writestr(prefix + 'START-HERE.txt', (here / 'README.md').read_bytes())
        z.writestr(prefix + 'SHA256SUMS', ''.join(
            hashlib.sha256(z.read(k)).hexdigest() + '  ' + k[len(prefix):] + '\n'
            for k in z.namelist()))
    with tempfile.TemporaryDirectory() as work, ZipFile(dest) as z:
        assert z.testzip() is None
        z.extractall(work)
        root = Path(work) / prefix
        subprocess.run([sys.executable, script, '--help'], cwd=root / folder,
                       check=True, stdout=subprocess.DEVNULL)
        subprocess.run(['shasum', '-a', '256', '-c', 'SHA256SUMS'], cwd=root,
                       check=True, stdout=subprocess.DEVNULL)
        print(dest.name, len(z.namelist()), 'files verified')


if __name__ == '__main__':
    from assemble import FILES, STATE
    pack('corefm', 'CoreFM', 'CoreFM-Panel-MaschinePlus-0.1.0',
         ('README.md', 'preview.png', 'DEVELOPING.md', 'assemble.py', 'install.py', 'corefm.lua',
          'raster.js', 'ui.js', 'test.lua', 'test_install.py', 'package_panel.py'),
         FILES, [(STATE / 'CoreFM-All.png', 'CoreFM-All.png')])
