"""Instrument the NI vector callbacks without replacing existing user scripts."""
def patch(files,stock,sub):
    module='Scripts/Maschine/MaschineStudio/Pages/ModulePageStudio.lua'
    src=(stock/module).read_text()
    src=sub(src,'    ModulePage.updateScreens(self, ForceUpdate)','''    ModulePage.updateScreens(self, ForceUpdate)
    if ForceUpdate then self.udRevision=(self.udRevision or 0)+1 end
    if self.udRefresh then self.udRefresh(self) end''')
    files[module]=src.encode()
    control='Scripts/Shared/Pages/ControlPageStudio.lua'
    src=sub((stock/control).read_text(),'BrowseHelper.setupResultItem, BrowseHelper.loadResultItem)','''BrowseHelper.setupResultItem, function(item,index)
            BrowseHelper.loadResultItem(item,index,not (self.udList and self.udList.blocked))
            self.udPresetRevision=(self.udPresetRevision or 0)+1
        end)''')
    src=sub(src,'        WidgetHelper.VectorCenterOnItem(self.PresetList, FocusItem)','''        WidgetHelper.VectorCenterOnItem(self.PresetList, FocusItem)
        if self.udRefresh then self.udRefresh(self) end''')
    files[control]=src.encode()
    cap='Scripts/Shared/Components/CapacitiveOverlayList.lua'
    src=sub((stock/cap).read_text(),'        Label:setText(Text)','''        local bitmap=not (self.ud816 and self.ud816.blocked) and Text and not Text:find("[^ -~]")
        Label:setText(bitmap and "" or Text)''')
    at='    local LongestStringLength = self.VectorWidget:getStringWidth(LongestString) + self.VectorItemMargin + ScrollbarWidth'
    src=sub(src,at,at+'''
    if LongestString and not LongestString:find("[^ -~]") then
        LongestStringLength=8*#LongestString+23
    end''')
    at='            WidgetHelper.VectorCenterOnItem(self.VectorWidget, self.CachedFocusItem == NPOS and 0 or self.CachedFocusItem)'
    src=sub(src,at,at+'''
            if self.udUpdate then self.udUpdate(self) end''')
    files[cap]=src.encode()

def controller(t,sub):
    anchor='    self.CapacitiveList:onTimer()'
    t=sub(t,anchor,anchor+'''
    self.CapacitiveList.udUpdate=UD816.dropdown
    UD816.dropdown(self.CapacitiveList)''')
    anchor='    self.SharedObjects.SlotStack = SlotStackStudio(MaschineHelper.getFocusMixingLayerColor)'
    t=sub(t,anchor,anchor+'''
    local stack=self.SharedObjects.SlotStack
    local prevLoad=stack.listLoad
    function stack:listLoad(item,index)
        prevLoad(self,item,index)
        local ok,err=pcall(function()
            local w=item:getNameLabel()
            local title=w:getText() or ""
            local chain=NI.DATA.StateHelper.getFocusChainSlots(App)
            local supported=chain and chain:size()<=2 and index<chain:size() and title~="" and not title:find("[^ -~]")
            local width=supported and self:listItemLength(index) or 0
            self.udNames=self.udNames or {}
            self.udNames[index]=supported and {title=title,width=width} or nil
            w:setVisible(not supported or self.udFailed or width<48)
        end)
        if not ok and not self.udFailed then self.udFailed=true print("UD816 strip "..tostring(err)) end
    end''')
    return t
