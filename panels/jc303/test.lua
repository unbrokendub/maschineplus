-- Test the combined panel with mocked host widgets.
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
    function w:getStringProperty(k,f) return (k=="panel-jc303" or k=="panel-corefm") and "left.png" or f end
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
        ModuleInfo={ID_PLUGINHOST=1},SlotAlgorithms={getDisplayName=function() return "JC-303" end}},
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
assert(s.getFocusPanel()=="jc303")
s:setPanel("jc303")
for _,p in ipairs({1,3,2,4,1}) do
    s:onScreenButton(p+1,true)
    s:onScreenButton(p+1,false)
    assert(not s.Failed and page==p-1 and s.Panel=="jc303p"..p)
    assert(s.Screen.ScreenButton[p+1].selected and not s.Screen.ScreenButton[6].visible)
    for i=1,8 do
        assert(s.JC303[i].value==param[page*8+i].text)
        assert(s.JC303[i][1].w.screen==(i>4 and 2 or 1))
    end
    local before=writes
    for j=1,20 do s:onControllerTimer() end
    assert(not s.Failed and before==writes)
end
param[1].value=1
s:onControllerTimer() s:onControllerTimer()
assert(s.JC303.trace.frame=="f31")
local file=assert(io.open("state/overlay/Scripts/Maschine/MaschineMH1071/Pages/PanelPage.lua"))
local combined=file:read("*a"):find("function CFM.open",1,true)
file:close()
if combined then
    s:setPanel("corefm")
    assert(s.CoreFM.page==1 and not s.JC303.trace.visible)
    s:setPanel("jc303")
    assert(not s.CoreFM.trace.visible and s.JC303.page==1)
end
s:setPanel("spur")
assert(not s.JC303.trace.visible)
s:onScreenButton(1,true)
assert(quit)
dofile('state/overlay/Scripts/Shared/Helpers/ResourceHelper.lua')
assert(ResourceHelper.getPluginIcon('JC-303|JC-303'):match('/JC303/MST_plugin_v2.png$'))
if combined then assert(ResourceHelper.getLogo('CoreFM'):match('/CoreFM/MST_logo.png$')) end
print('JC-303 routing, 4 tabs, 32 positions, idle polling and artwork passed. CoreFM present',combined~=nil)
