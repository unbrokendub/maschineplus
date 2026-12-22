-- Simulate several passes over the browser, including both ends and the empty model.
local function read(path)
    local f=assert(io.open(path))
    local s=f:read('a')
    f:close()
    return s
end
local cells=0
local function widget()
    return {
        isVisible=function(self) return self.visible~=false end,
        isActive=function() return true end,
        setVisible=function(self,v) self.visible=v end,
        setAttribute=function(self,k,v) self[k]=v end,
        setPos=function(self,x,y) self.x,self.y=x,y end,
        setAlign=function() end,style=function() end,setNoAlign=function() end
    }
end
NI={UTILS={Symbol=function(x) return x end},GUI={insertLabel=function() cells=cells+1 return widget() end}}
local model={count=71,focus=0,isItemSelected=function(self,i)return i==(self.selected or self.focus) end,getItemName=function(self,i)
    assert(i>=0 and i<self.count)
    return 'Project '..i
end}
App={getDatabaseFrontend=function() return {getBrowserModel=function() return {getResultListModel=function() return model end} end} end}
BrowseHelper={getResultListSize=function() return model.count end,getResultListFocusItem=function() return model.focus end}
local s=read('src/render.lua'):gsub('    %-%- LISTS',function() return read('src/dynamic.lua')..read('src/lists.lua') end)
local render=assert(load(s..'\nreturn UD816'))()
local page={Name='BrowsePageStudio',ResultList=widget(),ResultsFrame=widget(),Screen={ScreenLeft=widget(),ScreenRight=widget()}}
local visits=0
local function verify(i)
    model.focus=i
    render.update(page)
    local ctx=page.Screen.ud816
    assert(not ctx.blocked and not ctx.skipList)
    local base=math.max(0,math.min(model.count-7,i-3))
    for j=0,6 do
        local r=ctx.rows[ctx.resultKeys[j]]
        if j<model.count then
            assert(r.value==model:getItemName(base+j) and r.y==11+26*j)
            assert(r.ink==(base+j==i and 18 or 0))
        else assert(r.used==0) end
    end
    visits=visits+1
end
for _,n in ipairs({71,6,1,0,124,800,7,9}) do
    model.count=n
    for i=0,math.max(0,n-1) do verify(i) end
    for i=n-1,0,-1 do verify(i) end
end
assert(cells<=77)
model.selected=1
model.focus=0
page.udResultsRevision=1
render.update(page)
local ctx=page.Screen.ud816
assert(ctx.rows[ctx.resultKeys[0]].ink==0 and ctx.rows[ctx.resultKeys[1]].ink==18)
print("Verified independent selection and scroll focus")
print('Verified',visits,'positions',cells,'cached glyphs')
