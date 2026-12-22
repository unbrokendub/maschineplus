"""Audit captures against 8x16 cell masks. Reports positions, no private text."""
from check_dynamic import frame,read,module,mixer,Path
import sys,collections,concurrent.futures,re

def tags(b):
    # A tag starts at 492 + 8*k. Its highlight must have exactly four
    # white columns either side, with a black gap before unrelated text.
    hits=0
    glyphs=0
    valid=True
    for i in range(7):
        y=44+26*i
        top=b[y*960+480:y*960+951]
        if set(top)-{0,255}:return ('tags',hits,False)
        edges=set()
        for match in re.finditer(b'\xff+',top):
            x=480+match.start()
            width=match.end()-match.start()
            if (x-488)%8 or width%8 or width<16:return ('tags',hits,False)
            n=width//8-1
            title=read(b,x+4,y+3,n)
            if len(title)!=n or '  ' in title or '?' in title or '~' in title:valid=False
            hits+=1
            edges.update((x-4,x+width-4))
        for x in range(492,940,8):
            if x in edges:
                # This spacer straddles the boundary. It should have no ink.
                for j in range(3,19):
                    if b[(y+j)*960+x:(y+j)*960+x+8]!=b[y*960+x:y*960+x+8]:valid=False
                continue
            c=read(b,x,y+3,1)
            if c in ('?','~'):valid=False
            if c:glyphs+=1
    return ('tags',hits,valid if glyphs else None)

def filename_keys(b):
    # Compare every pixel, including punctuation that the generic reader
    # also uses as an error marker. Never report the typed name.
    from atlas import pixels
    from string import ascii_uppercase, ascii_lowercase
    rows=(ascii_uppercase,ascii_lowercase,"0123456789!@#$^&(),_+-%.=~","[]{}")
    matched=0
    for row,letters in enumerate(rows):
        for col,char in enumerate(letters):
            start=960*(130+39*row)+490+18*col
            pos=16*(ord(char)-32)
            if all(b[start+960*y:start+960*y+8]==bytes(255 if mask&(128>>i) else 0 for i in range(8))
                   for y,mask in enumerate(pixels()[pos:pos+16])):
                matched+=1
    return ('filename keys',matched,matched==82 and read(b,492,67,57).endswith('|'))


def verify(path):
    b=frame(path)
    right=read(b,756,8,6)
    if right=='CANCEL' and read(b,520,8,5)=='SPACE' and read(b,180,128,15)=='Save Project As':
        return filename_keys(b)
    if read(b,32,8,7)=='SAVE AS':
        return ('save as',2,read(b,872,8,7)=='SAVE AS' and read(b,10,211,16)=='Content Selector')
    if read(b,884,8,4)=='LOAD' and right in ('CANCEL','RECENT'):
        values=module(b)
        selected=[i for i in range(8) if b[(54+i*26)*960+724]>230]
        valid=len(selected)==1 and bool(values[selected[0]]) and all(s and '~' not in s and '?' not in s for s in values[:max([i+1 for i,v in enumerate(values) if v]+[0])])
        return ('module' if right=='CANCEL' else 'recent',len([v for v in values if v]),valid)
    if read(b,884,8,4)=='LOAD' and read(b,644,8,4)=='NEXT':
        if any(all(b[(54+26*i)*960+x]>230 for x in (724,949)) for i in range(7)):
            values=[read(b,747,47+26*i,25) for i in range(7)]
            n=sum(bool(v) for v in values)
            return ('browser',n,n>0 and all(v and '~' not in v and '?' not in v for v in values[:n]))
        return tags(b)
    values=[mixer(b,i) for i in range(8)]
    n=sum(bool(v) and '?' not in v and '~' not in v for v in values)
    if n>=4:
        return ('volume' if any('dB' in v for v in values) else 'pan',n,n==8)
    return ('other',0,None)

if __name__=='__main__':
    files=sorted(Path('state').glob('screen'+sys.argv[1]+'-*.png'))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        stats=collections.defaultdict(collections.Counter)
        for f,(page,n,ok) in zip(files,pool.map(verify,files)):
            stats[page]['frames']+=1
            if ok is None:continue
            if not ok:print('review',f.name,page)
            stats[page]['matched' if ok else 'review']+=1
            if ok:stats[page]['labels']+=n
    for page,counts in stats.items():print(page,dict(counts))
