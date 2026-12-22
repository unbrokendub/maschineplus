"""Repaint text in verified 3.7.3 UI sprites. No external tools."""
from atlas import pixels, png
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
            tile = w==96 and h in (52,104,105,208) and color==6
            sprite = (w,h,color) in ((17,270,4),(12,36,6),(12,144,6))
            if not (tile or sprite) or (depth,comp,filt,interlace)!=(8,0,0,0):
                raise ValueError('Unexpected tile format')
        if kind == b'IDAT':
            compressed.extend(body)
    raw = zlib.decompress(compressed)
    step = 2 if color==4 else 4
    stride = step*w
    if len(raw) != (stride+1)*h:
        raise ValueError('Truncated tile')
    prev = bytes(stride)
    rows = []
    for pos in range(0, len(raw), stride+1):
        method = raw[pos]
        line = bytearray(raw[pos+1:pos+1+stride])
        for x in range(stride):
            a = line[x-step] if x>=step else 0
            b = prev[x]
            c = prev[x-step] if x>=step else 0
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


def encode(rows, approved, gray=False):
    width=len(rows[0])//(2 if gray else 4)
    header = struct.pack('>IIBBBBB',width,len(rows),8,4 if gray else 6,0,0,0)
    data = b''.join(b'\0'+row for row in rows)
    return png(header,data,approved)


SCALE = 'pictures/Maschine/HW/Studio/MixerPages/mp_bg_scale.png'
SLOTS = 'pictures/Maschine/HW/Studio/MixerPages/mp_button_SlotIcons.png'
TYPES = 'pictures/Shared/HW/Studio/ControlPages/cp_itemType.png'


def meter(rows):
    # Keep the three tick pixels at x=14..16. The visible digit strokes
    # are six pixels wide, so a seven-pixel advance leaves one clear column.
    font=pixels()
    for base in (0,135):
        ink=rows[base+3][28:30]
        for line in rows[base:base+135]:
            line[:28]=bytes(28)
        for tick,value in ((3,'10'),(35,'0'),(63,'10'),(88,'20'),(109,'30')):
            top=base+max(0,tick-5)
            for i,c in enumerate(value):
                offset=16*(ord(c)-32)
                masks=[m for m in font[offset:offset+16] if m]
                assert len(masks)==10
                left=7*(2-len(value)+i)
                for y,mask in enumerate(masks):
                    for x in range(6):
                        if mask & (64>>x):
                            pos=2*(left+x)
                            rows[top+y][pos:pos+2]=ink
        # Infinity is a symbol on the scale, outside the ASCII atlas.
        for y,mask in enumerate((0x0c6,0x129,0x111,0x129,0x0c6)):
            for x in range(9):
                if mask & (256>>x):
                    rows[base+130+y][6+2*x:8+2*x]=ink


def effect(rows, start, inverse):
    # A 10x8 mark with a one-pixel side bearing inside the 12x12 badge.
    # MIXER uses black over a palette color. PLUG-IN cuts the same shape
    # out of a white badge at three different opacities.
    mark=(0b1111010001,0b1000010001,0b1000001010,0b1110000100,
          0b1000000100,0b1000001010,0b1000010001,0b1000010001)
    clear=b'\xff\xff\xff\x00'
    fg,bg=(clear,rows[start+1][4:8]) if inverse else (b'\0\0\0\xff',clear)
    for y,mask in enumerate(mark):
        rows[start+2+y][:]=b''.join(fg if mask & (1024>>x) else bg for x in range(12))


def sprites(stock, approved):
    rows=decode((stock/SCALE).read_bytes())
    meter(rows)
    yield SCALE,encode(rows,approved.get(SCALE),gray=True)
    for name,frames in ((SLOTS,(1,)),(TYPES,(3,4,5))):
        rows=decode((stock/name).read_bytes())
        for frame in frames:
            effect(rows,12*frame,name==TYPES)
        yield name,encode(rows,approved.get(name))


def buttons(stock, approved):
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
            path=str(p.relative_to(stock))
            yield path,encode(rows,approved.get(path))
