"""Generate JC-303 resources as a small extension of the live PanelPage framework."""
import sys
import subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
STATE = HERE/'state'
sys.path.insert(0,str(HERE.parent/'corefm'))
from assemble import LUA, CSS, CONTROL, HELPER, SHARED, MIRROR, replace

IMAGES = 'Maschine/HW/MH1071/JC303'
FILES = ['dial','value','MST_artwork_v2','MST_plugin_v2','MST_logo','MST_wide_v3']
for page in range(1,5):
    FILES += [f'p{page}l',f'p{page}r',f'trace{page}']


def script(s):
    if 'local function focus(target)' not in s:
        raise ValueError('PanelPage needs a page focus helper.')
    anchor = 'function PanelPage:setPanel(Key)'
    s = replace(s,anchor,(HERE/'panel.lua').read_text()+'\n'+anchor+'''
    if Key=="jc303" then
        local page=NI.DATA.ParameterCache.getFocusPage(App)+1
        if page>4 then focus(1) page=NI.DATA.ParameterCache.getFocusPage(App)+1 end
        if page<1 or page>4 then return end
        Key="jc303p"..page
    end''')
    anchor = '    self.Panel = Key'
    s = replace(s,anchor,'''    local acidPage=tonumber(Key:match("^jc303p([1-4])$"))
    if not acidPage then Acid.hide(self) end
''' +anchor)
    anchor = '        self.Values[Index]:setAttribute(ATTR_PANEL, Key)\n    end'
    s = replace(s,anchor,anchor+'\n    if acidPage then Acid.open(self,acidPage) end')
    anchor = 'function PanelPage:updateScreenButtons(ForceUpdate)'
    s = replace(s,anchor,anchor+'''
    local acidPage=tonumber((self.Panel or ""):match("^jc303p([1-4])$"))
    if acidPage then return Acid.buttons(self,acidPage) end''')
    anchor = 'function PanelPage:updateKnobs()'
    s = replace(s,anchor,anchor+'\n    if self.JC303 and self.JC303.page then return Acid.draw(self,false) end')
    anchor = 'function PanelPage:onScreenButton(Index, Pressed)'
    return replace(s,anchor,anchor+'''
    if Index>=2 and Index<=8 and (self.Panel or ""):match("^jc303p") then
        if Pressed and Index<=5 and PanelPage.getFocusPanel()=="jc303" then
            self:guarded(function()
                focus(Index-1)
                self:setPanel("jc303")
            end)
        end
        return
    end''')


def styles(s):
    anchor='Bar#PanelTable\n{'
    s=replace(s,anchor,anchor+f'\n    panel-jc303: url("{IMAGES}/p1l.png");')
    lines=['','// JC-303']
    lines.append(f'Label.AcidValue {{ width: 8; height: 16; margin: 0; outer-margin: 0; background-color: no; z-index: 18; image: url("{IMAGES}/value.png"); animations: 95; }}')
    lines.append('Label.AcidTrace { width: 205; height: 37; margin: 0; outer-margin: 0; z-index: 17; }')
    for count, role in [(95,'Value'),(32,'Trace')]:
        for i in range(count):
            lines.append(f'Label.Acid{role}[frame=f{i}] {{ animation-index: {i}; }}')
    for p in range(1,5):
        key=f'[panel=jc303p{p}]'
        for side in ['Left','Right']:
            lines.append(f'Label#PanelBackground{side}{key} {{ image: url("{IMAGES}/p{p}{side[0].lower()}.png"); }}')
        lines.append(f'Label.AcidTrace{key} {{ image: url("{IMAGES}/trace{p}.png"); animations: 32; }}')
        for i in range(1,9):
            lines.append(f'Label#PanelKnob{i}{key} {{ width: 108; height: 102; image: url("{IMAGES}/dial.png"); animations: 64; }}')
    return s+'\n'.join(lines)+'\n'


def helper(s):
    start='            if Part:lower():gsub("[%s%-_]", "") == "jn106" then'
    rule=s[s.index(start):].split('            end',1)[0]+'            end'
    if 'JN106/' not in rule:
        raise ValueError('Incompatible preview resolver')
    return replace(s,rule,rule.replace('jn106','jc303').replace('JN106/','JC303/')+'\n'+rule)


def control(s):
    anchor='local InstrumentFolders = {'
    if 'PanelPage.open()' not in s:
        raise ValueError('Missing PANEL button')
    return replace(s,anchor,anchor+'jc303="JC303", ')


def build(source):
    base={k:(source/k).read_bytes() for k in SHARED}
    result={}
    for path,transform in ((LUA,script),(CONTROL,control),(HELPER,helper),(CSS,styles)):
        text=base[path].decode()
        if 'jc303' in text.lower():
            raise ValueError('Pre-existing JC-303 registration in '+path)
        crlf='\r\n' in text
        if crlf and '\n' in text.replace('\r\n',''):
            raise ValueError('Mixed newlines in '+path)
        updated=transform(text.replace('\r\n','\n'))
        result[path]=(updated.replace('\n','\r\n') if crlf else updated).encode()
    for name in FILES:
        result[f'pictures/{IMAGES}/{name}.png']=(STATE/'assets'/(name+'.png')).read_bytes()
    return base,result


if __name__=='__main__':
    subprocess.run(['node',str(HERE/'ui.js')],check=True)
    source=Path(sys.argv[1]) if len(sys.argv)>1 else MIRROR
    for k,data in build(source)[1].items():
        dest=STATE/'overlay'/k
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        if k.endswith('.lua'):
            subprocess.run(['luac','-p',str(dest)],check=True)
    print('Panel resources compiled.')
