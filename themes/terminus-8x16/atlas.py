"""Generate exact 8 x 16 pixel strips from the original monospaced BDF."""
from pathlib import Path
import struct,zlib,re
from functools import lru_cache
from hashlib import sha256
file=Path(__file__).parent/'src/ter-u16n.bdf'
chars=''.join(map(chr,range(32,127)))+'★'
def u32(n):return struct.pack('>I',n)
def chunk(tag,s):return u32(len(s))+tag+s+u32(zlib.crc32(tag+s))
def deflate(data):
    # Use uncompressed DEFLATE blocks so the on-device hashes are independent
    # of Python's zlib version. A strip can span several blocks.
    stream = bytearray(b'\x78\x01')
    for start in range(0,len(data),65535):
        block = data[start:start+65535]
        stream.extend(struct.pack('<BHH',int(start+len(block)==len(data)),len(block),65535-len(block)))
        stream.extend(block)
    stream.extend(u32(zlib.adler32(data)))
    return bytes(stream)

def png(header, raw, approved):
    prefix=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)
    end=chunk(b'IEND',b'')
    data=prefix+chunk(b'IDAT',zlib.compress(raw,9))+end
    # zlib builds can produce different bitstreams for identical pixels.
    # The installer still verifies every output, including the portable form.
    if approved is None or sha256(data).hexdigest() in approved:
        return data
    return prefix+chunk(b'IDAT',deflate(raw))+end

@lru_cache(maxsize=1)
def pixels():
    data=file.read_text()
    out=[]
    for c in chars:
        if c=='★':
            # One original 8x16 icon for the favourites action, absent in BDF.
            out.extend(bytes.fromhex('00 00 00 00 10 10 38 fe 7c 38 6c 44 00 00 00 00'))
            continue
        match=re.search(r'^ENCODING '+str(ord(c))+r'\nSWIDTH [^\n]+\nDWIDTH 8 0\nBBX 8 16 0 -4\nBITMAP\n([0-9A-Fa-f\n]+)ENDCHAR',data,re.M)
        assert match, c
        rows=bytes.fromhex(match[1])
        assert len(rows)==16
        out.extend(rows)
    return bytes(out)
def make(color, approved=None, scale=1):
    rgb=bytes.fromhex(color)
    rows=bytearray()
    for mask in pixels():
        line=b''.join((rgb+b'\xff' if mask&(128>>i) else bytes(4))*scale for i in range(8))
        rows.extend((b'\0'+line)*scale)
    return png(u32(8*scale)+u32(16*scale*len(chars))+bytes([8,6,0,0,0]),bytes(rows),approved)

def keyboard(approved=None):
    """Keep 8x16 pixels centered inside each 18x20 native key."""
    frames=bytearray()
    for i,mask in enumerate(pixels()[:95*16]):
        if i%16==0:
            frames.extend(bytes(2*73))
        frames.extend(bytes(1+5*4))
        for bit in range(8):
            frames.extend(b'\xff'*4 if mask & (128>>bit) else bytes(4))
        frames.extend(bytes(5*4))
        if i%16==15:
            frames.extend(bytes(2*73))
    return png(u32(18)+u32(20*95)+bytes([8,6,0,0,0]),bytes(frames),approved)

if __name__=='__main__':print(len(make('ffffff')))
