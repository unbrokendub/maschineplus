-- Load the generated keyboard class against fake NI controls. No device I/O.
local function read(path)
    local f=assert(io.open(path))
    local data=f:read("a")
    f:close()
    return data
end
local s=read("src/render.lua"):gsub("    %-%- LISTS",function()
    return read("src/dynamic.lua")..read("src/lists.lua")
end)
local labels=0
local function noop() end
local function widget()
    return {
        style=function(w,text)w.value=text end,
        getText=function(w)return w.value end,
        setText=function(w,text)w.value=text end,
        setAttribute=function(w,key,v)w[key]=v end,
        setEnabled=noop,setFlex=noop,setNoAlign=noop,
        setSelected=function(w,b)w.selected=b end,
        setActive=function(w,b)w.active=b end,
        isActive=function(w)return w.active~=false end,
        setVisible=function(w,b)w.visible=b end,
        isVisible=function(w)return w.visible~=false end,
        setPos=function(w,x,y)w.x,w.y=x,y end,
    }
end
local function screen()
    return {ScreenLeft=widget(),ScreenRight=widget(),addScreenButtonBar=widget}
end
NI={UTILS={Symbol=function(x)return x end},
    GUI={insertLabel=function()labels=labels+1 return widget() end,insertBar=widget,
        insertMultilineLabel=widget,enableCropModeInitialForLabel=noop}}
local render=assert(load(s.."\nreturn UD816"))()
local env=setmetatable({ScreenMaschine=screen,PageMaschine={__init=function(p,name,c)
    p.Name,p.Controller=name,c end,onScreenButton=noop},
    require=function()return function()return {} end end},{__index=_G})
local prefix="state/release/Scripts/Shared/Pages/Dialogs/"
assert(load(read(prefix.."TextInputPage.lua"),"input","t",env))()
local p=setmetatable({},{__index=env.TextInputPage})
p:__init({setTimer=noop})
p:setStrings("Save Project As","Demo")
p:setLeftScreenAttribute("Empty")
p.IsVisible=true
render.update(p)
local ctx=p.Screen.ud816
local field=ctx.rows[p.TextBox]
assert(not ctx.blocked and field.value=="Demo|" and field.ink==18)
assert(ctx.rows[p.LeftLabel].value=="Save Project As" and ctx.rows[p.LeftLabel].y==128)
local keys=0
for _,layout in ipairs({1,0}) do
    p:setKeyboard(layout)
    assert(p.InputLabels[p.CurrentRow][p.CurrentColumn].selected)
    for _,row in ipairs(p.InputLabels) do
        for _,k in ipairs(row) do
            keys=keys+1
            assert(k.udkey=="g"..(k:getText():byte()-32))
        end
    end
end
assert(keys==175)
p:moveRow(-1)
p:moveColumn(10)
local old=p.InputLabels[4][11]
assert(old.selected)
p:setKeyboard(1)
assert(not old.selected and p.CurrentColumn==4 and p.InputLabels[4][4].selected)
p:onWheelButton(true)
assert(p.TextResult=="Demo}" and field.value=="Demo}|")
p:backSpace()
p:space()
assert(field.value=="Demo |")
local value=("Very long name "):rep(6).."END"
p:setEditedText(value)
assert(field.value==value:sub(-56).."|" and field.x==12 and field.y==32 and p.TextResult==value)
local result
App={getHardwareInputManager=function()return {onHWTextResult=function(_,s)result=s end}end}
p:onScreenButton(8,true)
assert(result==value)
p:onScreenButton(7,true)
assert(result==nil)
local before=labels
for i=1,1000 do
    p:moveColumn(1)
    p:onWheelButton(true)
    p:backSpace()
    assert(field.value==value:sub(-56).."|")
end
assert(labels==before)
p:setEditedText("Demo é")
assert(field.used==0 and p.TextBox.udmask=="off")
p:setEditedText("Demo")
p:setPasswordMode(true)
p.TextBox.getText=function()error("password field read")end
render.update(p)
assert(not ctx.blocked and field.used==0 and field.source==nil and p.TextBox.udmask=="off")
print("Verified both layouts, 175 key bindings, cursor, 1000 edits, submit, cancel and password isolation")

local save={Name="SaveDialogPageStudio",LeftLabel=widget(),RightLabel=widget(),Screen=screen(),
    LeftText="Save Project",RightText="The project was modified. Do you want to save it?"}
render.update(save)
assert(save.Screen.ud816.rows[save.LeftLabel].y==128 and save.Screen.ud816.rows[save.RightLabel].y==145)
assert(save.LeftLabel.udmask=="on" and save.RightLabel.udmask=="on")
assert(load(read(prefix.."ModalDialogPage.lua"),"modal","t",env))()
local m=setmetatable({Name="ModalDialogPage",Screen=screen(),ButtonsText={},Icon=widget(),
    LeftLabel=widget(),RightLabel=widget()},{__index=env.ModalDialogPage})
m:setContent("Overwrite?","First line\nSecond line","Error")
render.update(m)
local c=m.Screen.ud816
assert(c.rows[m.LeftLabel].y==193 and c.rows[m.RightLabel].y==135)
local second=c.rows[c.virtual.dialogRight2]
assert(second.y==155 and second.value=="Second line")
m:setContent("Save","abc "..("xyz "):rep(18),"Empty")
render.update(m)
assert(c.rows[m.LeftLabel].y==128 and second.used>0)
m:setContent("Save",("x"):rep(80),"Empty")
render.update(m)
assert(m.RightLabel.udmask=="off" and second.used==0)
m:setContent("Save","File exists","Empty")
render.update(m)
assert(m.RightLabel.udmask=="on" and second.used==0)
print("Verified save prompts, line breaks, wrapping, native fallback and label reuse")

-- SAVE AS uses the standard pad grid and a single parameter bar.
local function gridCell(s)
    local cell=widget()
    cell.udText=s
    cell.Label=widget()
    cell.isEnabled=function()return true end
    cell.getWidth=function()return 115 end
    return cell
end
local choose={Name="SaveAsPage",Screen=screen()}
local section=widget()
section.getWidth=function()return 480 end
section.value="Content Selector"
local param={Name=widget(),Value=widget(),MainBar=widget()}
param.Name.value,param.Value.value="CONTENT TYPE","Project"
choose.Screen.ParameterWidgets={param}
choose.Screen.udParamBars={widget()}
choose.Screen.ParameterGroupName={section}
choose.Screen.PadButtons={gridCell("Kick")}
render.update(choose)
local grid=choose.Screen.ud816
assert(not grid.blocked and grid.rows[section].value=="Content Selector")
assert(grid.rows[param.Name].value=="CONTENT TYPE" and grid.rows[param.Value].value=="Project")
assert(grid.rows[grid.keys.pad1].value=="Kick")
local music={Name="KeyboardModePageMK3",Screen=screen(),UserChordInfoLabel=widget()}
music.Screen.ScreenLeft.DisplayBar=widget()
music.UserChordInfoLabel.value="Bank - C♯"
music.Screen.PadButtons={gridCell("C♯3"),gridCell("B♭2")}
render.update(music)
local notes=music.Screen.ud816
assert(notes.rows[notes.keys.pad1].value=="C#3" and notes.rows[notes.keys.pad2].value=="Bb2")
assert(notes.rows[music.UserChordInfoLabel].value=="Bank - C#")
print("Verified SAVE AS content controls and musical keyboard accidentals")
