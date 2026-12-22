"""Repaint only the text area of verified 3.7.3 RGBA tiles. No external tools."""
from atlas import chunk, pixels, deflate
import struct
import zlib


def decode(data):
    pos = 8
    compressed = bytearray()
    while pos < len(data):
        size, kind = struct.unpack_from('>I4s', data, pos)
        body = data[pos+8:pos+8+size]
        pos += size + 12
        if kind == b'IHDR':
            w, h, depth, color, comp, filt, interlace = struct.unpack('>IIBBBBB', body)
            if w != 96 or h not in (52,104,105,208) or (depth,color,comp,filt,interlace)!=(8,6,0,0,0):
                raise ValueError('Unexpected tile format')
        if kind == b'IDAT':
            compressed.extend(body)
    raw = zlib.decompress(compressed)
    stride = 4*w
    if len(raw) != (stride+1)*h:
        raise ValueError('Truncated tile')
    prev = bytes(stride)
    rows = []
    for pos in range(0, len(raw), stride+1):
        method = raw[pos]
        line = bytearray(raw[pos+1:pos+1+stride])
        for x in range(stride):
            a = line[x-4] if x>=4 else 0
            b = prev[x]
            c = prev[x-4] if x>=4 else 0
            if method == 4:
                p = a+b-c
                pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
                guess = a if pa<=pb and pa<=pc else b if pb<=pc else c
            else:
                guess = (0,a,b,(a+b)//2)[method]
            line[x] = (line[x]+guess)&255
        rows.append(line)
        prev = line
    return rows


def encode(rows):
    header = struct.pack('>IIBBBBB',96,len(rows),8,6,0,0,0)
    data = b''.join(b'\0'+row for row in rows)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'IDAT',deflate(data))+chunk(b'IEND',b''))


def buttons(stock):
    directory=stock/'pictures/Shared/HW/Components/Buttons'
    captions={'EnhMcp':'MCP','EnhSsh':'SSH','EnhVst':'VSTs','EnhResources':'Scripts','Midi':'MIDI'}
    font=pixels()
    for group in ('Settings','Control'):
        for p in sorted((directory/group).glob('TILE_*.png')):
            key=p.stem.split('_')[1]
            name=captions.get(key,key)
            rows=decode(p.read_bytes())
            for row in range(len(rows)//52):
                active=row%2 or p.stem.endswith('_On')
                y=52*row+30
                for line in rows[y:y+19]:
                    line[16:368]=line[12:16]*88
                for i,c in enumerate(name):
                    start=(ord(c)-32)*16
                    for j,mask in enumerate(font[start:start+16]):
                        line=rows[y+1+j]
                        for x in range(8):
                            if mask & (128>>x):
                                offset=4*(48-4*len(name)+i*8+x)
                                r,g,b,a=line[offset:offset+4]
                                if active:
                                    color=bytes([255]*4)
                                else:
                                    color=bytes([round((255*255+v*a)/(255+a)) for v in (r,g,b)]+[(255+a+1)//2])
                                line[offset:offset+4]=color
            yield str(p.relative_to(stock)),encode(rows)
