"""Add the CoreFM renderer to a compatible, exported PanelPage installation."""
from pathlib import Path
import argparse
import hashlib
import subprocess

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
STATE = HERE/'state'
LUA = 'Scripts/Maschine/MaschineMH1071/Pages/PanelPage.lua'
CSS = 'stylesheets/Maschine/HW/MaschineMH1071/PanelPage.txt'
HELPER = 'Scripts/Shared/Helpers/ResourceHelper.lua'
CONTROL = 'Scripts/Maschine/MaschineMK3/Pages/ControlPageMK3.lua'
SHARED = (LUA, CSS, HELPER, CONTROL)
IMAGES = 'Maschine/HW/MH1071/CoreFM'
MIRROR = PROJECT/'Maschine Resources/Custom/3.7.3'


FILES = ['name','value','left','dial']+[k+str(p) for k in ('right','trace') for p in range(1,8)]
FILES += ['MST_artwork_v2','MST_plugin_v2','MST_logo','MST_wide_v3']


def replace(source, anchor, result):
    if source.count(anchor) != 1:
        raise ValueError('Incompatible PanelPage layout at ' + anchor[:60])
    return source.replace(anchor, result)


def script(source):
    if 'corefm' in source.lower():
        raise ValueError('CoreFM is already registered in this script')
    anchor = 'function PanelPage:setPanel(Key)'
    source = replace(source, anchor, (HERE/'corefm.lua').read_text() + '\n' + anchor + '''
    if Key == "corefm" then
        local page = NI.DATA.ParameterCache.getFocusPage(App)+1
        -- PLUG-IN can expose an extra host page beyond the 56 synth controls.
        if page == 8 then
            focus(1)
            page = NI.DATA.ParameterCache.getFocusPage(App)+1
        end
        if page < 1 or page > 7 then return end
        Key = "corefmp"..page
    end''')
    source = replace(source, '    self.Panel = Key', '''    local cfPage = tonumber(Key:match("^corefmp([1-7])$"))
    if not cfPage then CFM.hide(self) end
    self.Panel = Key''')
    anchor = '        self.Values[Index]:setAttribute(ATTR_PANEL, Key)\n    end'
    source = replace(source, anchor, anchor + '\n    if cfPage then CFM.open(self,cfPage) end')
    anchor = '    for I = 2, 8 do\n        local Button = self.Screen.ScreenButton[I]'
    source = replace(source, anchor, '''    local cf = tonumber((self.Panel or ""):match("^corefmp([1-7])$"))
    if cf then Page, Names = cf+1, CFM.tabs end
''' + anchor)
    source = replace(source, 'not JV and Page == I', 'not JV and not cf and Page == I')
    anchor = 'function PanelPage:updateKnobs()'
    source = replace(source, anchor, anchor + '''
    if self.CoreFM and self.CoreFM.page then return CFM.draw(self,false) end''')
    anchor = 'function PanelPage:onScreenButton(Index, Pressed)'
    return replace(source, anchor, anchor + '''
    if Index>=2 and Index<=8 and PanelPage.getFocusPanel()=="corefm" then
        if Pressed then
            self:guarded(function()
                focus(Index-1)
                self:setPanel("corefm")
            end)
        end
        return
    end
''')


def styles(source):
    if 'panel-corefm:' in source or 'CFMTrace' in source:
        raise ValueError('CoreFM is already registered in this stylesheet')
    anchor = 'Bar#PanelTable\n{'
    source = replace(source, anchor, anchor+f'\n    panel-corefm: url("{IMAGES}/left.png");')
    lines = ['','// CoreFM v1.1']
    for role, filename in [('Name','name'),('Value','value')]:
        lines.append(f'Label.CFM{role} {{ width: 8; height: 16; margin: 0; outer-margin: 0; '
                     f'background-color: no; z-index: 18; image: url("{IMAGES}/{filename}.png"); animations: 95; }}')
    lines.append('Label.CFMTrace { width: 195; height: 40; margin: 0; outer-margin: 0; z-index: 17; }')
    for count, role in [(95,'Name'),(95,'Value'),(32,'Trace')]:
        for i in range(count):
            lines.append(f'Label.CFM{role}[frame=f{i}] {{ animation-index: {i}; }}')
    for p in range(1,8):
        key = f'[panel=corefmp{p}]'
        for side, file in [('Left','left'),('Right','right'+str(p))]:
            lines.append(f'Label#PanelBackground{side}{key} {{ image: url("{IMAGES}/{file}.png"); }}')
        lines.append(f'Label.CFMTrace{key} {{ image: url("{IMAGES}/trace{p}.png"); animations: 32; }}')
        for i in range(1,9):
            lines.append(f'Label#PanelKnob{i}{key} {{ width: 108; height: 102; '
                         f'image: url("{IMAGES}/dial.png"); animations: 64; }}')
    return source+'\n'.join(lines)+'\n'


def control_page(control):
    # Only the unmodified v1.1 B1-B7 selector is safe to detach automatically.
    begin = '-- >>> COREFM_PAGES_BEGIN >>>'
    end = '-- <<< COREFM_PAGES_END <<<'
    if control.count(begin) == control.count(end) == 1:
        block = control[control.index(begin):control.index(end)+len(end)]
        if hashlib.sha256(block.encode()).hexdigest() == '49a8435c649588cf3c250c454d7bbde60ddb0fc8286e75e0d9053291960a49b0':
            control = control.replace(block, '')
    if 'corefm' in control.lower():
        raise ValueError('Unrecognized CoreFM registration in ControlPageMK3.lua')
    if 'PanelPage.open()' not in control or 'InstrumentFolders[getFocusPanel()]' not in control:
        raise ValueError('Missing B4 PANEL or wide artwork support in ControlPageMK3.lua')
    anchor = 'local InstrumentFolders = {'
    return replace(control,anchor,anchor+'corefm="CoreFM", ')


def build(source=MIRROR):
    base = {k:(source/k).read_bytes() for k in SHARED}
    def patch(key, edit):
        text = base[key].decode()
        crlf = '\r\n' in text
        if crlf and '\n' in text.replace('\r\n',''):
            raise ValueError('Mixed newlines in '+key)
        try:
            result = edit(text.replace('\r\n','\n'))
        except ValueError as exc:
            raise ValueError(f'Cannot merge {key}. {exc}') from exc
        return (result.replace('\n','\r\n') if crlf else result).encode()

    target = {LUA:patch(LUA,script), CSS:patch(CSS,styles), CONTROL:patch(CONTROL,control_page)}
    # Reuse the existing preview resolver and preset-aware wide logo selection.
    def preview(helper):
        start = '            if Part:lower():gsub("[%s%-_]", "") == "jn106" then'
        rule = helper[helper.index(start):].split('            end',1)[0]+'            end'
        if 'JN106/' not in rule or 'corefm' in helper.lower():
            raise ValueError('Incompatible resource helper')
        return replace(helper,rule,rule.replace('jn106','corefm').replace('JN106/','CoreFM/')+'\n'+rule)
    target[HELPER] = patch(HELPER,preview)
    for name in FILES:
        target[f'pictures/{IMAGES}/{name}.png'] = (STATE/'assets'/(name+'.png')).read_bytes()
    return base,target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', nargs='?', type=Path, default=MIRROR)
    source = parser.parse_args().source
    subprocess.run(['node',str(HERE/'ui.js')],check=True)
    base, data = build(source)
    for key, blob in data.items():
        dest = STATE/'overlay'/key
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(blob)
        if key.endswith('.lua'):
            subprocess.run(['luac','-p',str(dest)],check=True)
    print('CoreFM panel built and parsed.',len(data),'files.')
