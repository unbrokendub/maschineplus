"""Exercise both installs and a byte-exact rollback on a private SD fixture."""
import tempfile
import subprocess
from pathlib import Path
import device
from panel import HERE, STATE, MIRROR, SHARED, CONTROL, LUA, build

class SD:
    def __init__(self,root):
        self.cwd=root/'Maschine Resources'
    def ssh(self,cmd,data=b''):
        return subprocess.check_output(cmd,cwd=self.cwd,shell=True,input=data)
    def check(self,writing):
        assert writing
    def call(self,op):
        assert op=='reload_hardware_scripts'

source=HERE.parent/'corefm/state/overlay'
if not (source/LUA).exists():
    source=MIRROR
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    device.OWNER=root/'owner.json'
    device.resources.SNAP=root/'backup'
    d=SD(root)
    (root/'VST').mkdir()
    (d.cwd/'Built-in/3.7.3').mkdir(parents=True)
    custom=d.cwd/device.resources.ROOT
    base,target=build(source)
    for k,data in base.items():
        dest=custom/k
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    other=root/'VST'/device.BUNDLE/device.SO
    other.parent.mkdir(parents=True,exist_ok=True)
    other.write_bytes(b'other version')
    try:
        device.instrument(d,'install')
    except RuntimeError as err:
        assert 'overwritten' in str(err)
    else:
        raise AssertionError('Conflict missed')
    assert other.read_bytes()==b'other version'
    other.unlink()
    for p in (other.parent,other.parent.parent,other.parent.parent.parent):p.rmdir()
    current=device.VST
    device.VST=root/'previous.so'
    device.VST.write_bytes(current.read_bytes()+b'fixture')
    for i,action in enumerate(('install','install','install','restore')):
        if i==1:
            previous=other.read_bytes()
            device.VST=current
        folder=root/str(i)
        folder.mkdir()
        device.transfer(d,action,folder)
        expected=base if action=='restore' else target
        assert {k:(custom/k).read_bytes() for k in expected}==expected
        if action=='install':
            assert other.read_bytes()==device.VST.read_bytes()
            if i==1:
                assert (root/f'JC-303-{device.deploy.sha(previous)}.so').read_bytes()==previous
        else:
            assert not other.exists()
            assert not any((custom/k).exists() for k in target.keys()-base.keys())
    print('SD install, upgrade, repeat, existing VST protection and restore passed.')
