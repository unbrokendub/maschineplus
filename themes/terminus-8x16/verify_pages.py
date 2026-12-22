"""Look up the first captured bitmap captions on key pages and check subsequent frames."""
from check_dynamic import frame,read,Path
import sys,collections,concurrent.futures

def inspect(path):
    b=frame(path)
    found=[]
    def label(name,x,y):
        if read(b,x,y,len(name))==name:found.append(name)
    for name in ('PATTERN','SCENE','SECTION','IDEAS','FILE','STEP MODE','PAD MODE','CHORDS','KEYBOARD','RESCAN'):
        label(name,60-4*len(name),8)
    label('SONG',164,8)
    label('SET ★',760,8)
    label('CREATE',516,8)
    label('DELETE',636,8)
    label('BANK 1',816,8)
    label('A1',485,81)
    if read(b,8,234,2)=='A1':
        found.append('IDEAS group')
        if read(b,8,8,13).startswith('Scene '):found.append('IDEAS scene')
        if read(b,7,39,13).startswith('Pattern '):found.append('IDEAS pattern')
    return found

if __name__=='__main__':
    files=sorted(Path('state').glob('screen'+sys.argv[1]+'-*.png'),key=lambda f:int(f.stem.split('-')[-1]))
    checks=collections.defaultdict(list)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for i,labels in enumerate(pool.map(inspect,files)):
            for label in labels:checks[label].append(files[i].stem.split('-')[-1])
    for key,seq in checks.items():
        print(key,len(seq),'first',seq[0],'last',seq[-1])
