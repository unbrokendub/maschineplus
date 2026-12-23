-- Lua microbenchmarks only. No device I/O, native drawing or audio.
-- Arguments: optional path to the stock export, optional theme fixture
-- containing release/ from a previous build.
local fixture=arg[2]~="" and arg[2]
local release=fixture and fixture.."/release/" or "state/release/"
local function read(path)
    local f=assert(io.open(path))
    local text=f:read("a")
    f:close()
    return text
end

local writes,reads,cells=0,0,0
local function write() writes=writes+1 end
local function widget(value)
    return {
        value=value, isActive=function(w)return w.active~=false end,
        isVisible=function(w)return w.visible~=false end,
        getText=function(w)return w.value end,getWidth=function()return 180 end,
        setAttribute=write,setPos=write,setNoAlign=write,style=write,
        setText=function(w,v)write() w.value=v end,
        setActive=function(w,v)write() w.active=v end,
        setVisible=function(w,v)write() w.visible=v end
    }
end
NI={UTILS={Symbol=function(x)return x end},
    GUI={insertLabel=function() cells=cells+1 return widget() end},
    DB3={FILE_TYPE_INSTRUMENT=1,FILE_TYPE_EFFECT=2}}
local source=assert(loadfile("test_source.lua"))(release)
local render=assert(load(source.."\nreturn UD816"))()
local function measure(name,run,n)
    n=n or 500
    local startCells=cells
    writes=0
    run(1)
    local created,initial=cells-startCells,writes
    -- Warm both the linear path and the jump back to the first item.
    for _=1,2 do for i=1,n do run(i) end end
    local old=cells
    local times={}
    for j=1,5 do
        collectgarbage("collect")
        reads,writes=0,0
        local start=os.clock()
        for i=1,n do run(i) end
        times[j]=(os.clock()-start)*1e6/n
    end
    local nr,nw=reads/n,writes/n
    table.sort(times)
    collectgarbage("collect")
    collectgarbage("stop")
    local kb=collectgarbage("count")
    for i=1,100 do run(i) end
    local allocated=(collectgarbage("count")-kb)*1024/100
    collectgarbage("restart")
    assert(cells==old,"unbounded labels: "..name)
    print(("%-25s %9.2f %9.0f %8.2f %8.2f %7d %7d"):format(name,times[3],allocated,nr,nw,created,initial))
    return nr,nw
end
print(_VERSION)
print("Workload                      us/tick   B/tick  lookups   writes   +cells  init W")
local function page(name)
    return {Name=name,Screen={ScreenLeft=widget(),ScreenRight=widget(),RootBar=widget()}}
end
local selected=0
local names={}
for i=0,299 do names[i]="Tag "..i end
local attr={
    getActiveAttributeCount=function(_,g)return g==0 and 300 or 0 end,
    getAttributeSelectionCount=function()return 1 end,
    getActiveIndexOfFocusAttribute=function()return selected end,
    getActiveAttributeName=function(_,_,i)reads=reads+1 return names[i] end}
App={getDatabaseFrontend=function(a)return a end,getBrowserModel=function(a)return a end,
    getAttributesModel=function()return attr end}
BrowseHelper={getFileType=function()return 1 end}
local tab=page("BrowsePageStudio")
tab.Screen.ScreenRight.DisplayBar=widget()
tab.Controller={CapacitiveList={getFocusCap=function()return 5 end}}
tab.CapacitiveTagBrowser=widget()
tab.isShowingTagBrowser=function()return true end
local function paint(p)
    render.update(p)
    assert(not p.Screen.ud816.blocked)
end
local function drawTags()
    paint(tab)
    assert(tab.udTags.visible and not tab.udTags.blocked)
end
local tagReads,tagWrites=measure("Tags / idle",drawTags)
measure("Tags / scroll",function(i)selected=i%300 drawTags()end)
measure("Tags / DB refresh",function(i)
    tab.udTagRevision=i
    selected=i%300
    drawTags()
end)
local function param(v)return {getValue=function()return v end}end
local function obj(v)
    local title,color,mute=param(v),param(1),param(false)
    return {getNameParameter=function()return title end,getColorParameter=function()return color end,
        getMuteParameter=function()return mute end,getDisplayName=function()return v end}
end
local function bank(prefix)
    local b={size=function()return 8 end,at=function(t,i)return t[i] end}
    b.find=b.at
    for i=0,7 do b[i]=obj(prefix..(prefix=="Group " and string.char(65+i).."1" or (i+1))) end
    return b
end
local groups,scenes,patterns=bank("Group "),bank("Scene "),bank("Pattern ")
for i=0,7 do groups[i].getPatterns=function()return patterns end end
local song={getGroups=function()return groups end,getScenes=function()return scenes end}
NI.DATA={StateHelper={getFocusSong=function()return song end,getFocusGroupIndex=function()return 0 end},
    Group={getLabel=function(i)return string.char(65+i).."1" end}}
ScenePatternHelper={isIdeaSpace=function()return true end}
local ideas=page("ArrangerPageIdeaSpaceStudio")
ideas.IdeaSpace=widget()
ideas.ScreenButtonsBar=widget()
ideas.ScreenButtonsBar.visible=false
ideas.GroupBank=0
ideas.getSceneBank=function()return 0 end
measure("Ideas / 8x8",function()
    paint(ideas)
    assert(ideas.udArranger.patterns and not ideas.udArranger.blocked)
end)
local mixer=page("MixerPageStudio")
local function vector(group)
    local v={udRevision=1,getOffset=function()return 0 end,getAt=function(t,i)return t[i] end,udState={}}
    for i=0,7 do
        local name=group and ("Group "..string.char(65+i).."1") or ("Sound "..(i+1))
        v.udState[i]={Visible=true,ControlsVisible=true,NameShort="A"..i,NameLong=name,Color=1}
        local short,long,value,peak=widget(),widget(),widget("-2.2 dB"),widget("-inf")
        v[i]={getNameShort=function()return short end,getNameLong=function()return long end,
            getValueLabel=function()return value end,getHeadRoom=function()return peak end,
            getIsClipping=function()return false end}
    end
    return v
end
mixer.SoundVector,mixer.GroupVector=vector(false),vector(true)
mixer.isShowingSounds=function()return true end
measure("Mixer / 8 sounds",function()paint(mixer)end)
measure("Mixer / volume",function(i)
    mixer.SoundVector.udRevision=i
    mixer.SoundVector[0]:getValueLabel().value=i%2==0 and "-2.2 dB" or "-2.3 dB"
    paint(mixer)
end)
local info={udBar=widget(),GroupSoundName=widget("Kick"),GroupSoundNumber=widget("2"),
    CPUTitle=widget("CPU"),CPUValue=widget("96%"),CPUWarningIcon=widget(),
    LabelValue=widget("127.00"),LabelTitle=widget("BPM"),Transport=widget("Scene 1")}
local ctrl=page("ControlPageMK3")
ctrl.Screen.ScreenLeft.InfoBar=info
ctrl.Screen.ParameterWidgets={}
for i=1,8 do ctrl.Screen.ParameterWidgets[i]={MainBar=widget(),Name=widget("Pitch"),Value=widget("1.2"),Unit=widget("Hz")} end
measure("Control / 8 params",function()paint(ctrl)end)
measure("Control / one digit",function(i)
    ctrl.Screen.ParameterWidgets[1].Value.value=i%2==0 and "1.2" or "1.3"
    paint(ctrl)
end)
local function meter(root,helpers)
    local code=read(root.."/Scripts/Shared/Components/InfoBarStudio.lua")
    local fn=assert(code:match("function InfoBarStudio:updateCPUMeter%f[(].-\nend\n"))
    local interval=assert(code:match("local CPU_UPDATE_FRAMES = %d+"))
    local api={InfoBarStudio={},MaschineHelper=helpers or {getCPULevelString=function()return "96%" end,
        isCPUTooHigh=function()return true end}}
    assert(load(interval.."\n"..fn,"meter","t",setmetatable(api,{__index=_G})))()
    local b={CPUValue=widget(),CPUWarningIcon=widget(),CPUTitle=widget(),CPUFrameCounter=0,
        CPULevelString="96%",CPUShowWarning=false,ShowCPUMeter=true}
    return function()
        api.InfoBarStudio.updateCPUMeter(b,false)
    end,b,api.InfoBarStudio.updateCPUMeter
end
if arg[1] then
    measure("NI / CPU widget",meter(arg[1]),60000)
    local level,hot
    local helper={getCPULevelString=function()return level end,isCPUTooHigh=function()return hot end}
    local _,stock,reference=meter(arg[1],helper)
    local _,theme,optimized=meter(release,helper)
    for i=1,30000 do
        hot=i%550>200
        level=(i//75%101).."%"
        stock.ShowCPUMeter=i%347>=65
        theme.ShowCPUMeter=stock.ShowCPUMeter
        local force=i%137==0
        reference(stock,force)
        optimized(theme,force)
        assert(stock.CPUFrameCounter==theme.CPUFrameCounter and stock.CPUShowWarning==theme.CPUShowWarning)
        assert(stock.CPUValue.value==theme.CPUValue.value and stock.CPUValue.active==theme.CPUValue.active)
        assert(stock.CPUTitle.active==theme.CPUTitle.active and stock.CPUWarningIcon.active==theme.CPUWarningIcon.active)
    end
    print("Verified 30000 CPU updates against the exported method")
end
local _,cpuWrites=measure("Theme / CPU widget",meter(release),60000)
if not fixture then
    assert(tagReads==0 and tagWrites==0,"idle tag cloud touched the model or GUI")
    assert(cpuWrites<0.1,"CPU widget updated between samples")
end
if arg[3]=="stress" then
    local function cycle()
        for i=1,5000 do
            selected=i%300
            if i%250==0 then tab.udTagRevision=i end
            drawTags()
            paint(ideas)
            mixer.SoundVector.udRevision=i
            paint(mixer)
            paint(ctrl)
        end
        collectgarbage("collect")
        collectgarbage("collect")
        return cells,collectgarbage("count")
    end
    local count,initial=cycle()
    local final
    for _=1,5 do
        local n,kb=cycle()
        assert(n==count and kb-initial<32,"unexpected heap or glyph growth")
        final=kb
    end
    print(("100000 updates after warmup: %d labels, retained Lua heap change %+.2f KiB"):format(count,final-initial))
end
