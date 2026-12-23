from pathlib import Path
import re, subprocess as sp
from atlas import make,chars,keyboard
from words import build_words
src=Path(__file__).parent/'src'
import shutil
def sub(s,old,new):
    if s.count(old)!=1:raise RuntimeError('Expected once: '+old)
    return s.replace(old,new)
def build(stock, approved=None):
    from tiles import buttons, sprites
    approved=approved or {}
    files=dict(buttons(stock, approved))
    files.update(sprites(stock, approved))
    ctrl='Scripts/Maschine/MaschineStudio/MaschineStudioController.lua'
    sc='Scripts/Shared/Components/ScreenMaschine.lua'
    info='Scripts/Shared/Components/InfoBarStudio.lua'
    css='stylesheets/Maschine/HW/MaschineStudio/Panels/InfoBar.txt'
    ctrltext=(stock/ctrl).read_text()
    timer='function MaschineStudioController:onControllerTimer()'
    ctrltext=sub(ctrltext,timer,sub((src/'render.lua').read_text(),'    -- LISTS',(src/'dynamic.lua').read_text()+'\n'+(src/'lists.lua').read_text())+'\n'+timer)
    ctrltext=sub(ctrltext,timer,'''MaschineStudioController.udPaint = UD816.update
MaschineStudioController.udModuleTitle = UD816.moduleTitle

'''+timer)
    # Read meters and parameter labels after the native timer callbacks.
    # A callback may have switched pages, so resolve the active page again.
    at='    HardwareControllerBase.onControllerTimer(self)'
    ctrltext=sub(ctrltext,at,at+'''
    local active=self.ActivePage
    if active and not self.ud816Failed then
        local ok,err=pcall(UD816.update,active.CurrentPage or active)
        if not ok then self.ud816Failed=true print("UD816 controller "..tostring(err)) end
    end''')
    import dynamic
    dynamic.patch(files,stock,sub)
    files[ctrl]=dynamic.controller(ctrltext,sub).encode()
    page='Scripts/Shared/Pages/PageMaschine.lua'
    files[page]=sub((stock/page).read_text(),'    Page.onShow(self, Show)','''    -- Page.onShow forces native layout. Defer our nested list callbacks
    -- until it finishes. udPaint reconnects the visible page's hooks.
    self.udRefresh=nil
    Page.onShow(self, Show)
    if Show and self.IsVisible~=false and self.Controller and self.Controller.udPaint then
        local ok,err=pcall(self.Controller.udPaint,self)
        if not ok then print("UD816 first frame "..tostring(err)) end
    end''').encode()
    # Keep the native labels, selection, text model and wheel handlers.
    entry='Scripts/Shared/Pages/Dialogs/TextInputPage.lua'
    t=sub((stock/entry).read_text(),'function TextInputPage:makeLabelRow(characters, id)', '''local UDKey = NI.UTILS.Symbol("udkey")
function TextInputPage:makeLabelRow(characters, id)''')
    at='        row[i]:setEnabled(true)'
    t=sub(t,at,'''        local code=characters:byte(i)
        if code>=32 and code<=126 then row[i]:setAttribute(UDKey,"g"..(code-32)) end
'''+at)
    at='    self.LeftLabel:setText(Message)'
    t=sub(t,at,at+'\n    self.udTitle=Message')
    at='    self.TextBox:setText(Text .. "|")'
    t=sub(t,at,at+'''
    if self.IsVisible and self.udRefresh and not self.IsPasswordMode then self.udRefresh(self) end''')
    # The file-name layout has only four keys on its last row. Move
    # the native highlight with the selection when switching layouts.
    at='function TextInputPage:setKeyboard(Index)'
    t=sub(t,at,at+'''
    if self.CurrentRow and self.InputLabels then self:updateSelection(false) end''')
    at='    self.InputLabels = self.Keyboard[2]'
    t=sub(t,at,at+'''
    if self.CurrentRow then
        self.CurrentColumn=math.min(self.CurrentColumn,#self.InputLabels[self.CurrentRow])
        self:updateSelection(true)
    end''')
    files[entry]=t.encode()
    modal='Scripts/Shared/Pages/Dialogs/ModalDialogPage.lua'
    at='    self.RightLabel:setText(Message)'
    files[modal]=sub((stock/modal).read_text(),at,at+'\n    self.udTitle,self.udMessage=Title,Message').encode()
    mx='Scripts/Maschine/Components/MixerVector.lua'
    t=sub((stock/mx).read_text(),'function(MixerBar, Index) MixerVector.loadItem(MixerBar, ItemStateFunc(self.Page, Index)) end','''function(MixerBar, Index)
            local s=ItemStateFunc(self.Page, Index)
            self.udState=self.udState or {}
            local stored=self.udState[Index] or {}
            self.udState[Index]=s and stored or nil
            if s then
                stored.Visible,stored.IsAdd,stored.NameShort,stored.NameLong=s.Visible,s.IsAdd,s.NameShort,s.NameLong
                stored.Muted,stored.Focused,stored.Color,stored.ControlsVisible=s.Muted,s.Focused,s.Color,s.ControlsVisible
            end
            self.udRevision=(self.udRevision or 0)+1
            MixerVector.loadItem(MixerBar, s)
            if s and s.Visible then
                local ctx=self.Page.Screen.ud816
                local builtin=ctx and ctx.blocked or false
                local a,b=s.NameShort,s.NameLong
                MixerBar:getNameShort():setVisible(builtin or not a or a=="" or a:find("[^ -~]")~=nil)
                MixerBar:getNameLong():setVisible(builtin or not b or b=="" or b:find("[^ -~]")~=nil)
                if s.ControlsVisible then
                    local label=MixerBar:getValueLabel()
                    label:setVisible(builtin)
                    if builtin then MixerBar:getHeadRoom():setVisible(true) end
                    if ctx and ctx.valueChanged and not builtin and not ctx.refreshing then
                        local ok,err=pcall(ctx.valueChanged,self,Index,label,s)
                        if not ok then
                            ctx.valueChanged=nil
                            label:setVisible(true)
                            print("UD816 mixer callback "..tostring(err))
                        end
                    end
                end
            end
        end''')
    files[mx]=t.encode()
    grid='Scripts/Maschine/MaschineStudio/Screens/ScreenWithGridStudio.lua'
    t=(stock/grid).read_text()
    for name,key in [('GroupButton','NameLong'),('PadButton','Label')]:
        at=name+'.'+key+':setText(Text)'
        t=sub(t,at,at+'\n        '+name+'.udText=Text or ""\n        '+name+'.udFocus=Focused and Enabled')
    for prefix,at in [('Button','ColorPaletteHelper.setGroupColor(Button, ColorIndex)'),('PadButton','ColorPaletteHelper.setSoundColor(PadButton, Index, self.DisplayGroup)')]:
        t=sub(t,at,prefix+'.udInk=('+at+' or -1)+1')
    t=sub(t,'            Pad.Label = NI.GUI.insertMultilineTextEdit', '            Pad.udGridCell=true\n            Pad.Label = NI.GUI.insertMultilineTextEdit')
    files[grid]=t.encode()
    br='Scripts/Shared/Helpers/BrowseHelper.lua'
    t=sub((stock/br).read_text(),'function BrowseHelper.loadResultItem(ResultListItem, Index)','function BrowseHelper.loadResultItem(ResultListItem, Index, Bitmap)')
    t=sub(t,'    BrowseHelper.loadResultItemFields(ResultListItem, Fields)' ,'''    BrowseHelper.loadResultItemFields(ResultListItem, Fields)
    if type(Bitmap)=="boolean" then
        local title=Fields.Name or ""
        ResultListItem:getTextLabel():setVisible(not Bitmap or title=="" or title:find("[^ -~]")~=nil)
    end''')
    files[br]=t.encode()
    browse='Scripts/Shared/Pages/BrowsePageColorDisplayBase.lua'
    t=sub((stock/browse).read_text(),'BrowseHelper.setupResultItem, BrowseHelper.loadResultItem)', '''BrowseHelper.setupResultItem, function(item,index)
            local ctx=self.Screen and self.Screen.ud816
            BrowseHelper.loadResultItem(item,index,not ctx or not (ctx.skipList or ctx.blocked))
            self.udResultsRevision=(self.udResultsRevision or 0)+1
        end)''')
    t=sub(t,'            Label:setVisible(true)','''            local title=ShortName or Name or ""
            local ctx=self.Screen and self.Screen.ud816
            local mapped=not title:find("[^ -~]") and not (ctx and (ctx.blocked or ctx.skipList))
            Label:setVisible(not mapped)
            self.udProducts=self.udProducts or {}
            self.udProducts[ProductIndex%24]={id=ProductIndex,title=title,name=Name,selected=Selected}''')
    t=sub(t,'            self.ProductList:setItemOffset(VectorOffset)','            self.ProductList:setItemOffset(VectorOffset,0,0)')
    t=sub(t,'            self.ProductList:setItemOffset(ProductListOffset)','            self.ProductList:setItemOffset(ProductListOffset,0,0)')
    # Paint at event boundaries. Both bank and result helpers can be called
    # inside the same forced refresh, before the final selection is known.
    at='    PageMaschine.updateScreens(self, ForceUpdate)'
    t=sub(t,at,at+'''
    if ForceUpdate and self.udRefresh and self.IsVisible then self.udRefresh(self) end''')
    for fn in ('shiftProductItem','showTagBrowser','onDB3ModelChanged','onLeftRightButton'):
        start=t.index('function BrowsePageColorDisplayBase:'+fn+'(')
        end=t.index('\nend\n',start)
        t=t[:end]+'\n    if self.udRefresh and self.IsVisible then self.udRefresh(self) end'+t[end:]
    for event in ('onDB3ModelChanged(Model)', 'showTagBrowser(Show, FocusCap)', 'updateTypeParams()'):
        at='function BrowsePageColorDisplayBase:'+event
        t=sub(t,at,at+'\n    self.udTagRevision=(self.udTagRevision or 0)+1')
    files[browse]=t.encode()
    ss='Scripts/Shared/Components/ScreenMaschineStudio.lua'
    at='function ScreenMaschineStudio:addParameterBar(ParentBar)'
    t=sub((stock/ss).read_text(),at,at+' '+'''
    self.udParamBars=self.udParamBars or {}
    table.insert(self.udParamBars,ParentBar)''')
    files[ss]=t.encode()
    palettehelper='Scripts/Shared/Helpers/ColorPaletteHelper.lua'
    t=(stock/palettehelper).read_text()
    t=re.sub(r'    Widget:setPaletteColorIndex\(([^\n]+)\)',r'''    Widget:setPaletteColorIndex(\1)
    if Widget.udGridCell then Widget.udInk=\1 end''',t)
    files[palettehelper]=t.encode()
    t=(stock/sc).read_text()
    t=sub(t,'    local Size = #Text\n\n    while Index <= Size do','''    local Size = #Text
    local header={parent=ParentBar,bar=ButtonBar,list={}}
    self.udHeaders=self.udHeaders or {}
    table.insert(self.udHeaders,header)

    while Index <= Size do''')
    t=sub(t,'            self.Arrows[#self.Arrows+1] = Arrow','''            self.Arrows[#self.Arrows+1] = Arrow
            table.insert(header.list,{w=Arrow.Left,arrow=Arrow,x=(Index-1)*120})
            table.insert(header.list,{w=Arrow.Right,x=Index*120})''')
    t=sub(t,'            self.ScreenButton[#self.ScreenButton + 1] = Button','''            self.ScreenButton[#self.ScreenButton + 1] = Button
            table.insert(header.list,{w=Button,x=(Index-1)*120})''')
    files[sc]=t.encode()
    t=(stock/info).read_text()
    t=sub(t,'    InfoBarBase.__init(self, Controller, ParentBar)','    InfoBarBase.__init(self, Controller, ParentBar)\n    self.udBar=ParentBar')
    t=sub(t,'    self.GroupSoundName:setPaletteColorIndex(ColorIndex)','    self.udName=ColorIndex\n    self.GroupSoundName:setPaletteColorIndex(ColorIndex)')
    t=sub(t,'    Label:setPaletteColorIndex(ColorIndex)','    self.udScene=ColorIndex\n    Label:setPaletteColorIndex(ColorIndex)')
    t=re.sub(r'self.LabelValue:setPaletteColorIndex\((\w+)\)',r'self.udValue=\1; self.LabelValue:setPaletteColorIndex(\1)',t)
    # This method is the sole writer of the CPU widgets after initialization.
    # Preserve the native sample cadence, including forced updates, visibility
    # changes between samples and the alternating warning.
    t=sub(t,'    self.CPUTitle:setActive(self.ShowCPUMeter)\n','')
    at='    self.CPUValue:setText(self.CPULevelString)'
    t=sub(t,at,'''    if not ForceUpdate and self.udShown==self.ShowCPUMeter and
        self.udWarning==self.CPUShowWarning and self.udLevel==self.CPULevelString then
        return
    end
    self.udShown,self.udWarning,self.udLevel=self.ShowCPUMeter,self.CPUShowWarning,self.CPULevelString
    self.CPUTitle:setActive(self.ShowCPUMeter)
'''+at)
    at='    self.CPUValue:setActive(self.ShowCPUMeter and not self.CPUShowWarning)'
    t=sub(t,at,at+'''
    if self.udCPU then
        local ok,err=pcall(self.udCPU,self)
        if not ok then self.udCPU=nil print("UD816 CPU widget "..tostring(err)) end
    end''')
    files[info]=t.encode()
    t=(stock/css).read_text()+'\n// Terminus 8x16\n'
    palette=(stock/'stylesheets/Shared/HW/MaschineStudio/Colors.txt').read_text()
    colors={int(i):'%02x%02x%02x'%(int(r),int(g),int(b)) for i,r,g,b in re.findall(r'@define\s+\$color(\d+)\s+rgb\(\s*(\d+),\s*(\d+),\s*(\d+)\)',palette)}
    colors.update({17:'e6e6e6',18:'000000',19:'999999',20:'404040'})
    assert sorted(colors)==list(range(21))
    t+='Label.UD816Glyph { width: 8; height: 16; margin: 0; outer-margin: 0; background-color: no; z-index: 18; }\n'
    for k,color in colors.items():
        name='Maschine/HW/MH1071/UD816/c%d.png'%k
        files['pictures/'+name]=make(color,approved.get('pictures/'+name))
        t+='Label.UD816Glyph[udink=c%d] { width: 8; image: url("%s"); animations: %d; }\n'%(k,name,len(chars))
    lookup,styles=build_words(files,colors,approved)
    files[ctrl]=sub(files[ctrl].decode(),'    local words={}',lookup).encode()
    t+=styles
    title='Maschine/HW/MH1071/UD816/title.png'
    files['pictures/'+title]=make('ffffff',approved.get('pictures/'+title),scale=2)
    t+=f'Label.UD816Title {{ width: 16; height: 32; margin: 0; outer-margin: 0; background-color: no; z-index: 18; image: url("{title}"); animations: {len(chars)}; }}\n'
    for k in range(len(chars)):
        t+=f'Label.UD816Glyph[udframe=g{k}], Label.UD816Title[udframe=g{k}] {{ animation-index: {k}; }}\n'
    for device in ('Studio','MK3'):
        for external in ('true','false'):
            t+=f'Bar#ControlPage{device}ScreenRight Label#SoundInfo[IsExternalModule={external}][HasText=true][udmask=on] {{ foreground-color: no; }}\n'
    t+='Button#Button7[FavoritesFilter=false][udmask=on] { foreground-color: no; }\n'
    for suffix in ('',':selected'):
        t+='Vector<Label>#GroupList[udgroup=on] Label.GroupListItem'+suffix+' { foreground-color-palette: no; foreground-color: no; }\n'
    for sel in ['Bar#SettingsPageScreenRight Label#WiFiStatus','Label.PatternInfoBar','Label#PatternInfoBar','Label.ParameterGroupName[span=pages]','Button','Label','Bar#ButtonBar Button','Bar#ButtonBar Bar.ArrowOn Label.ArrowLabel','Bar#InfoBar Label','Label.ParameterGroupName','Label.ParameterName','Label.ParameterValue','Label.ParameterValueUnit','Label.BrowserParam']+['Button.'+x for x in ('HeadButton','HeadTabCenter','HeadTabLeft','HeadTabRight','HeadFixed','HeadPin','HeadPinTabLeft','HeadPinTabRight','PreviousButton','NextButton')]+['Bar#InfoBar Label#InfoBar'+x for x in ('Number','Name','Transport','CPUValue','CPUTitle','LabelValue','LabelTitle')]:
        t+=sel+'[udmask=on], '+sel+'[udmask=on]:selected { foreground-color-palette: no; foreground-color: no; }\n'
    for side in ('Left','Right'):
        for i in range(1,5):
            sel='Bar#BrowsePageStudioScreen'+side+' Bar.BrowserParamBar Label#Label'+str(i)+'[udmask=on]'
            t+=sel+', '+sel+':selected { foreground-color-palette: no; foreground-color: no; }\n'
    for mode in ('true','false'):
        t+='Bar#BrowsePageStudio Bar.BrowserParamBar Label[all='+mode+'][udmask=on] { foreground-color-palette: no; foreground-color: no; }\n'
        t+='Label.BrowserParam[UseBrackets='+mode+'][udmask=on]:selected { foreground-color-palette: no; foreground-color: no; }\n'
    t+='Bar.BrowserParamBar Label#Label4[udmask=on] { foreground-color-palette: no; foreground-color: no; }\n'
    t+='''Label.UD816Band { width: 231; height: 21; background-color: rgb(255,255,255); z-index: 15; }
Label.UD816Tag { height: 21; margin: 0; outer-margin: 0; background-color: rgb(255,255,255); z-index: 15; }
Label.UD816TagsBG { width: 480; height: 196; margin: 0; outer-margin: 0; background-color: rgb(0,0,0); z-index: 14; }
Label.UD816RecentBG { width: 240; height: 236; margin: 0; outer-margin: 0; background-color: rgb(0,0,0); z-index: 14; }
Label.UD816Thumb { width: 2; height: 8; background-color: rgb(255,255,255); z-index: 15; }
Bar#CapacitiveOverlayFrame { background-color: rgb(0,0,0); }
Vector<Label>#CapacitiveListVector Bar#widgets { background-color: rgb(0,0,0); }
'''
    # NI resets setWidth/setHeight to style dimensions at layout time.
    for cells in range(2,58):
        t+=f'Label.UD816Tag[udsize=w{cells}] {{ width: {cells*8}; }}\n'
    for h in range(8,205,4):
        t+=f'Label.UD816Thumb[udsize=h{h}] {{ height: {h}; }}\n'
    # Match the full native selector including focus and mute modifiers.
    # Keep backgrounds, add buttons, borders, progress bars and text edits.
    idea=(stock/'stylesheets/Shared/HW/MaschineStudio/IdeaSpace.txt').read_text()
    for sel in dict.fromkeys(re.findall(r'^Bar#IdeaSpace[^\n{,]*',idea,re.M)):
        if '[IdeaSpace=false]' in sel:continue
        if 'm_sceneList' in sel and (' Button' in sel or '::Button' in sel):attr='udscene'
        elif 'm_groupPatterns' in sel and '[Empty=false]' in sel:attr='udpattern'
        elif 'm_groupList' in sel and ('Button#m_label' in sel or 'Label#m_name' in sel):attr='udgroup'
        else:continue
        t+=sel.replace('Bar#IdeaSpace','Bar#IdeaSpace['+attr+'=on]')+' { foreground-color-palette: no; foreground-color: no; }\n'
    keys='Maschine/HW/MH1071/UD816/keys.png'
    files['pictures/'+keys]=keyboard(approved.get('pictures/'+keys))
    # One padded 8x16 frame per ASCII key. The 26-key rows span 468 pixels.
    t+='''
Bar.TextInputKeyboardLine { outer-margin-left: 6; outer-margin-right: 6; spacing: 0; }
Label.TextInputLetter { width: 18; height: 20; margin: 0; outer-margin: 0; outer-margin-top: 2; }
Label.TextInputLetter:selected { background-border-color: rgb(255,255,255); }
Bar#TextInputPageScreenRight Label#TextField[udmask=on],
Bar#TextInputPageScreenLeft MultilineLabel#LabelLeft[udmask=on],
Bar#SaveDialogPageStudioScreenLeft MultilineLabel#LabelLeft[udmask=on],
Bar#SaveDialogPageStudioScreenRight MultilineLabel#LabelRight[udmask=on],
Bar#ModalDialogPageScreenLeft MultilineLabel#LabelLeft[udmask=on],
Bar#ModalDialogPageScreenRight MultilineLabel#LabelRight[udmask=on],
Bar#KeyboardModePageMK3ScreenLeft Bar#StudioDisplayBar Label#UserChordInfoLabel[udmask=on] { foreground-color: no; }
'''
    for code in range(95):
        t+=f'Label.TextInputLetter[udkey=g{code}] {{ foreground-color: no; image: url("{keys}"); animations: 95; animation-index: {code}; }}\n'
    files[css]=t.encode()
    for name,data in files.items():
        if name.endswith('.lua') and shutil.which('luac'):sp.run(['luac','-p','-'],input=data,check=True)
    return files
