"""Read back a device capture and match the original BDF grid without resampling."""
from subprocess import check_output
from atlas import pixels,chars
from sys import argv

glyphs=pixels()
def matches(file,word,x,y):
    image=check_output(['magick',str(file),'-depth','8','rgb:-'])
    assert len(image)==960*272*3
    for dy in (0,-1,1,-2,2,-3,3):
        for dx in (0,-1,1,-2,2,-3,3):
            colors=[set(),set()]
            for i,c in enumerate(word):
                for v in range(16):
                    bits=glyphs[16*chars.index(c)+v]
                    for u in range(8):
                        j=((y+dy+v)*960+x+dx+i*8+u)*3
                        colors[(bits>>(7-u))&1].add(image[j:j+3].hex())
            if colors[0]!=colors[1] and [len(a) for a in colors]==[1,1]:
                return (x+dx,y+dy,*[next(iter(a)) for a in colors])
if __name__=='__main__':
    for w in argv[2:]:
        word,x,y=w.split(',')
        print(word,matches(argv[1],word,int(x),int(y)))
