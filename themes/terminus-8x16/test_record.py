from record import capture,Displays
from pathlib import Path
import tempfile,base64
class Clock:
    def __init__(self):self.t=0
    def sleep(self,s):self.t+=s
    def monotonic(self):return self.t
class Source:
    connections=0
    def __init__(self):Source.connections+=1
    def grab(self):
        if Source.connections==1:raise TimeoutError()
        return b'one' if clock.t<4 else b'two'
def journal():raise OSError()
clock=Clock()
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    assert capture('102030',10,Source,p,journal,clock)==2
    assert (p/'latest.png').read_bytes()==b'two'
    assert Source.connections==2
import struct,zlib
from atlas import chunk
def read(data):
    client=object.__new__(Displays)
    client.call=lambda *args:dict(content=[dict(type='image',data=base64.b64encode(data).decode())])
    return client.grab()
header=struct.pack('>IIBBBBB',960,272,8,0,0,0,0)
data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'IDAT',zlib.compress(bytes(961*272)))+chunk(b'IEND',b'')
assert read(data)==data
try: read(data[:-100])
except ValueError:pass
else:raise AssertionError
print("Verified retry, frame validation, deduplication and capture without logs")
