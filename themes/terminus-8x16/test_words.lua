-- Exercise the assembled lookup, clipping, native fallback and label recycling.
local source=dofile("test_source.lua")
local css=assert(io.open("state/release/stylesheets/Maschine/HW/MaschineStudio/Panels/InfoBar.txt"))
local sizes={}
for line in css:lines() do
    local name,w,n=line:match("Label%.UD816Glyph%[udink=(%w+_?%d*)%] { width: (%d+);.-animations: (%d+);")
    if name then sizes[name]={w=tonumber(w),n=tonumber(n)} end
end
css:close()
local writes,created=0,0
local function write() writes=writes+1 end
local function widget()
    return {
        setVisible=function(w,v)write() w.visible=v end,
        setPos=function(w,x,y)write() w.x,w.y=x,y end,
        setAttribute=function(w,key,v)
            write()
            w[key]=v
            if w.udink then
                local strip=assert(sizes[w.udink],w.udink)
                assert(not w.udframe or tonumber(w.udframe:sub(2))<strip.n)
                w.width=strip.w
            end
        end,
        setNoAlign=write,style=write,
    }
end
NI={UTILS={Symbol=function(x)return x end},GUI={insertLabel=function()
    created=created+1
    return widget()
end}}
local instrumented=source:gsub("\nend\n$",[[
    UD816.testLine,UD816.testFinish,UD816.testWords=line,finish,words
end
]])
local api=assert(load(instrumented.."\nreturn UD816"))()
local ctx={rows={},tick=0}
local w=widget()
local function draw(s,ink,align,width)
    ctx.tick=ctx.tick+1
    api.testLine(ctx,ctx,w,7,9,width or 112,align or "center",ink,s)
    api.testFinish(ctx)
    return ctx.rows[w]
end
local r=draw("MASTER",17)
local first=r.cells[1].label
assert(r.used==1 and first.width==48 and first.x==39 and first.y==9 and w.udmask=="on")
local before=writes
for _=1,1000 do draw("MASTER",17) end
assert(created==1 and writes==before)
draw("MASTER",18,"right")
assert(r.used==1 and first.x==71 and first.udframe=="g"..api.testWords[18].MASTER[2])
draw("MASTER",1)
assert(r.used==6 and first.width==8 and first.udink=="c1")
draw("~x!",17)
assert(r.used==3 and first.udframe=="g94" and first.width==8)
draw("MASTER",17)
assert(r.used==1 and r.cells[1].label==first and first.width==48)
for i=2,#r.cells do assert(not r.cells[i].label.visible) end
draw("MASTER",17,"center",32)
assert(r.value=="MA.." and r.used==4 and first.width==8 and first.x==7)
draw("User track",0)
assert(r.used==10 and r.value=="User track")
draw("é",0)
assert(r.used==0 and not first.visible and w.udmask=="off")
draw("CPU",19)
assert(r.used==1 and first.width==24 and w.udmask=="on")
draw("1.2",0)
before=writes
draw("1.3",0)
assert(writes==before+1)
local count=0
for ink,bank in pairs(api.testWords) do
    for word,slot in pairs(bank) do
        draw("~",ink)
        assert(first.width==8 and first.udframe=="g94")
        draw(word,ink)
        assert(r.used==1 and first.width==8*#word and first.udink==slot[1] and first.udframe=="g"..slot[2])
        count=count+1
    end
end
assert(created==10 and count>0)
print("Verified "..count.." word and glyph transitions, clipping, fallback and unchanged writes")
