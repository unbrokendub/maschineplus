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
    local prevLoad,prevWidth,prevUpdate=stack.listLoad,stack.listItemLength,stack.update
    function stack:listItemLength(index)
        if self.udFailed then return prevWidth(self,index) end
        return self.udWidth or 160
    end
    function stack:listLoad(item,index)
        prevLoad(self,item,index)
        local label=item:getNameLabel()
        local title=label:getText() or ""
        local mapped=title~="" and not title:find("[^ -~]")
        label:setVisible(self.udFailed or not mapped)
    end
    function stack:update(force)
        local changed=prevUpdate(self,force)
        if self.udFailed or not changed or not MaschineHelper:isShowingPlugins() then return changed end
        local ok,err=pcall(function()
            local chain=NI.DATA.StateHelper.getFocusChainSlots(App)
            local n=chain and chain:size() or 0
            local width=160
            local names={}
            for i=0,n-1 do
                local slot=chain:at(i)
                local name=ChainHelper.getShortName(slot,NI.DATA.SlotAlgorithms.getDisplayName(slot)) or ""
                local picture=self:getPluginPicture(i)
                if (picture and picture:getWidth()+26>160) or #name>15 then width=240 end
                if name~="" and not name:find("[^ -~]") then names[i]=name end
            end
            local focus=NI.DATA.StateHelper.getFocusSlotIndex(App)
            if focus==NPOS or focus<0 then focus=n end
            local visible=math.floor(480/width)
            local first=math.max(0,math.min(n+1-visible,focus-math.floor(visible/2)))
            self.udNames=names
            if self.udWidth~=width then
                self.udWidth=width
                self.PluginList:forceAlign()
            end
            self.PluginList:setItemOffset(first,0,0)
            self.udFirst=first
        end)
        if not ok then
            self.udFailed=true
            print("UD816 strip fallback "..tostring(err))
            self.PluginList:setAlign()
        end
        return changed
    end''')
    return t
