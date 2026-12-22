"""Static inventory, never run scripts from the device. Resolve methods via luac prototype constants."""
from pathlib import Path
import collections,concurrent.futures,csv,subprocess,re,json
base=Path(__file__).resolve().parent
import sys
if len(sys.argv)!=2: raise SystemExit('Pass the local Maschine Resources directory')
root=Path(sys.argv[1])
roots=[root/'Built-in/3.7.3',root/'Custom/3.7.3',base/'state'/'release']
out=base/'audit'
out.mkdir(exist_ok=True)
files=[]
active={}
for layer,r in zip(('stock','custom','theme'),roots):
    for pattern in ('Scripts/**/*.lua','stylesheets/**/*.txt'):
        for p in sorted(r.glob(pattern)):
            if p.name.startswith('.'):continue
            key=str(p.relative_to(r))
            files.append((layer,key,p))
            active[key]=(layer,p)
def read(p):return p.read_text(errors='replace')
def table(name,header,rows):
    with open(out/(name+'.tsv'),'w') as f:
        writer=csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)
entry='Scripts/Maschine/MaschineMH1071/MaschineControllerMH1071.lua'
entrycss='stylesheets/Maschine/HW/MaschineMH1071/MaschineMH1071Styles.txt'
src=read(active[entry][1])
prefix=dict(re.findall(r'local\s+(\w+)\s*=\s*"(Scripts/[^"]+/)"',src))
pages=[(id,prefix[folder]+name+'.lua',cls) for id,folder,name,cls in re.findall(r'PageManager:register\(NI.HW.(\w+),\s*(\w+)\s*\.\.\s*"([^"]+)"\s*,\s*"([^"]+)"',src)]
deps={}
for k,(layer,p) in active.items():
    text=read(p)
    if k.endswith('.lua'):
        deps[k]=set(n.removesuffix('.lua')+'.lua' for n in re.findall(r"""(?m)^[^\n-]*?\brequire\s*\(?\s*['"](Scripts/[^'"]+)['"]""",text))
    else:
        deps[k]=set('stylesheets/'+n for n in re.findall(r'(?m)^\s*@import\s+url\("([^"]+)"\)',text))
def closure(todo):
    seen=set()
    while todo:
        key=todo.pop()
        if key in seen:continue
        seen.add(key)
        todo.extend(deps.get(key,()))
    return seen
links=closure([entry,entrycss]+[p for _,p,c in pages])
def parse(rec):
    layer,k,p=rec
    data=read(p)
    code=data.splitlines()
    result=[]
    if k.endswith('.txt'):
        data=re.sub(r'//[^\n]*|/\*.*?\*/',lambda m:'\n'*m.group().count('\n'),data,flags=re.S)
        for match in re.finditer(r'([^{};]+)\{([^{}]*)\}',data):
            fields=re.findall(r'(font-(?:name|size|weight|style)|foreground-color(?:-palette)?)\s*:\s*([^;]+);',match[2])
            if not fields:continue
            pos=data.count('\n',0,match.start(2))+1
            result.append((pos,'css',re.sub(r'\s+',' ',match[1].strip()),'; '.join(f'{a}={b}' for a,b in fields)))
        return result
    # Lua 5.5 made loop variables const. Shadow the index only in the
    # compiler input for this LED helper, preserving the original line numbers.
    if k=='Scripts/Shared/Helpers/LedHelper.lua':
        data=data.replace('        Index = Index + BaseIndex','        local Index = Index + BaseIndex')
    proc=subprocess.run(['luac','-l','-l','-p','-'],capture_output=True,input=data.encode())
    if proc.returncode:raise ValueError((k,proc.stderr))
    for block in re.split(r'(?m)^(?:main|function) <',proc.stdout.decode(errors='replace'))[1:]:
        head=block.splitlines()[0]
        lineno=int(re.search(r':(\d+),\d+>',head)[1])
        fun=code[lineno-1].strip()[:100] if lineno else 'main'
        constants=dict(re.findall(r'(?m)^\s*(\d+)\s+S\s+"([\w]+)"',block))
        for line,opcode,args in re.findall(r'(?m)^\s*\d+\s+\[(\d+)\]\s+(SELF|GETFIELD)\s+([^\n;]+)',block):
            name=constants.get(args.split()[-1],'')
            i=int(line)
            if not re.match(r'^(insert[A-Z]|connectVector|createBar|addParameterBar|addScreenButtonBar|styleScreen|set(?:Text|Label|Caption|Name|Font|Title|ValueText|Style|CustomNames|WidgetText|ArrowText|Attribute|Visible|Active|Selected|PaletteColorIndex)$|style$|get\w*(?:Label|Header|Text)$|set\w*(?:Text|Label)$)',name):continue
            result.append((i,name,fun,code[i-1].strip()[:210]))
    return sorted(set(result))
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    records=list(pool.map(parse,files))
rows=[]
counts=collections.Counter()
for (layer,k,p),refs in zip(files,records):
    isactive=active[k][1]==p
    for line,name,scope,code in refs:
        rows.append((layer,int(isactive),int(k in links),k,line,name,scope,code))
        if isactive and k in links:counts[name]+=1
table('ui','layer effective linked file line symbol context source',rows)
table('pages','page script class found dependencies',[(id,k,c,int(k in active),len(closure([k]))) for id,k,c in pages])
table('sources','layer effective linked file entries',[(layer,int(active[k][1]==p),int(k in links),k,len(refs)) for (layer,k,p),refs in zip(files,records)])
table('symbols','symbol count',counts.most_common())
stats={'files':dict(collections.Counter(layer+p.suffix for layer,k,p in files)),'effective':dict(collections.Counter(Path(k).suffix for k in active)),'linked':dict(collections.Counter(Path(k).suffix for k in links if k in active)),'unresolved':sorted(links-active.keys()),'registrations':len(pages),'unique_pages':len({id for id,k,c in pages}),'symbols':dict(counts.most_common())}
(out/'summary.json').write_text(json.dumps(stats,indent=2))
print({k:v for k,v in stats.items() if k!='symbols'})
print(counts.most_common(24))
