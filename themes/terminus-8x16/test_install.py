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
    from words import strips
    assert count==47+len(list(strips()))
    test_words(data,decoded)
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
    head,raw,_=decoded(data["pictures/Maschine/HW/MH1071/UD816/title.png"])
    assert struct.unpack_from(">II",head,16)==(16,3072)
    for i,mask in enumerate(pixels()):
        row=b'\0'+b''.join(bytes([255 if mask & (128>>x) else 0])*8 for x in range(8))
        assert raw[130*i:130*(i+1)]==row*2
    print("Verified exact 2x title pixels for every frame")
    test_sprites(stock,data)
    print('Verified compact and portable PNGs, identical pixels and hash selection')


def test_words(data,decoded):
    from words import strips,vocabulary
    root='Maschine/HW/MH1071/UD816/'
    css=data['stylesheets/Maschine/HW/MaschineStudio/Panels/InfoBar.txt'].decode()
    controller=data['Scripts/Maschine/MaschineStudio/MaschineStudioController.lua'].decode()
    glyphs={k:decoded(data[f'pictures/{root}c{k}.png'])[1] for k in vocabulary()}
    seen=set()
    for sheet,length,entries in strips():
        name=root+sheet+'.png'
        head,raw,_=decoded(data['pictures/'+name])
        assert 1<len(entries)<=96
        assert struct.unpack_from(">II",head,16)==(8*length,16*len(entries))
        assert f'[udink={sheet}] {{ width: {8*length}; image: url("{name}"); animations: {len(entries)};' in css
        stride=length*32+1
        assert len(raw)==stride*16*len(entries)
        for frame,(ink,word) in enumerate(entries):
            assert (ink,word) not in seen
            seen.add((ink,word))
            bank=controller.split('    local words={',1)[1].split(f'[{ink}]={{',1)[1].split('\n',1)[0]
            assert f'["{word}"]={{"{sheet}",{frame}}}' in bank
            for y in range(16):
                dst=(16*frame+y)*stride
                assert raw[dst]==0
                for i,c in enumerate(word):
                    src=33*((ord(c)-32)*16+y)+1
                    x=dst+1+32*i
                    assert raw[x:x+32]==glyphs[ink][src:src+32],(word,ink,i,y)
    assert seen=={(k,w) for k,words in vocabulary().items() for w in words}
    print(f"Verified {len(seen)} word frames against original glyphs, styles and Lua indices")


def test_sprites(stock,data):
    from tiles import SCALE,SLOTS,TYPES,METER_DIGITS,decode
    original=decode((stock/SCALE).read_bytes())
    scale=decode(data[SCALE])
    assert len(scale)==270
    for i,row in enumerate(scale):
        assert len(row)==34 and row[28:]==original[i][28:]
        assert set(row[1::2])<={0,77 if i<135 else 43}
    for start in (0,135):
        rows=scale[start:start+130]
        assert all(not any(r[25:28:2]) for r in rows)
        expected=[0]*130
        for top,value in ((0,'10'),(32,' 0'),(60,'10'),(85,'20'),(106,'30')):
            assert rows[top+3][29]
            for col,c in enumerate(value):
                glyph=METER_DIGITS.get(c,bytes(12))
                assert len(glyph)==12 and not any(glyph[:2]+glyph[-2:])
                for y,mask in enumerate(glyph[2:10]):
                    expected[top+y]|=(mask>>2)<<(6*(1-col))
        actual=[sum(1<<(12-x) for x in range(13) if r[2*x+1]) for r in rows]
        assert actual==expected
    masks=[]
    for path,frames in ((SLOTS,(1,)),(TYPES,(3,4,5))):
        original=decode((stock/path).read_bytes())
        rows=decode(data[path])
        assert len(rows)==len(original)
        for i,row in enumerate(rows):
            if i//12 not in frames or i%12 not in range(2,10):
                assert row==original[i]
        for f in frames:
            alpha=b''.join(row[3::4] for row in rows[12*f+2:12*f+10])
            bg=original[12*f+1][7]
            assert set(alpha)=={0,bg or 255}
            masks.append(bytes(a!=bg for a in alpha))
    assert len(set(masks))==1 and sum(masks[0])==27
    print("Verified both 6x12 meter scales, two-pixel gaps, ticks, FX masks and unrelated icons")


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
