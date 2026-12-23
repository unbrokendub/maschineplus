"""Install the panel only. Merge with the current panel framework on the SD card."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time

from assemble import HERE, STATE, SHARED, build
sys.path.insert(0,str(HERE.parents[1]/'themes/terminus-8x16'))
import deploy
from record import capture

SNAP = STATE/'backup'
ROOT = 'Custom/3.7.3/'


def digests(data):
    return {k:deploy.sha(v) for k,v in data.items()}


def load_saved():
    manifest = json.loads((SNAP/'installed.json').read_text())
    base = {k:(SNAP/k).read_bytes() for k in SHARED}
    if digests(base) != manifest['original']:
        raise RuntimeError('The local backup changed. No files written.')
    return base,manifest['installed']


def read_device(d,folder):
    """Snapshot only the four files we edit, before deriving any new content."""
    for k in SHARED:
        path=Path(ROOT)/k
        checks=''.join(f'test ! -L "{p}"\n' for p in (path,*path.parents))
        script=f'set -eu\n{checks}test -f "{path}"\ncat "{path}"\n'
        try:
            data=d.ssh('sh -s',script.encode())
        except subprocess.CalledProcessError as e:
            raise RuntimeError('Cannot read panel resource '+k) from e
        if not data or len(data)>4*1024*1024 or b'\0' in data:
            raise ValueError('Invalid panel source '+k)
        dest=folder/k
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)


def plan(d,action,folder):
    if (SNAP/'installed.json').is_file():
        base,known = load_saved()
        if action=='restore':
            return base,known,base
        source=SNAP
    else:
        if action=='restore':
            raise RuntimeError('No previous installation found.')
        source=folder/'source'
        print('Reading current panel resources from the SD card.')
        read_device(d,source)
        known={}
    base,target=build(source)
    if known and known.keys() != target.keys():
        raise RuntimeError('The file list changed. Restore the previous version first.')
    manifest = STATE/'artwork.json'
    artwork = json.loads(manifest.read_text()) if manifest.exists() else None
    for k,v in target.items():
        if k not in SHARED:
            expected = (artwork.get(Path(k).name) if artwork is not None
                        else deploy.sha((STATE/'overlay'/k).read_bytes()))
            if deploy.sha(v) != expected:
                raise RuntimeError('Artwork changed. Rebuild and test first.')
            continue
        dest=folder/'merged'/k
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(v)
        if k.endswith('.lua'):
            parsed = subprocess.run(['luac','-p',str(dest)],capture_output=True)
            if parsed.returncode:
                raise ValueError('Lua validation failed for '+k+'\n'+parsed.stderr.decode(errors='replace')[:400])
    return base,known,target


def configure(base,known,target):
    deploy.INPUTS = {}
    deploy.KNOWN = {}
    for group in (digests(base),known,digests(target)):
        for path,digest in group.items():
            deploy.KNOWN.setdefault(path,[]).append(digest)
    deploy.validate_manifest()


def put(d,data,tar,guard=""):
    script,payload = deploy.transaction(data,tar)
    if guard:
        # Revalidate the exact source after staging, immediately before the first move.
        preflight=deploy.preflight()
        if script.count(preflight)!=1:
            raise RuntimeError('Unexpected installer transaction layout.')
        script=script.replace(preflight,preflight+guard)
    if tar and data:
        d.ssh('sh -c '+shlex.quote(script),payload)
    else:
        d.ssh('sh -s',script.encode())


def hash_checks(data):
    return 'set -eu\n'+''.join(f'echo "{v}  {ROOT}{k}" | sha256sum -c - >/dev/null\n'
                                 for k,v in digests(data).items())


def verify(d,data):
    d.ssh('sh -s',hash_checks(data).encode())


def transfer(d,action,folder=None):
    d.check(True)
    base,known,target = plan(d,action,folder or SNAP.parent/'inspection')
    configure(base,known,target)
    checks = deploy.preflight()
    for k in SHARED:
        checks += f'test -f "{ROOT}{k}" || {{ echo "Missing panel framework: {k}" >&2; exit 1; }}\n'
    guard=''
    if not known:
        guard=hash_checks(base)
        # Never claim ownership of a pre-existing, independent installation.
        for k in target.keys()-base.keys():
            guard += f'test ! -e "{ROOT}{k}" || {{ echo "Existing CoreFM art: {k}" >&2; exit 1; }}\n'
    d.ssh('sh -s',(checks+guard).encode())
    if not known:
        for k,v in base.items():
            dest=SNAP/k
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(v)
    tar = d.ssh('if command -v tar >/dev/null; then echo yes; fi').strip()==b'yes'
    d.check(True)
    if action=='install':
        # Keep recovery metadata even if the SSH session drops during a write.
        tmp=SNAP/'pending.json'
        tmp.write_text(json.dumps(dict(original=digests(base),installed=digests(target)),indent=2))
        tmp.replace(SNAP/'installed.json')
    print('Updating SD display resources. Leave Maschine+ connected.')
    if action=='restore':
        deploy.KNOWN={k:deploy.KNOWN[k] for k in SHARED}
    put(d,target,tar,guard)
    verify(d,target)
    if action=='restore':
        deploy.KNOWN={k:[v] for k,v in known.items() if k not in SHARED}
        put(d,None,False)
        d.ssh('sh -s',('set -eu\n'+''.join(f'test ! -e "{ROOT}{k}"\n' for k in deploy.KNOWN)).encode())
        (SNAP/'installed.json').unlink()
    print('Verified. Reloading the interface.')
    try:
        d.call('reload_hardware_scripts')
    except Exception as exc:
        raise RuntimeError('Files verified. Reload unconfirmed. Use ADVANCED > Custom Resources > RELOAD.') from exc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['install','restore'])
    parser.add_argument('--no-capture',action='store_true',help='Skip local display capture.')
    args=parser.parse_args()
    folder=STATE/time.strftime('%Y%m%d-%H%M%S')
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='m-cfm-',dir='/tmp') as tmp:
        d=None
        try:
            d=deploy.Device(Path(tmp)/'link')
            transfer(d,args.action,folder)
            (folder/'verified.txt').write_text(args.action+'\n')
            if args.action=='install':
                print('Load CoreFM. Press PLUG-IN > PANEL, then try buttons 2 through 8.')
                if not args.no_capture:
                    d.close()
                    d=None
                    capture(duration=90,folder=folder)
            else:
                print('Previous panel resources restored. The instrument is unchanged.')
        except Exception as exc:
            if isinstance(exc,subprocess.CalledProcessError):
                detail=f'SD check or transfer failed (exit {exc.returncode}). See the message above.'
            else:
                detail=str(exc) if isinstance(exc,(RuntimeError,ValueError,OSError)) else type(exc).__name__
            (folder/'problem.txt').write_text(detail)
            sys.exit('Stopped. '+detail)
        finally:
            if d: d.close()


if __name__=='__main__':
    main()
