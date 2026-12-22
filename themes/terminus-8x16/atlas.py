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
    # of Python's zlib version. A full tile is at most 80 KiB.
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
def make(color, approved=None):
    rgb=bytes.fromhex(color)
    rows=b''.join(b'\0'+b''.join(rgb+b'\xff' if row&(128>>i) else bytes(4) for i in range(8)) for row in pixels())
    return png(u32(8)+u32(16*len(chars))+bytes([8,6,0,0,0]),rows,approved)
if __name__=='__main__':print(len(make('ffffff')))
