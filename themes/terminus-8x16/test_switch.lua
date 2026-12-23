-- Run the exported page lifecycle with generated hooks and stub NI services.
-- Pass a v1.0.2 release directory as the second argument to reproduce the baseline.
local function read(path)
  local f=assert(io.open(path))
  local data=f:read('a')
  f:close()
  return data
end
local function noop() end
local function zero()return 0 end
local function self(w)return w end
local function disabled()return false end
local function obj(v)return setmetatable(v or {},{__index=function()return noop end}) end
NI={DB3={MODEL_BROWSER=1,MODEL_BANKCHAIN=2,MODEL_RESULTS=3},APP={FEATURE={}},HW={FEATURE={}},UTILS={Symbol=self}}
NHLController=obj{getHardwareDisplay=self,getPageStack=self,isExternalAccessibilityRunning=disabled}
App=obj{getWorkspace=self,getDatabaseScanInProgressParameter=self,getValue=disabled}
NPOS=-1
PARAM_BC1,PARAM_BC2,PARAM_BC3,PARAM_RESULTS=1,2,3,4
Page,PageMaschine,BrowsePageColorDisplayBase,BrowsePageBase={},{updateScreens=noop},{},{updateResultList=noop}
BrowseHelper=obj{getParamCount=zero,getProductCount=zero,getResultListSize=function()return 700 end,getFocusProductIndex=function()return -1 end}
local function loadFrom(name,paths)
 local d=read(name)
 for _,k in ipairs(paths)do
  local code=assert(d:match('function '..k..'%([^\n]*%).-\nend\n'))
  assert(load(code))()
 end
end
local pages='/Scripts/Shared/Pages/'
local base=(arg[2] or 'state/release')..pages
loadFrom(assert(arg[1],'Supply the path to the stock export')..pages..'Page.lua',{'Page:onShow'})
loadFrom(base..'PageMaschine.lua',{'PageMaschine:onShow'})
loadFrom(base..'BrowsePageColorDisplayBase.lua',{'BrowsePageColorDisplayBase:updateBankParams','BrowsePageColorDisplayBase:updateResultList','BrowsePageColorDisplayBase:updateScreens',
 'BrowsePageColorDisplayBase:onDB3ModelChanged','BrowsePageColorDisplayBase:shiftProductItem',
 'BrowsePageColorDisplayBase:onLeftRightButton','BrowsePageColorDisplayBase:showTagBrowser'})
BrowseHelper.updateCachedData=self
BrowseHelper.isBusy=disabled
math.bound=function(n,a,b)return math.max(a,math.min(b,n)) end
local passes=0
local function draw(p)
    passes=passes+1
    p.udRefresh=draw
end
local v=obj{getScrollbar=self,getItemOffset=zero}
local p={Controller={udPaint=draw},Screen={},ResultList=v,ProductList=v,ScanWidget=v,ProductLogo=v,
    ProductStack=v,ProductBG=v,CapacitiveTagBrowser=v,ParamLabels={v,v,v,v,v,v,v,v},
    updateTypeParams=noop,refreshCapacitiveList=noop,updateProductCategories=noop,
    checkFocusParamValidity=noop,updatePrehear=noop,updateLeftRightButtonLEDs=noop,
    getProductDisplayName=noop,getProductListSize=zero}
setmetatable(p,{__index=BrowsePageColorDisplayBase})
local function expect(n,fn,...)
    passes=0
    fn(p,...)
    assert(passes==n,("Expected %d paints, got %d"):format(n,passes))
end
local baseline=arg[2]~=nil
local repeatCount=baseline and 3 or 1
local dbCount=baseline and 2 or 1
expect(1,PageMaschine.onShow,true)
expect(0,PageMaschine.onShow,false)
for i=1,1000 do
    expect(repeatCount,PageMaschine.onShow,true)
    expect(dbCount,p.updateScreens,true)
    expect(0,p.updateScreens,false)
    expect(dbCount,p.onDB3ModelChanged,NI.DB3.MODEL_BROWSER)
    expect(dbCount,p.onDB3ModelChanged,NI.DB3.MODEL_BANKCHAIN)
    expect(dbCount,p.onDB3ModelChanged,NI.DB3.MODEL_RESULTS)
    expect(1,p.shiftProductItem,1)
    expect(1,p.onLeftRightButton,true,true)
    expect(1,p.showTagBrowser,true,5)
    expect(1,p.showTagBrowser,false)
    expect(0,PageMaschine.onShow,false)
    expect(0,p.onDB3ModelChanged,NI.DB3.MODEL_RESULTS)
end
print(("BROWSER: 1000 returns, %d synchronous paint(s) per return, %d per DB change"):format(repeatCount,dbCount))

ModulePageStudio={showPluginLoaderControllers=noop}
ModulePage={updateScreens=noop}
loadFrom((arg[2] or 'state/release')..'/Scripts/Maschine/MaschineStudio/Pages/ModulePageStudio.lua',
    {'ModulePageStudio:onShow','ModulePageStudio:updateScreens'})
p=setmetatable({Controller={udPaint=draw},SlotStack=v,Screen={ScreenLeft={DisplayBar=v,InfoBar=v}}},
    {__index=ModulePageStudio})
expect(1,p.onShow,true)
expect(0,p.onShow,false)
for i=1,1000 do
    expect(baseline and 2 or 1,p.onShow,true)
    expect(1,p.updateScreens,false)
    expect(0,p.onShow,false)
end
assert(p.udRevision==1001)
print(("MODULE: 1000 returns, %d synchronous paint(s) per return"):format(baseline and 2 or 1))
