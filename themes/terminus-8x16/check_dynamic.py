"""Recognize only exact bitmap runs in screenshots, rejecting antialiased cells."""
from subprocess import check_output
from pathlib import Path
from sys import argv
from atlas import pixels,chars

atlas=pixels()
codes={bytes(atlas[i*16:i*16+16]):c for i,c in enumerate(chars)}
def frame(f):
    b=check_output(['magick',str(f),'-depth','8','gray:-'])
    assert len(b)==960*272
    return b
def read(b,x,y,n):
    if x<0 or y<0 or x+8*n>960 or y+16>272:raise ValueError((x,y,n))
    out=[]
    for i in range(n):
        pos=(y*960+x)+8*i
        arr=[b[j:j+8] for j in range(pos,pos+16*960,960)]
        colors=set(b''.join(arr))
        if len(colors)>2:
            out.append('~')
        elif len(colors)==1:
            out.append(' ')
        else:
            bg=arr[0][0]
            key=bytes(sum((v!=bg)<<(7-k) for k,v in enumerate(row)) for row in arr)
            out.append(codes.get(key,'?'))
    return ''.join(out).strip()
def mixer(b,idx):
    values=[read(b,idx*120+x,253,n) for x,n in [(4,14),(8,13)]]
    return min(values,key=lambda s:(s.count('~')+s.count('?'),-len(s)))
def module(b):
    return [read(b,731,47+26*i,27) for i in range(8)]
def menu(b,x=0,n=5,w=12):
    return [read(b,x+12,61+11+26*i,w) for i in range(5-n,5)]
if __name__=='__main__':
    for f in sorted(Path('state').glob('screen'+argv[1]+'-*.png')):
        b=frame(f)
        row=[mixer(b,i) for i in range(8)]
        if len([v for v in row if v and '?' not in v and '~' not in v])>=4:
            print(f.stem,'mix',row)
        elif read(b,884,8,4)=='LOAD' and read(b,756,8,6)=='CANCEL':
            print(f.stem,'module',module(b))
        else:
            msg=menu(b)
            if any(s and s.strip('~? ') for s in msg):
                print(f.stem,'menu',msg)
