"""Install the JC-303 port without replacing other instruments or panels."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time

import panel
from panel import STATE
import install as resources
from install import deploy, capture

# Run the panel transaction in this component's own directory. The command
# runs in a separate process, leaving the CoreFM snapshot and manifest intact.
resources.STATE=STATE
resources.SNAP=STATE/'backup'
resources.build=panel.build
BUNDLE='JC-303.vst3'
SO='Contents/x86_64-linux/JC-303.so'
VST=STATE/BUNDLE/SO
OWNER=STATE/'instrument.json'


def inspect(d):
    return d.ssh('sh -s',f'''set -eu
test ! -L ../VST
test -d ../VST
cd ../VST
test ! -L "{BUNDLE}"
if test -e "{BUNDLE}"; then
    test ! -L "{BUNDLE}/Contents"
    test ! -L "{BUNDLE}/Contents/x86_64-linux"
    test ! -L "{BUNDLE}/{SO}"
    test -f "{BUNDLE}/{SO}"
    sha256sum "{BUNDLE}/{SO}" | cut -d ' ' -f1
fi
'''.encode()).decode().strip()


def remember(digest,previous=''):
    tmp=OWNER.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(sha256=digest,previous=previous)))
    tmp.replace(OWNER)


def instrument(d,action):
    digest=inspect(d)
    owned=json.loads(OWNER.read_text()) if OWNER.exists() else {}
    prior=owned.get('sha256','')
    if digest and digest==owned.get('previous'):
        prior=digest
    if action=='restore':
        if not prior:
            print('No JC-303 instrument installed by this launcher.')
            return
        if digest and digest!=prior:
            raise RuntimeError('Another JC-303 version is present. It was left unchanged.')
        if digest:
            d.ssh('sh -s',f'''set -eu
cd ../VST
echo "{digest}  {BUNDLE}/{SO}" | sha256sum -c - >/dev/null
rm "{BUNDLE}/{SO}"
rmdir "{BUNDLE}/Contents/x86_64-linux" "{BUNDLE}/Contents" "{BUNDLE}" 2>/dev/null || true
'''.encode())
        OWNER.unlink()
        return
    binary=VST.read_bytes()
    if not binary.startswith(b'\x7fELF\x02\x01') or binary[18:20]!=b'>\0':
        raise ValueError('Expected the x86-64 Linux plug-in.')
    expected=deploy.sha(binary)
    if digest==expected:
        print('JC-303 VST3 already verified.')
        return
    if digest and prior!=digest:
        raise RuntimeError('An existing JC-303 instrument differs. No VST was overwritten.')
    if digest:
        # Keep the old binary on the Mac and recheck the SD copy just before
        # renaming the new file. Never truncate a mapped shared object.
        old=d.ssh(f'cat "../VST/{BUNDLE}/{SO}"')
        if deploy.sha(old)!=digest:
            raise RuntimeError('The VST changed while reading it.')
        (OWNER.parent/f'JC-303-{digest}.so').write_bytes(old)
        commit=f'''test ! -L "{BUNDLE}/{SO}"
echo "{digest}  {BUNDLE}/{SO}" | sha256sum -c - >/dev/null
mv -f "$stage/{SO}" "{BUNDLE}/{SO}"
rmdir "$stage/Contents/x86_64-linux" "$stage/Contents" "$stage"'''
    else:
        commit=f'''test ! -e "{BUNDLE}"
test ! -L "{BUNDLE}"
mv "$stage" "{BUNDLE}"'''
    script=f'''set -eu
cd ../VST
stage=.jc303-stage
mkdir "$stage"
trap 'rm -f "$stage/{SO}"; rmdir "$stage/Contents/x86_64-linux" "$stage/Contents" "$stage" 2>/dev/null || true' EXIT
mkdir -p "$stage/Contents/x86_64-linux"
cat > "$stage/{SO}"
echo "{expected}  $stage/{SO}" | sha256sum -c - >/dev/null
{commit}
trap - EXIT
'''
    if digest:
        remember(expected,digest)
    d.ssh('sh -c '+shlex.quote(script),binary)
    if inspect(d)!=expected:
        raise RuntimeError('JC-303 verification failed.')
    remember(expected)
    print('JC-303 VST3 installed and verified.')


def transfer(d,action,folder):
    d.check(True)
    if action=='install':
        # Confirm compatibility and parse the combined Lua before copying a binary.
        _,known,target=resources.plan(d,action,folder)
        unchanged=known and known==resources.digests(target)
        if unchanged:
            resources.verify(d,target)
        instrument(d,action)
        (folder/'vst-ok.txt').write_text('verified\n')
        if unchanged:
            print('Panel files verified and unchanged. Skipping UI reload.')
        else:
            resources.transfer(d,action,folder)
    else:
        if (resources.SNAP/'installed.json').exists():
            resources.transfer(d,action,folder)
        instrument(d,action)
    (folder/'verified.txt').write_text(action+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['install','restore'])
    parser.add_argument('--no-capture',action='store_true',help='Skip local display capture.')
    args=parser.parse_args()
    action=args.action
    folder=STATE/time.strftime('%Y%m%d-%H%M%S')
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='m-jc-',dir='/tmp') as tmp:
        d=None
        try:
            d=deploy.Device(Path(tmp)/'link')
            transfer(d,action,folder)
            print('Run Settings > System > Advanced > Custom VSTs > RESCAN.')
            if action=='install':
                print('Choose Instrument > VST3 > JC-303 > JC-303. Press PLUG-IN > B4 PANEL.')
                print('If the vendor is missing after RESCAN, reload Custom Resources and reopen the plug-in menu.')
                # The SSH master expires after 60s. Capture only needs MCP.
                d.close()
                d=None
                if not args.no_capture:
                    capture(duration=150,folder=folder)
        except Exception as exc:
            detail=(f'Device check or transfer failed (exit {exc.returncode}). See above.'
                    if isinstance(exc,subprocess.CalledProcessError) else str(exc))
            (folder/'problem.txt').write_text(detail)
            sys.exit('Stopped. '+detail)
        finally:
            if d:d.close()


if __name__=='__main__':
    main()
