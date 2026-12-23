-- Exercise the combined user export and CoreFM extension without a device.
local writes, created, page, quit = 0, 0, 0, false
local function noop() end
local function widget(screen,id)
    local w={screen=screen,id=id}
    created=created+1
    function w:style(s,kind) self.label=s self.kind=kind end
    function w:setAttribute(k,v) writes=writes+1 self[k]=v end
    function w:setPos(x,y) writes=writes+1 self.x=x self.y=y end
    function w:setVisible(b) writes=writes+1 self.visible=b end
    function w:setSelected(b) self.selected=b end
    function w:setText(t) self.label=t end
    w.setEnabled,w.setNoAlign=noop,noop
    function w:getStringProperty(k,f) return k=="panel-corefm" and "left.png" or f end
    return w
end
local param={}
for i=1,56 do param[i]={name="Param "..i,text="v"..i,value=(i-1)/55} end
local cache={
    getFocusPage=function() return page end,
    advanceFocusPage=function(_,fw) page=page+(fw and 1 or -1) end,
    getParameterByPosition=function(_,i) return param[page*8+i+1] end
}
local slot={getModule=function() return {getInfo=function() return {getId=function() return 1 end} end} end}
require=function() return function() return {} end end
NI={
    GUI={insertLabel=widget,insertBar=widget,ParameterWidgetHelper={
        getParameterName=function(p) return p.name end,
        getValueString=function(p) return p.text end}},
    DATA={ParameterCache=cache,StateHelper={getFocusSlot=function() return slot end},
        ModuleInfo={ID_PLUGINHOST=1},SlotAlgorithms={getDisplayName=function() return "CoreFM" end}},
    HW={ENC_MODE_CONTROL="control",FEATURE={}},UTILS={Symbol=function(s) return s end}
}
NHLController={setEncoderMode=function(_,mode) assert(mode=="control") end,
    getPageStack=function() return {popPage=function() quit=true end} end}
MaschineHelper={getModulatedValueNormalized=function(p) return p.value end,
    isAutoWriting=noop,isShowingPlugins=function() return true end}
ScreenMaschine=function()
    local s={ScreenButton={},ScreenLeft=1,ScreenRight=2,addScreenButtonBar=noop}
    for i=1,8 do s.ScreenButton[i]=widget() end
    return s
end
dofile('state/overlay/Scripts/Maschine/MaschineMH1071/Pages/PanelPage.lua')
local s=PanelPage
s.Controller={updateScreenButtonLEDs=noop}
s.Ticks,s.PageID,s.ParameterHandler=0,1,{Parameters={}}
s:setupScreen()
s:placeWidgets()
assert(s.getFocusPanel()=="corefm")
local paints=0
s.IsVisible=true
s.Controller.udPaint=function(panel)
    assert(panel.Screen.ScreenButton[page+2].selected)
    assert(panel.CoreFM.page==page+1)
    paints=paints+1
end
local function cycle()
    for _,p in ipairs({1,7,5,4,2,6,3,1}) do
        local expected=paints+(s.Panel=="corefmp"..p and 0 or 1)
        s:onScreenButton(p+1,true)
        s:onScreenButton(p+1,false)
        assert(not s.Failed and page==p-1 and s.Panel=="corefmp"..p)
        local b=s.Screen.ScreenButton[p+1]
        assert(b.selected and b.label~="MAIN" and b.label~="")
        for i=1,8 do
            local j=page*8+i
            assert(s.CoreFM[i].raw==param[j].name and s.CoreFM[i+8].raw==param[j].text)
            assert(s.Knobs[i].frame=="f"..math.floor((j-1)/55*63+.5))
            assert(s.CoreFM[i][1].w.screen==(i>4 and 2 or 1))
            assert(s.Knobs[i].x==6+120*((i-1)%4))
        end
        local before=writes
        for tick=1,10 do s:onControllerTimer() end
        assert(paints==expected,"wrong number of synchronous header updates")
        assert(not s.Failed and before==writes,"redraw while idle")
    end
end
cycle()
local total=created
cycle()
assert(total==created)
page=7
s:setPanel("corefm")
assert(page==0 and s.Panel=="corefmp1")
param[8].value=1
param[8].text="100 %"
s:onControllerTimer() s:onControllerTimer()
assert(s.CoreFM.trace.frame=="f31" and s.CoreFM[16].raw=="100 %")
param[8]=nil
s:onControllerTimer() s:onControllerTimer()
assert(s.CoreFM[8].used==0 and s.CoreFM[16].used==0)
s:setPanel("spur")
assert(not s.CoreFM.trace.visible and s.Knobs[1].x==27)
for i=1,16 do assert(s.CoreFM[i].used==0) end
s:onScreenButton(1,true)
assert(quit)
print('Passed all pages, 56 parameter positions, idle polling, reuse, modulation, missing parameter, exit.')
dofile('state/overlay/Scripts/Shared/Helpers/ResourceHelper.lua')
local art=ResourceHelper
assert(art.getBrowserIcon('CoreFM'):match('/CoreFM/MST_artwork_v2.png$'))
assert(art.getPluginIcon('Vendor|Core FM'):match('/CoreFM/MST_plugin_v2.png$'))
assert(art.getLogo('CoreFM Audio|CoreFM'):match('/CoreFM/MST_logo.png$'))
assert(art.getLogo('JN-106'):match('/JN106/MST_logo.png$'))
assert(not art.model72Preview('CoreFM Audio','MST_plugin'))
print('Artwork routing passed.')
