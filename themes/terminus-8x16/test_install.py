"""Simulate SD card transactions and both transfer methods without connecting."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import struct
import zlib
from build import build
from deploy import sha
from deploy import INPUTS, KNOWN, unpack_inputs, assemble, transaction, preflight, Device, wait_for_idle


def test_idle():
    class Clock:
        now = 0

        def monotonic(self):
            return self.now

        def sleep(self, seconds):
            self.now += seconds

    clock = Clock()
    def state(op):
        if op == 'get_transport':
            return dict(recording=clock.now==0,playing=clock.now<4)
        assert op == 'get_open_dialog'
        return dict(open=clock.now==4)
    wait_for_idle(state,clock)
    assert clock.now==6
    try:
        wait_for_idle(lambda op:dict(recording=False,playing=True,open=True),clock)
    except SystemExit as exc:
        assert 'No files written' in str(exc) and clock.now==186
    else:
        raise AssertionError('The installer continued during playback')
    print('Verified automatic resume after stop, dialog close and safe timeout')


def test_png(stock, data):
    def decoded(png):
        # Both encoders emit exactly one IDAT after the 13-byte IHDR.
        assert png[12:16]==b'IHDR' and png[37:41]==b'IDAT'
        size=struct.unpack_from('>I',png,33)[0]
        return png[:33],zlib.decompress(png[41:41+size]),png[45+size:]

    portable=build(stock, {k:() for k in KNOWN})
    compressed=build(stock)
    count=0
    for name,value in data.items():
        old,new=portable[name],compressed[name]
        assert sha(old) in KNOWN[name]
        if name.endswith('.png'):
            assert decoded(old)==decoded(new)
            assert value==(new if sha(new) in KNOWN[name] else old)
            count+=1
        else:
            assert old==new==value
    assert count==43
    from atlas import pixels
    keys=data["pictures/Maschine/HW/MH1071/UD816/keys.png"]
    head,raw,_=decoded(keys)
    assert struct.unpack_from(">II",head,16)==(18,1900)
    assert len(raw)==1900*73
    for frame in range(95):
        for y in range(20):
            pos=(frame*20+y)*73
            bits=pixels()[frame*16+y-2] if 2<=y<18 else 0
            row=bytes(21)+b"".join(bytes([255 if bits & (128>>x) else 0])*4 for x in range(8))+bytes(20)
            assert raw[pos:pos+73]==row
    print("Verified 95 keyboard frames at 8x16 with exact transparent padding")
    print('Verified compact and portable PNGs, identical pixels and hash selection')


def test(stock):
    test_idle()
    raw = b''.join((stock/n).read_bytes() for n in INPUTS)
    data = assemble(raw)
    test_png(stock,data)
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
