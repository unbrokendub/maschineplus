"""Run the actual SD transaction against disposable directories."""
from pathlib import Path
import tempfile
import subprocess
import install
from assemble import build, LUA, CONTROL, HELPER, CSS


class Local:
    def __init__(self, path):
        self.path=path
        self.reloads=0

    def ssh(self,command,data=b''):
        return subprocess.check_output(command,shell=True,cwd=self.path,input=data,stderr=subprocess.PIPE)

    def check(self,writing):
        assert writing

    def call(self,op):
        assert op=='reload_hardware_scripts'
        self.reloads+=1


with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    device=Local(root)
    install.SNAP=root/'local-backup'
    custom=root/install.ROOT
    (root/'Built-in/3.7.3').mkdir(parents=True)
    base,target=build()
    for name,data in base.items():
        dest=custom/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    # Simulate another CreativeCave release with additional instruments and CRLF.
    for name in (LUA,CONTROL,HELPER,CSS):
        path=custom/name
        prefix=b'// extra instrument\n' if name==CSS else b'-- extra instrument\n'
        path.write_bytes(prefix+path.read_bytes())
    original=(custom/CONTROL).read_bytes().replace(b'local InstrumentFolders = {',b'local InstrumentFolders = {example="Example", ')
    (custom/CONTROL).write_bytes(original.replace(b'\n',b'\r\n'))
    base,target=build(custom)
    assert b'example="Example"' in target[CONTROL] and b'\r\n' in target[CONTROL]
    other=custom/'OtherPanel.txt'
    other.write_text('leave me alone')
    for action in ['install','install','restore']:
        (custom/LUA).write_bytes(b'unexpected')
        try:
            install.transfer(device,action)
        except ValueError as e:
            assert device.reloads==0 and 'Cannot merge' in str(e)
            assert not (install.SNAP/'installed.json').exists()
        except subprocess.CalledProcessError as e:
            assert b'Conflict' in e.stderr
            assert (custom/LUA).read_bytes()==b'unexpected'
        else:
            raise AssertionError('Conflicting file was overwritten')
        (custom/LUA).write_bytes((base if device.reloads==0 else target)[LUA])
        install.transfer(device,action)
        expected=base if action=='restore' else target
        for name in target:
            if name in expected:
                assert (custom/name).read_bytes()==expected[name]
            else:
                assert not (custom/name).exists()
        assert other.read_text()=='leave me alone'
    assert device.reloads==3
    assert not (root/'.ud816-stage').exists()
    print('Install, conflict protection, repeat install and byte-exact restore passed.')

# Check the fallback used on devices without tar. It also avoids base64.
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    device=Local(root)
    (root/'Built-in/3.7.3').mkdir(parents=True)
    (root/install.ROOT).mkdir(parents=True)
    install.configure(base,{},target)
    install.put(device,target,False)
    install.verify(device,target)
    print('Shell-only transfer passed.')

# A concurrent change between the read and the actual move must win.
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    device=Local(root)
    custom=root/install.ROOT
    (root/'Built-in/3.7.3').mkdir(parents=True)
    for k,data in base.items():
        dest=custom/k
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    # This is even a valid target hash, so preflight alone would accept it.
    (custom/CONTROL).write_bytes(target[CONTROL])
    try:
        install.put(device,target,True,install.hash_checks(base))
    except subprocess.CalledProcessError:
        assert not (root/'.ud816-stage').exists()
        assert {k for k in target if (custom/k).exists()}==set(base)
        for k,v in base.items():
            assert (custom/k).read_bytes()==(target[k] if k==CONTROL else v)
    else:
        raise AssertionError('The source changed during staging')
    print('Concurrent change preserved.')
    (custom/CONTROL).write_bytes(base[CONTROL]+b'-- >>> COREFM_PAGES_BEGIN >>>\r\n-- custom code\r\n-- <<< COREFM_PAGES_END <<<\r\n')
    try:
        build(custom)
    except ValueError as e:
        assert 'Unrecognized CoreFM' in str(e)
    else:
        raise AssertionError('Unexpected hook accepted')
    print('Unknown button selector rejected.')
