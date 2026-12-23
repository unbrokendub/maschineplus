-- JC-303 extension. Reuse the host's knob widgets, focus and encoder routing.
local Acid = {tabs={"BACK","SYNTH","MOD","FILTER","LFO"},driver={1,2,2,2}}
function Acid.line(self,i,value)
    local state=self.JC303
    local row=state[i]
    if not row then row={used=0} state[i]=row end
    value=value or ""
    if row.value==value then return end
    local text=value:gsub("[^ -~]",""):sub(1,12)
    local screen=i<=4 and self.Screen.ScreenLeft or self.Screen.ScreenRight
    for j=1,#text do
        if not row[j] then
            local w=NI.GUI.insertLabel(screen,"Acid"..i.."x"..j)
            w:style("","AcidValue")
            w:setNoAlign(true)
            row[j]={w=w}
        end
        local c=row[j]
        local frame=text:byte(j)-32
        if c.frame~=frame then c.w:setAttribute(ATTR_FRAME,"f"..frame) c.frame=frame end
        if #text~=row.used then c.w:setPos(((i-1)%4)*120+60-#text*4+(j-1)*8,HEAD_HEIGHT+198) end
        if j>row.used then c.w:setVisible(true) end
    end
    for j=#text+1,row.used do row[j].w:setVisible(false) end
    row.value,row.used=value,#text
end

function Acid.hide(self)
    local state=self.JC303
    if not state or not state.page then return end
    for i=1,8 do Acid.line(self,i,"") end
    state.trace:setVisible(false)
    state.page=nil
end

function Acid.draw(self,fresh)
    local state=self.JC303
    local writing=MaschineHelper.isAutoWriting()
    for i=1,8 do
        local p
        if fresh then p=NI.DATA.ParameterCache.getParameterByPosition(App,i-1)
        else p=self.ParameterHandler.Parameters[i] end
        local v=p and MaschineHelper.getModulatedValueNormalized(p) or 0
        local frame=math.floor(63*math.max(0,math.min(1,v))+.5)
        if self.Frames[i]~=frame then
            self.Knobs[i]:setAttribute(ATTR_FRAME,"f"..frame)
            self.Frames[i]=frame
        end
        if Acid.driver[state.page]==i then
            local idx=math.floor(frame/2)
            if state.last~=idx then state.trace:setAttribute(ATTR_FRAME,"f"..idx) state.last=idx end
        end
        Acid.line(self,i,p and NI.GUI.ParameterWidgetHelper.getValueString(p,writing) or "")
    end
end

function Acid.open(self,page)
    if not self.JC303 then
        local w=NI.GUI.insertLabel(self.Screen.ScreenRight,"AcidScope")
        w:style("","AcidTrace")
        w:setNoAlign(true)
        w:setPos(257,HEAD_HEIGHT+8)
        self.JC303={trace=w}
    end
    local state=self.JC303
    state.page,state.last=page,nil
    state.trace:setAttribute(ATTR_PANEL,self.Panel)
    state.trace:setVisible(true)
    for i=1,8 do
        self.Values[i]:setText("")
        self.Knobs[i]:setPos(((i-1)%4)*120+6,HEAD_HEIGHT+87)
    end
    Acid.draw(self,true)
    if self.IsVisible and self.Controller.udPaint then pcall(self.Controller.udPaint,self) end
end

function Acid.buttons(self,page)
    for i=1,8 do
        local b=self.Screen.ScreenButton[i]
        b:style(Acid.tabs[i] or "","HeadButton")
        b:setVisible(i<=5)
        b:setEnabled(i<=5)
        b:setSelected(i==page+1)
    end
    self.Controller:updateScreenButtonLEDs(self.Screen.ScreenButton)
end
