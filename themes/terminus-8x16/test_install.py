"""Simulate SD card transactions and both transfer methods without connecting."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from deploy import INPUTS, KNOWN, unpack_inputs, assemble, transaction, preflight, Device


def test(stock):
    raw = b''.join((stock/n).read_bytes() for n in INPUTS)
    data = assemble(raw)
    try:
        assemble(raw[:-1])
    except ValueError:
        pass
    else:
        raise AssertionError('Changed original accepted')
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        unpack_inputs(raw,root/'Built-in/3.7.3')
        custom=root/'Custom/3.7.3'
        custom.mkdir(parents=True)
        other=custom/'another-mod.lua'
        other.write_bytes(b'preserve me')

        def run(script,payload=b'',ok=True):
            result=sp.run(['sh','-c',script] if payload else ['sh','-s'], cwd=root,
                          input=payload or script.encode(),capture_output=True)
            assert (result.returncode==0)==ok,result.stderr
            assert not (root/'.ud816-stage').exists()
            assert other.read_bytes()==b'preserve me'

        conflict=custom/next(iter(KNOWN))
        conflict.parent.mkdir(parents=True)
        conflict.write_bytes(b'not ours')
        run(preflight(),ok=False)
        run(*transaction(data),ok=False)
        run(*transaction(),ok=False)
        assert conflict.read_bytes()==b'not ours'
        conflict.unlink()
        run(preflight())
        script,payload=transaction(data)
        run(script,payload[:1024],ok=False)
        run(script.replace('mv "$work/new4"','false\nmv "$work/new4"'),payload,ok=False)
        assert not any((custom/n).exists() for n in data)
        run(script,payload)
        run(*transaction(data,False))
        assert all((custom/n).read_bytes()==v for n,v in data.items())
        run(*transaction())
        run(*transaction())
        assert not any((custom/n).exists() for n in data)
        class SD(Device):
            def __init__(self):
                self.reloads=0
            def ssh(self,command,data=b''):
                if command=='hostname':
                    return b'maschine-plus'
                return sp.check_output(['sh','-c',command],input=data,cwd=root)
            def call(self,op):
                if op=='reload_hardware_scripts':
                    self.reloads+=1
                    return 'OK'
                return {'get_app_info':dict(native_os=True,version='3.7.3 (R0)'),
                        'get_transport':dict(recording=False,playing=False),
                        'get_open_dialog':dict(open=False),'get_project':dict(modified=False)}[op]
        simulated=SD()
        simulated.run('check')
        simulated.run('install')
        assert all((custom/n).read_bytes()==v for n,v in data.items())
        simulated.run('restore')
        assert simulated.reloads==2 and not any((custom/n).exists() for n in data)
        print('Verified install, update, conflict, damaged input, interrupted transfer, rollback and restore')

    class Fake(Device):
        def __init__(self):pass
        def ssh(self,cmd):return b'maschine-plus'
        def call(self,op):
            return {'get_app_info':dict(native_os=True,version='3.7.3 (R0)'),
                    'get_transport':dict(recording=False,playing=False),
                    'get_open_dialog':dict(open=False),'get_project':dict(modified=True)}[op]
    try:
        Fake().run('install')
    except RuntimeError as err:
        assert 'Save the current project' in str(err)
    else:
        raise AssertionError('Unsaved project accepted')
    print('Verified unsaved project guard')


if __name__=='__main__':
    test(Path(sys.argv[1]))
