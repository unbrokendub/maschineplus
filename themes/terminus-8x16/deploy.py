"""Install only verified 3.7.3 overrides on the Maschine+ SD card."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time

from build import build
from record import Displays, state

BASE = Path(__file__).resolve().parent
RESOURCES = '/run/media/mmcblk0p1/Native Instruments/Maschine Resources'
HOST = 'root@maschine-plus.local'
INPUTS = json.loads((BASE/'inputs.json').read_text())
KNOWN = json.loads((BASE/'versions.json').read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate_manifest():
    for path in set(INPUTS) | set(KNOWN):
        if not re.fullmatch(r'(Scripts|stylesheets|pictures)/[a-zA-Z0-9._/-]+', path) or '..' in path:
            raise ValueError('Unsafe resource path')
    for hashes in list(KNOWN.values()) + [[v[1]] for v in INPUTS.values()]:
        if not hashes or not all(re.fullmatch('[a-f0-9]{64}', h) for h in hashes):
            raise ValueError('Invalid resource hash')


validate_manifest()


def unpack_inputs(raw, target):
    pos = 0
    for name, (size, digest) in INPUTS.items():
        data = raw[pos:pos+size]
        if sha(data) != digest:
            raise ValueError('The stock Maschine+ 3.7.3 file does not match — '+name)
        pos += size
        path = target/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    if pos != len(raw):
        raise ValueError('Unexpected data after resources')


def assemble(raw):
    with tempfile.TemporaryDirectory() as work:
        unpack_inputs(raw, Path(work))
        data = build(Path(work), KNOWN)
    if data.keys() != KNOWN.keys():
        raise ValueError('Incomplete build')
    for k, v in data.items():
        if sha(v) not in KNOWN[k]:
            raise ValueError('Unrecognized build output — '+k)
    return data


def order():
    return sorted(KNOWN, key=lambda x:x.endswith('/MaschineStudioController.lua'))


def preflight():
    # Run before uploading, then again before moving anything into place.
    lines = ['set -eu', 'test -d Built-in/3.7.3']
    for name, (_, digest) in INPUTS.items():
        lines.append(f'echo "{digest}  Built-in/3.7.3/{name}" | sha256sum -c - >/dev/null')
    dirs = set()
    for name in order():
        target = 'Custom/3.7.3/'+name
        for parent in reversed(Path(target).parents):
            if parent not in dirs:
                lines.append(f'test ! -L "{parent}"')
                dirs.add(parent)
        lines.extend([f'test ! -L "{target}"', f'if test -e "{target}"; then',
                      f'  test -f "{target}"',
                      f'  case "$(sha256sum "{target}" | cut -d " " -f1)" in',
                      '    '+'|'.join(KNOWN[name])+') ;;',
                      f'    *) echo "Conflict. File left unchanged — {target}" >&2; exit 2 ;;',
                      '  esac', 'fi'])
    return '\n'.join(lines)+'\n'


def archive(data):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode='w', format=tarfile.USTAR_FORMAT) as pack:
        for i, name in enumerate(order()):
            member = tarfile.TarInfo(f'new{i}')
            member.size = len(data[name])
            pack.addfile(member, io.BytesIO(data[name]))
    return out.getvalue()


def stage(data, use_tar):
    # Work in an exclusively created directory under the same SD mount.
    if use_tar:
        return 'tar -xf - -C "$work"\n', archive(data)
    lines = []
    for i, name in enumerate(order()):
        lines.append('{')
        for off in range(0,len(data[name]),256):
            block = data[name][off:off+256]
            lines.append("printf '"+''.join('\\%03o'%v for v in block)+"'")
        lines.append(f'}} > "$work/new{i}"')
    return '\n'.join(lines)+'\n', b''


def transaction(data=None, use_tar=True):
    remove = data is None
    paths = list(enumerate(order()))
    if remove:
        paths.reverse()
    script = ['set -eu', 'work=.ud816-stage', 'mkdir "$work" || exit 3',
              'done_ok=no', 'finish() {', '  result=$?', '  trap - EXIT INT TERM HUP',
              '  if test "$done_ok" != yes; then']
    for i, name in reversed(paths):
        target = 'Custom/3.7.3/'+name
        script.append(f'    if test -f "$work/old{i}"; then mv -f "$work/old{i}" "{target}" || exit 4; fi')
        if not remove:
            script.append(f'    if test -f "$work/absent{i}"; then rm -f "{target}" || exit 4; fi')
    script += ['  fi','  rm -f "$work"/new* "$work"/old* "$work"/absent*',
               '  rmdir "$work"', '  exit "$result"', '}',
               'trap finish EXIT', "trap 'exit 1' INT TERM HUP"]
    payload = b''
    if not remove:
        write, payload = stage(data, use_tar)
        script.append(write)
        for i, name in paths:
            digest = sha(data[name])
            if digest not in KNOWN[name]:
                raise ValueError('Unexpected file — '+name)
            script.append(f'echo "{digest}  $work/new{i}" | sha256sum -c - >/dev/null')
    script.append(preflight())
    for i, name in paths:
        target = 'Custom/3.7.3/'+name
        if not remove:
            script.append(f'mkdir -p "{Path(target).parent}"')
        script += [f'if test -f "{target}"; then', f'  mv "{target}" "$work/old{i}"']
        if not remove:
            script += ['else',f'  touch "$work/absent{i}"']
        script.append('fi')
        if not remove:
            script.append(f'mv "$work/new{i}" "{target}"')
    script.append('done_ok=yes')
    return '\n'.join(script)+'\n', payload


def wait_for_idle(call, clock=time):
    deadline = clock.monotonic() + 180
    previous = None
    while True:
        t = call('get_transport')
        pending = []
        if t['recording']:
            pending.append('stop recording')
        elif t['playing']:
            pending.append('press STOP to stop playback')
        if call('get_open_dialog')['open']:
            pending.append('close the open dialog')
        if not pending:
            return
        if pending != previous:
            print('Waiting for Maschine+. Please ' + ' and '.join(pending) + '.')
            previous = pending
        if clock.monotonic() >= deadline:
            raise SystemExit('Timed out waiting for the device. No files written.')
        clock.sleep(2)


class Device:
    def __init__(self, socket):
        self.socket = str(socket)
        self.mcp = Displays()

    def ssh(self, command, data=b''):
        args = ['ssh','-o','ConnectTimeout=8','-o','StrictHostKeyChecking=ask',
                '-o','ControlMaster=auto','-o','ControlPersist=60','-S',self.socket,HOST]
        return subprocess.check_output(args+['cd '+shlex.quote(RESOURCES)+' && '+command],
                                       input=data, timeout=420)

    def close(self):
        if Path(self.socket).is_socket():
            subprocess.run(['ssh','-S',self.socket,'-O','exit',HOST],capture_output=True,timeout=8)

    def call(self, operation):
        reply = self.mcp.call('tools/call',dict(name=operation,arguments={}))
        if reply.get('isError'):
            raise RuntimeError('MCP failed — '+operation)
        for part in reply.get('content', []):
            if part.get('type')=='text':
                if operation=='reload_hardware_scripts':
                    return part.get('text','')
                return json.loads(part['text'])
        raise RuntimeError('MCP returned no data — '+operation)

    def check(self, writing):
        info = self.call('get_app_info')
        if not info.get('native_os') or not re.match(r'^3\.7\.3(?:\s|$)',info['version']):
            raise RuntimeError('This theme requires a standalone Maschine+ running 3.7.3.')
        if self.ssh('hostname').strip()!=b'maschine-plus':
            raise RuntimeError('Unexpected SSH host')
        if writing:
            wait_for_idle(self.call)
            if self.call('get_project')['modified']:
                raise RuntimeError('Save the current project and try again.')
        print('Maschine+ 3.7.3 · MCP and SSH connected')

    def run(self, action):
        self.check(action!='check')
        self.ssh('sh -s',preflight().encode())
        if action=='check':
            print('Stock files and Custom overrides verified. No changes made.')
            return
        data = None
        use_tar = False
        if action=='install':
            print('Building the theme from the exported resources…')
            raw = self.ssh('cd Built-in/3.7.3 && cat '+' '.join(INPUTS))
            data = assemble(raw)
            use_tar = self.ssh('if command -v tar >/dev/null; then echo yes; fi').strip()==b'yes'
        script, payload = transaction(data, use_tar)
        self.check(True)
        print('Updating Custom on the SD card. Wait for the operation to finish.')
        if use_tar:
            # Keep the remote command small. Receive the archive on stdin.
            self.ssh('sh -c '+shlex.quote(script),payload)
        else:
            self.ssh('sh -s',script.encode())
        print('Files updated. Requesting a hardware UI reload…')
        try:
            self.call('reload_hardware_scripts')
        except Exception as exc:
            raise RuntimeError('The SD card was updated, but the UI reload could not be confirmed.') from exc
        print('Terminus installed.' if data else 'Terminus files removed.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['check','install','restore','build'])
    parser.add_argument('--stock',type=Path,help='Local Built-in/3.7.3 directory for offline build')
    args = parser.parse_args()
    if args.action=='build':
        if not args.stock:
            parser.error('build requires --stock')
        raw = b''.join((args.stock/p).read_bytes() for p in INPUTS)
        data = assemble(raw)
        for name, content in data.items():
            dest = state/'release'/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(content)
        print('Files built and verified',len(data))
        return
    if args.stock:
        parser.error('--stock applies only to build')
    with tempfile.TemporaryDirectory(prefix='ud816-',dir='/tmp') as tmp:
        device = Device(Path(tmp)/'link')
        try:
            device.run(args.action)
        finally:
            device.close()


if __name__=='__main__':
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f'SSH or SD card check failed with exit code {e.returncode}. See the message above.')
    except subprocess.TimeoutExpired:
        sys.exit('SSH timed out. Check the SD card before retrying.')
    except (OSError,ValueError,RuntimeError) as e:
        sys.exit(str(e))
