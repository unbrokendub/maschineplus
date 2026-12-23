-- Simulate native vector recycling and the two controller updates that
-- previously showed the original value between frames.
local function read(path)
    local f=assert(io.open(path))
    local data=f:read('a')
    f:close()
    return data
end
local s=dofile("test_source.lua")
local render
local function widget(value)
    return {
        value=value,
        getText=function(self) return self.value end,
        setWidth=function(self,w) self.width=w end,setHeight=function(self,h) self.height=h end,getWidth=function(self) return self.width or 120 end,
        isVisible=function(self) return self.visible~=false end,
        isActive=function(self) return true end,
        setVisible=function(self,v) self.visible=v end,
        setAttribute=function(self,k,v) self[k]=v end,
        setPos=function(self,x,y) self.x,self.y=x,y end,
        setAlign=function() end,style=function(self,_,s) self.styleName=s end,setNoAlign=function() end,
        getOuterMargin=function() return {getTop=function()return 9 end} end,
        getNumFullyVisibleItems=function() return 8 end,
        setItemOffset=function(self,first) self.first=first end
    }
end
local cells=0
NI={UTILS={Symbol=function(x) return x end},GUI={insertLabel=function() cells=cells+1 return widget() end}}
render=assert(load(s..'\nreturn UD816'))()
local list=widget()
local overlay={FrameWidget=widget(),VectorWidget=widget(),MaxItems=5,CachedFocusItem=0,VectorItemHeight=26,
    Data={{CachedStrings={'Classic','Punch','Deep','Tube','Warm','808','909','Sharp'}}},getFocusCap=function() return 1 end}
for i=0,7 do
    overlay.CachedFocusItem=i
    render.dropdown(overlay)
    local ctx=overlay.ud816
    assert(not ctx.blocked)
    for j=0,4 do
        local row=ctx.rows[ctx.virtual[j]]
        local id=math.max(0,math.min(3,i-2))+j
        assert(row.value==overlay.Data[1].CachedStrings[id+1] and row.y==11+j*26 and row.ink==(id==i and 18 or 0))
    end
end
overlay.Data[1].CachedStrings={'A','B'}
overlay.CachedFocusItem=1
render.dropdown(overlay)
assert(overlay.ud816.rows[overlay.ud816.virtual[3]].used==0)
local page={Name='ModulePageStudio',ResultList=list,Screen={ScreenLeft=widget(),ScreenRight=widget()}}
local index=0
ModuleHelper={getSelectedFormat=function()return 1 end,getCurrentVendor=function()return 1 end,getCurrentType=function()return 0 end,getResultListSize=function()return 21 end,getCurrentModuleIndex=function() return index end,
    moduleNameAt=function(i) return 'VST '..i end}
for i=0,20 do
    index=i
    render.update(page)
    local ctx=page.udList
    assert(not ctx.blocked and not page.Screen.ud816.blocked)
    assert(ctx.band.y==ctx.rows[ctx.virtual[i-ctx.first]].y-3 and not list.visible)
    assert(ctx.rows[ctx.virtual[i-ctx.first]].value=='VST '..i)
    assert(ctx.rows[ctx.virtual[i-ctx.first]].ink==18)
end
local bar={name=widget('1'),long=widget('Kick'),value=widget('-2.2 dB'),peak=widget('-inf'),
    getNameShort=function(self) return self.name end,getNameLong=function(self)return self.long end,
    getValueLabel=function(self)return self.value end,getHeadRoom=function(self)return self.peak end,
    getIsClipping=function()return false end}
local function vector(item)
    return {getOffset=function() return 0 end,getAt=function()return item end,setAlign=function()end,
        udState={[0]={NameShort='1',NameLong='Kick',Color=1,Visible=true,ControlsVisible=true,Focused=true}}}
end
local mixer={Name='MixerPageStudio',GroupVector=vector(setmetatable({name=widget(),long=widget()},{__index=bar})),SoundVector=vector(bar),isShowingSounds=function()return true end,Screen={RootBar=widget()},EncoderMode=0}
render.update(mixer)
local ctx=mixer.Screen.ud816
assert(not ctx.blocked)
for i=1,1000 do
    local v=mixer.SoundVector
    local value=i%2==1 and ('L '..i..'%') or ('−'..i..'.1 dB')
    bar.value.value=value
    ctx.valueChanged(v,0,bar.value,v.udState[0])
    assert(ctx.rows[ctx.keys.S0value].value==(value:gsub('−','-')))
    assert(not bar.value.visible)
end
mixer.EncoderMode=1
bar.value.value='◀ 32%'
render.update(mixer)
assert(ctx.rows[ctx.keys.S0value].value=='L 32%')
print('Verified touch menus, instrument banks, 1000 mixer changes and pan',cells)
local focus,cap,count,multi=2,5,50,false
local tags={
   getActiveAttributeCount=function(self,i)return i==0 and count or 4 end,
   getAttributeSelectionCount=function(self,i)return multi and 2 or 1 end,
   getActiveIndexOfFocusAttribute=function(self,i)return i==0 and focus or 1 end,
   getActiveAttributeName=function(self,i,j)return 'Group_'..i..'_'..j end}
App={getDatabaseFrontend=function()return {getBrowserModel=function() return {getAttributesModel=function()return tags end} end} end}
NI.DB3={FILE_TYPE_INSTRUMENT=1,FILE_TYPE_EFFECT=2}
BrowseHelper={getFileType=function()return 1 end}
local tab={Name="BrowsePageStudio",Screen={ScreenLeft=widget(),ScreenRight={DisplayBar=widget()}},
 Controller={CapacitiveList={getFocusCap=function()return cap end}},CapacitiveTagBrowser=widget(),isShowingTagBrowser=function()return true end}
for f=0,49 do
    focus=f
    render.update(tab)
    local c=tab.udTags
    assert(c.visible and not c.blocked and not tab.CapacitiveTagBrowser.visible)
    assert(c.bands.bg.visible)
    local found=false
    for _,row in pairs(c.rows) do
        if row.value=='Group_0_'..focus and row.ink==18 then
            assert(c.bands[0].y==row.y-3)
            assert(c.bands[0].x==row.x-4 and c.bands[0].udsize=='w'..(#row.value+1))
            found=true
        end
    end
    assert(found)
end
cap=7
render.update(tab)
assert(tab.udTags.bands[2].visible and not tab.udTags.bands[0].visible)
multi=true
render.update(tab)
assert(tab.CapacitiveTagBrowser.visible)
multi=false
render.update(tab)
tab.isShowingTagBrowser=function()return false end
render.update(tab)
assert(not tab.udTags.visible)
for _,b in pairs(tab.udTags.bands) do assert(not b.visible) end
print('Verified tag wrapping, scrolling, selection, modes and multi-select fallback')
local size,which,unsupported=12,0,false
NI.APP={getRecentFilesSize=function()return size end,getRecentFilenameAt=function(i)
    assert(i>=0 and i<size)
    return unsupported and "café" or "File "..i
end}
local files={Name="FilePageMK3",Screen={ScreenLeft=widget(),ScreenRight=widget()},RecentFiles=widget()}
files.RecentFiles.getFocusItem=function()return which end
for _,n in ipairs({1,7,8,9,10,40,9,3}) do
    size=n
    for i=0,2*n-2 do
        which=math.min(i,2*n-2-i)
        render.update(files)
        local c=files.udList
        assert(not c.blocked and c.background.visible and files.RecentFiles:isVisible())
        local row=(c.band.y-44)//26
        local selected=c.rows[c.virtual[row]]
        assert(selected.ink==18 and selected.value=="File "..which and selected.y==c.band.y+3)
        assert(c.thumb.visible==(n>8))
        local used=0
        for _,r in pairs(c.rows) do if r.used>0 then used=used+1 end end
        assert(used==math.min(8,n))
    end
end
for _,mode in ipairs({"unicode","hidden","empty"}) do
    unsupported=mode=="unicode"
    files.RecentFiles:setVisible(mode~="hidden")
    if mode=="empty" then size=0 end
    render.update(files)
    local c=files.udList
    assert(not c.blocked and not c.background.visible and not c.thumb.visible and not c.band.visible)
    assert(files.RecentFiles:isVisible()==(mode~="hidden"))
    for _,r in pairs(c.rows) do assert(r.used==0) end
end
print("Verified recent files from 0 to 40 entries, both directions, hide and fallback")
local function param(v) return {getValue=function()return v end} end
local function obj(v)
    return {getNameParameter=function()return param(v) end,getColorParameter=function()return param(1) end}
end
local groupCount,patternCount,sceneCount=8,8,8
local testGroup,sceneName="Group A1","Scene "
local patterns={size=function()return patternCount end,find=function(_,i)return obj("Pattern "..(i+1)) end}
local groups={size=function()return groupCount end,at=function(_,i)
    assert(i>=0 and i<groupCount)
    local g=obj("G")
    g.getDisplayName=function()return testGroup end
    g.getMuteParameter=function()return param(false)end
    g.getPatterns=function()return patterns end
    return g
end}
local scenes={size=function()return sceneCount end,at=function(_,i)
    assert(i>=0 and i<sceneCount)
    return obj(sceneName..(i+1))
end}
local song={getScenes=function()return scenes end,getGroups=function()return groups end}
NI.DATA={StateHelper={getFocusSong=function()return song end,getFocusGroupIndex=function()return 0 end},
    Group={getLabel=function(i)return string.char(65+i).."1" end}}
ScenePatternHelper={isIdeaSpace=function()return true end}
local ide={Name="ArrangerPageIdeaSpaceStudio",Screen={ScreenLeft=widget(),ScreenRight=widget(),RootBar=widget()},
    IdeaSpace=widget(),ScreenButtonsBar=widget(),GroupBank=0,getSceneBank=function()return 0 end}
ide.ScreenButtonsBar:setVisible(false)
render.update(ide)
local a=ide.udArranger
assert(a and not a.blocked and a.scenes and a.groups and a.patterns)
assert(a.rows[a.virtual[64]].value=="Pattern 8" and a.rows[a.virtual[64]].y==207)
assert(a.rows[a.virtual.scene7].value=="Scene 8" and a.rows[a.virtual.gid0].ink==18)
patternCount=9
ide.ScreenButtonsBar:setVisible(true)
render.update(ide)
assert(not a.scenes and a.groups and not a.patterns and a.rows[a.virtual[64]].used==0)
testGroup="é"
patternCount=1
render.update(ide)
assert(not a.groups and a.patterns and a.rows[a.virtual.gid0].used==0)
local label=widget("SET ★")
label.getStyle=function()return "HeadButton" end
label.isSelected=function()return false end
label.isEnabled=function()return true end
local sec={Name="ArrangerPageSectionsStudio",Screen={ScreenLeft=widget(),ScreenRight=widget(),
    udHeaders={{bar=widget(),parent=widget(),list={{w=label,x=240}}}}},GroupList=widget()}
sec.GroupList.getItemOffset=function()return 0 end
render.update(sec)
local row=sec.Screen.ud816.rows[label]
assert(sec.udArranger.groups and row.ink==17 and row.used==5 and row.cells[5].label.udframe=="g95")
assert(row.x==280)
print("Verified Ideas grid, shift, scrolling fallback, sections and SET star")
-- Load only the generated entry point, with the NI base class simulated.
local source=read('state/release/Scripts/Shared/Pages/PageMaschine.lua')
local hook=assert(source:match('function PageMaschine:onShow%(Show%).-\nend\n'))
local child={Screen={ScreenLeft=widget(),ScreenRight=widget()},Name="TestFirstFrame"}
local touched=0
child.Controller={udPaint=function(self)
    assert(self==child and self.shown)
    touched=touched+1
    render.update(self)
end}
local stub={PageMaschine={},Page={onShow=function(self,show)self.shown=show end},
    NHLController={isExternalAccessibilityRunning=function()return false end},pcall=pcall,print=error,tostring=tostring}
assert(load(hook,"onShow","t",stub))()
stub.PageMaschine.onShow(child,true)
assert(touched==1 and child.Screen.ud816.tick==1)
stub.PageMaschine.onShow(child,false)
assert(touched==1 and not child.shown)
print("Verified first paint before onShow returns, with no timer")

-- Reproduce the two alternating states from a CPU overload capture.
local info={udBar=widget(),GroupSoundName=widget("Kick"),GroupSoundNumber=widget("2"),
    CPUTitle=widget("CPU"),CPUValue=widget("96%"),CPUWarningIcon=widget(),
    LabelValue=widget("127.00"),LabelTitle=widget("BPM"),Transport=widget("Scene 1")}
local control={Name="ControlPageMK3",Screen={ScreenLeft={InfoBar=info,DisplayBar=widget()},ScreenRight=widget()}}
local prior
for i=1,100 do
    local warning=i%2==1
    info.CPUWarningIcon:setVisible(warning)
    info.CPUValue:setVisible(not warning)
    if info.udCPU then
        info:udCPU()
        local before=control.Screen.ud816.rows[info.CPUValue]
        assert((before and before.used>0 or false)==not warning)
    end
    render.update(control)
    local c=control.Screen.ud816
    assert(not c.blocked)
    for _,w in ipairs({info.GroupSoundName,info.GroupSoundNumber,info.CPUTitle,info.LabelValue,info.LabelTitle,info.Transport}) do
        assert(c.rows[w].used>0 and w.udmask=="on")
    end
    local cpu=c.rows[info.CPUTitle]
    assert(not prior or cpu.x==prior)
    prior=cpu.x
    assert((c.rows[info.CPUValue] and c.rows[info.CPUValue].used>0 or false)==not warning)
end
print("Verified 100 CPU warning transitions without unmasking the status bar")

local generated=read("state/release/Scripts/Maschine/MaschineStudio/MaschineStudioController.lua")
local hooks=assert(generated:match("    local stack=self.SharedObjects.SlotStack.-return changed\n    end"))
local items={"Kick","Filter","Maximizer","Beat Delay","Bite"}
local slotFocus=0
NI.DATA.ModuleInfo={ID_PLUGINHOST=99}
local hostIndex=-1
local chain={size=function()return #items end,at=function(self,i)
    return {name=items[i+1],getModule=function()
        return {getInfo=function()return {getId=function()return i==hostIndex and 99 or 1 end} end}
    end,getActiveParameter=function()return param(i~=3)end}
end}
NI.DATA.StateHelper.getFocusChainSlots=function()return chain end
NI.DATA.StateHelper.getFocusSlotIndex=function()return slotFocus end
NI.DATA.SlotAlgorithms={getDisplayName=function(s)return s.name end}
ChainHelper={getShortName=function(s,name)return name end}
MaschineHelper={isShowingPlugins=function()return true end}
NPOS=-1
local vector=widget()
vector.forceAlign=function()end
local pictureReads=0
local stack={PluginList=vector,update=function()return true end,listLoad=function()end,
    getPluginPicture=function(self,i)pictureReads=pictureReads+1 return {getWidth=function()return items[i+1]=="Poly Synth" and 195 or 126 end}end}
control.SlotStack=stack
assert(load("return function(self) "..hooks.." end"))()({SharedObjects={SlotStack=stack}})
for _,name in ipairs({"Bite","Poly Synth","Bite"}) do
    items[5]=name
    for _,i in ipairs({0,1,2,3,4,-1,4,0}) do
        slotFocus=i
        stack:update(true)
        render.update(control)
        local c=control.Screen.ud816
        assert(not stack.udFailed and not c.blocked)
        local width=name=="Poly Synth" and 240 or 160
        assert(stack:listItemLength(0)==width and vector.first==stack.udFirst)
        for col=0,2 do
            local idx=vector.first+col
            local row=c.rows[c.virtual["slot"..col]]
            if col<480/width and items[idx+1] then
                assert(row.value==items[idx+1] and row.x==col*width+29)
                assert(row.ink==(idx==3 and 20 or idx==slotFocus and 0 or 19))
            else assert(not row or row.used==0) end
        end
    end
end
print("Verified long plug-in chains, focus, bypass, end slot and wide thumbnails")

-- Scrolling an unchanged chain must not ask the picture manager to measure
-- all internal modules again. Hosted artwork is deliberately not reused.
pictureReads=0
for i=1,1000 do slotFocus=i%5 stack:update(i%2==0) end
assert(pictureReads==0 and not stack.udFailed)
hostIndex=2
stack:update(false)
assert(pictureReads==1)
stack:update(true)
assert(pictureReads==2)
hostIndex=-1
items[5]="Poly Synth"
stack:update(false)
assert(stack.udWidth==240)
items[5]=nil
stack:update(false)
assert(stack.udWidth==160 and not stack.udNames[4] and not stack.udPictures[4])
print("Verified picture reuse, hosted artwork and chain shrink")

-- Run the generated right-display hooks against the original column layout.
do
    local src=read("state/release/Scripts/Shared/Pages/ControlPageStudio.lua")
    local function method(name)
        return assert(src:match("function ControlPageStudio:"..name.."%([^\n]*%).-\nend\n"))
    end
    local id,title,plugins,reads=1,"Kick",true,0
    local function noop() end
    local env=setmetatable({
        ControlPageStudio={}, getApplyButtonState=function()return false end,
        MaschineHelper={isShowingPlugins=function()return plugins end},
        SlotStackStudio={getPluginInfo=function()return id,title,"preset" end},
        App={getWorkspace=function()return {getModulesVisibleParameter=noop} end},
        ResourceHelper={getLogo=function()reads=reads+1 return "" end,getColor=noop}
    },{__index=_G})
    assert(load(method("getFocusPluginLogoAndColor")..method("updateRightDisplay"),"control","t",env))()
    local bg={resetPicture=noop,resetBGColor=noop,setBGColor=noop,
        getStringProperty=function()return "no" end,getColorProperty=noop,
        setPicture=function(self,pic) self.picture=pic end}
    local p=setmetatable({Controller={udModuleTitle=render.moduleTitle},
        PluginBG=bg,PluginBar=widget(),SlotStack={update=function() return true end},
        PluginName={setText=function(self,s)self.value=s end},
        getFocusChannelLogo=function()return "channel" end},{__index=env.ControlPageStudio})
    local function row(i)
        local ctx=p.udTitleRows
        return ctx.rows[ctx.virtual[i]]
    end
    p:updateRightDisplay(true)
    assert(p.PluginName.value=="" and row(1).value=="KICK" and row(1).y==56)
    assert(row(1).cells[1].label.styleName=="UD816Title")
    assert(row(1).cells[1].label.x==88 and row(1).cells[4].label.x==136)
    id,title=99,"Transient Master"
    p:updateRightDisplay(true)
    assert(row(1).value=="TRANSIENT" and row(2).value=="MASTER" and row(2).y==72)
    title=string.rep("a",42)
    p:updateRightDisplay(true)
    assert(row(3).used==14 and row(3).x==8 and row(3).y==88)
    local peak=cells
    for i=1,1000 do
        title=i%2==0 and "Bite" or "Transient Master"
        p:updateRightDisplay(false)
    end
    assert(cells==peak and reads==0 and row(1).value=="BITE" and row(2).used==0 and row(3).used==0)
    plugins=false
    p:updateRightDisplay(true)
    assert(bg.picture=="channel" and row(1).used==0)
    -- GROOVE to another page and back to PLUG-IN must reactivate the title
    -- pane even if NI resets its shared-editor flag during onShow(true).
    do
        local function setActive(w,active)w.active=active end
        local display={setFlex=function(w,child)w.flex=child end}
        p.Screen={ScreenLeft={DisplayBar={setFlex=noop}},ScreenRight={DisplayBar=display}}
        p.ArrangerOV={Editor={setActive=setActive},insertInto=noop,setOverview=noop,update=noop}
        p.PatternInfoBar={setActive=setActive}
        p.SoundInfoLabel={setActive=setActive}
        p.PluginBG.setActive,p.PluginBar.setActive=setActive,setActive
        p.SlotStack.insertInto,p.hidePresets=noop,noop
        env.NHLController={setEncoderMode=noop}
        env.NI={HW={FEATURE={}},DATA=NI.DATA}
        env.LEDHelper={setLEDState=noop}
        env.EventsHelper={updatePatternInfoBar=noop}
        env.PageMaschine={onShow=function(page,show)if show then page:updateRightDisplay(true) end end}
        local active=assert(src:match("local function setChannelIconActive.-\nend\n"))
        assert(load(active..method("udLeaveGroove")..method("onShow")..method("updateRightDisplay"),"groove","t",env))()
        env.getApplyButtonState=function()return true end
        p:updateRightDisplay(true)
        assert(p.GrooveOverviewVisible and not p.PluginBar.active)
        p:onShow(false)
        assert(not p.ArrangerOV.Editor.active and not p.PatternInfoBar.active)
        env.getApplyButtonState=function()return false end
        plugins=true
        p:onShow(true)
        assert(p.PluginBar.active and display.flex==p.PluginBar and row(1).value=="BITE")
        print("Verified the title pane after leaving GROOVE through another page")
    end
    plugins=true
    for _,native in ipairs({"Réverb",string.rep("a",43),""}) do
        title=native
        p:updateRightDisplay(true)
        assert(p.PluginName.value==native and row(1).used==0)
    end
    assert(reads==3)
    id,title=nil,""
    p:updateRightDisplay(true)
    assert(row(1).used==0 and p.PluginName.value=="")
    id,title=99,"Bite"
    row(1).cells[1].label.setAttribute=function() error("simulated title failure") end
    row(1).cells[1].code=nil
    p:updateRightDisplay(true)
    assert(p.udTitleRows.blocked and p.PluginName.value=="Bite" and not row(1).cells[1].label.visible)
    print("Verified internal, hosted and empty titles, channel mode, bounded reuse and native recovery")
end

-- Vector callbacks invalidate names, while peak updates do not need a reload.
local v=mixer.SoundVector
v.udRevision=1
render.update(mixer)
local short=ctx.rows[ctx.keys.S0id]
local long=ctx.rows[ctx.keys.S0name]
for i=1,100 do render.update(mixer) end
assert(short.used>0 and long.value=="Kick")
v.udState[0].NameLong="New"
v.udRevision=2
render.update(mixer)
assert(long.value=="New")
v.udState[0].NameLong="é"
v.udRevision=3
render.update(mixer)
render.update(mixer)
assert(long.used==0 and bar.long.visible)
v.udState[0].NameLong="Kick"
v.udRevision=4
render.update(mixer)
assert(long.value=="Kick" and long.used==1)
print("Verified mixer header cache and native fallback")

-- DB3 can replace every name while preserving count and focus.
cap,focus,count,multi=5,1,50,false
tab.isShowingTagBrowser=function()return true end
render.update(tab)
local tc=tab.udTags
local calls=0
tags.getActiveAttributeName=function(_,g,i)calls=calls+1 return "New "..g.."-"..i end
tab.udTagRevision=1
render.update(tab)
assert(calls==54 and tc.rows[tc.virtual[2]].value=="New 0-1")
for i=1,1000 do
    focus=i%50
    render.update(tab)
    assert(not tc.blocked and tc.visible)
end
assert(calls==54)
count=513
render.update(tab)
assert(not tc.visible and tab.CapacitiveTagBrowser.visible)
count=1
render.update(tab)
assert(tc.visible and not tc.bands.scroll.visible and calls==59)
print("Verified same-size tag replacement, scrolling, bounds and recovery")

-- Pool across visible words because the longest text can move from one
-- word to another. Alternating very long and very short names must not
-- retain one maximum-length allocation per word.
do
    local offset=0
    local cloud={Name="TagPool",Screen={ScreenLeft=widget(),ScreenRight={DisplayBar=widget()}},
        Controller=tab.Controller,CapacitiveTagBrowser=widget(),isShowingTagBrowser=function()return true end}
    local before=cells
    tags.getActiveAttributeCount=function(_,group)return group==0 and 160 or 0 end
    tags.getActiveIndexOfFocusAttribute=function()return 0 end
    tags.getActiveAttributeName=function(_,_,i)
        if i==offset then return string.rep("X",56) end
        return "Y"
    end
    for i=0,120 do
        offset=i
        cloud.udTagRevision=i
        render.update(cloud)
        local c=cloud.udTags
        assert(c.visible and not c.blocked)
        for _,r in pairs(c.rows) do
            for j=1,r.used do
                local l=r.cells[j].label
                assert(l.visible and l.x==r.x+8*(j-1) and l.y==r.y)
                assert(l.udframe=="g"..(r.value:byte(j)-32))
            end
        end
    end
    print("Moving 56-character tag, total labels including markers",cells-before)
    assert(cells-before<=2*7*56+5)
    tags.getActiveAttributeName=function(_,_,i)
        if (i+offset)%3==0 then return "Bass" end
        return "User"..i
    end
    for i=1,200 do
        offset=i
        cloud.udTagRevision=120+i
        render.update(cloud)
        local c=cloud.udTags
        assert(c.visible and not c.blocked)
        for _,r in pairs(c.rows) do
            if r.used>0 then
                local packed=r.value=="Bass"
                assert(r.used==(packed and 1 or #r.value))
                for j=1,r.used do
                    local label=r.cells[j].label
                    assert(label.visible and label.x==r.x+8*(j-1))
                    assert((label.udink:sub(1,1)=="w")==packed)
                end
            end
        end
    end
    assert(cells-before<=2*7*56+5)
    print("Verified tag pool reuse across complete words and custom names")
end

-- A disappearing widget must not take down the timer or the next page.
local function broken() error("simulated stale widget") end
local function cleared(c)
    for _,r in pairs(c.rows) do
        assert(r.used==0 and r.source==nil)
        for _,cell in ipairs(r.cells) do assert(not cell.label.visible) end
    end
end
overlay.FrameWidget.isVisible=broken
overlay.VectorWidget.setAlign=broken
render.dropdown(overlay)
assert(overlay.ud816.blocked)
cleared(overlay.ud816)
tab.udTagRevision=2
tags.getActiveAttributeName=broken
render.update(tab)
assert(tc.blocked and not tab.Screen.ud816.blocked and tab.CapacitiveTagBrowser.visible)
cleared(tc)
ModuleHelper.getResultListSize=broken
list.setAlign=broken
render.update(page)
assert(page.udList.blocked and list.visible and not page.udList.band.visible)
cleared(page.udList)
mixer.GroupVector.setAlign=broken
mixer.SoundVector.getAt=broken
render.update(mixer)
assert(ctx.blocked and bar.long.visible and bar.name.visible and bar.value.visible)
cleared(ctx)
ide.Screen.ParameterWidgets={{MainBar=widget(),Name={isActive=broken}}}
render.update(ide)
assert(ide.Screen.ud816.blocked and ide.IdeaSpace.udpattern=="off")
cleared(ide.udArranger)
local original=NI.GUI.insertLabel
local failed
NI.GUI.insertLabel=function()
    failed=widget()
    failed.style=broken
    return failed
end
local w=widget("Name")
local bad={Screen={ScreenLeft=widget(),ScreenRight=widget(),ParameterWidgets={{MainBar=widget(),Name=w}}}}
render.update(bad)
assert(bad.Screen.ud816.blocked and not failed.visible and w.udmask=="off")
NI.GUI.insertLabel=original
render.update(control)
local caption=control.Screen.ud816.rows[info.CPUTitle]
assert(not control.Screen.ud816.blocked and caption.value=="CPU" and caption.used==1)
print("Verified recovery from injected widget, layout and data errors")

-- Exercise the assembled timer rather than relying on a source-order check.
-- A native timer can switch both the page and the current subpage.
do
    local timer=assert(generated:match("function MaschineStudioController:onControllerTimer%(%).-\nend\n"))
    local function noop() end
    local function off() return false end
    local function identity(self) return self end
    local hardware={getHardwareDisplay=identity,getOverlayRoot=identity,isVisible=off}
    local before,after,draws=0,0,0
    local target={Screen=widget()}
    local env=setmetatable({
        MaschineStudioController={},InfoBarHelper={updateKeySwitchDisplay=noop},
        App={getWorkspace=identity,getModulesVisibleParameter=identity,getValue=off},
        NI={HW={}},NHLController=hardware,LEDHelper={setLEDState=noop},
        HardwareControllerBase={onControllerTimer=function(self)
            after=after+1
            self.ActivePage={CurrentPage=target}
        end},
        UD816={dropdown=noop,update=function(p)
            assert(p==target and before==1 and after==1)
            draws=draws+1
        end}
    },{__index=_G})
    local ctrl={ActivePage={Screen={onTimer=function()before=before+1 end}},
        getInfoBar=noop,updateMetroLED=noop,hasJogwheelControls=off,hasEditControls=off,
        CapacitiveList={onTimer=noop,isVisible=off},CapacitiveNavIcons={onTimer=noop,isVisible=off}}
    assert(load(timer,"timer","t",env))()
    env.MaschineStudioController.onControllerTimer(ctrl)
    assert(draws==1 and not ctrl.ud816Failed)
    print("Verified post-timer refresh after a native page switch")
end
