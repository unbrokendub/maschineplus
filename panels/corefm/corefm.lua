-- CoreFM v1.1. The host owns focus, encoder deltas, automation and undo.
local CFM = {
    tabs = {"BACK", "FM CORE", "FM ENV", "FM ADV+", "FILTER", "AMP/VOX", "LFO", "MOD+"},
    driver = {8, 4, 6, 2, 1, 1, 2}
}

function CFM.line(self, i, name, raw)
    local state = self.CoreFM
    local id = name and i or i+8
    local row = state[id]
    if not row then
        row = {used=0}
        state[id] = row
    end
    raw = raw or ""
    if raw == row.raw then return end
    local text = raw:gsub("−", "-"):gsub("∞", "inf"):gsub("→", ">"):gsub("×", "x")
    text = text:gsub("[^ -~]", ""):match("^%s*(.-)%s*$")
    if name then text = text:upper() end
    local limit = name and 14 or 12
    if #text > limit then text = text:gsub("%s+", "") end
    if #text > limit then text = text:sub(1,limit-1).."~" end
    local screen = i<=4 and self.Screen.ScreenLeft or self.Screen.ScreenRight
    local start = ((i-1)%4)*COLUMN_WIDTH + COLUMN_WIDTH/2 - #text*4
    for j=1,#text do
        local c = row[j]
        if not c then
            local w = NI.GUI.insertLabel(screen, "CFM"..id.."x"..j)
            w:style("", name and "CFMName" or "CFMValue")
            w:setNoAlign(true)
            c = {w=w}
            row[j] = c
        end
        local code = text:byte(j)-32
        if c.code ~= code then
            c.w:setAttribute(ATTR_FRAME, "f"..code)
            c.code = code
        end
        if row.used ~= #text then
            c.w:setPos(start + (j-1)*8, HEAD_HEIGHT + (name and 65 or 198))
        end
        if j > row.used then c.w:setVisible(true) end
    end
    for j=#text+1,row.used do row[j].w:setVisible(false) end
    row.used, row.raw = #text, raw
end

function CFM.hide(self)
    local state = self.CoreFM
    if not state or not state.page then return end
    for i=1,16 do
        local row = state[i]
        if row then
            for j=1,row.used do row[j].w:setVisible(false) end
            row.used, row.raw = 0, nil
        end
    end
    state.trace:setVisible(false)
    state.page = nil
end

function CFM.draw(self, fresh)
    local state = self.CoreFM
    local helper = NI.GUI.ParameterWidgetHelper
    local writing = MaschineHelper.isAutoWriting()
    for i=1,8 do
        local param
        if fresh then
            param = NI.DATA.ParameterCache.getParameterByPosition(App,i-1)
            CFM.line(self,i,true,param and helper.getParameterName(param) or "")
        else
            param = self.ParameterHandler.Parameters[i]
            if (param ~= nil) ~= state.present[i] then
                CFM.line(self,i,true,param and helper.getParameterName(param) or "")
            end
        end
        state.present[i] = param ~= nil
        local value = param and MaschineHelper.getModulatedValueNormalized(param) or 0
        local frame = math.floor(math.max(0,math.min(1,value))*63+.5)
        if frame ~= self.Frames[i] then
            self.Knobs[i]:setAttribute(ATTR_FRAME,"f"..frame)
            self.Frames[i] = frame
        end
        if i == CFM.driver[state.page] then
            local trace = math.floor(frame/2)
            if trace ~= state.last then
                state.trace:setAttribute(ATTR_FRAME,"f"..trace)
                state.last = trace
            end
        end
        CFM.line(self,i,false,param and helper.getValueString(param,writing) or "")
    end
end

function CFM.open(self,page)
    if not self.CoreFM then
        local w = NI.GUI.insertLabel(self.Screen.ScreenRight, "CFMScope")
        w:style("", "CFMTrace")
        w:setNoAlign(true)
        w:setPos(269, HEAD_HEIGHT+9)
        self.CoreFM = {trace=w,present={}}
    end
    local state = self.CoreFM
    state.page, state.last = page, nil
    state.trace:setAttribute(ATTR_PANEL,self.Panel)
    state.trace:setVisible(true)
    for i=1,8 do
        self.Values[i]:setText("")
        self.Knobs[i]:setPos(((i-1)%4)*COLUMN_WIDTH+6,HEAD_HEIGHT+87)
    end
    CFM.draw(self,true)
    -- Recolor both changed tab labels in the same frame as the native selection.
    -- The regular onShow hook handles first entry. Stock headers need no refresh.
    if self.IsVisible and self.Controller.udPaint then
        pcall(self.Controller.udPaint,self)
    end
end
