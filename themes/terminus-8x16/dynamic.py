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
            local ctx=self.Screen and self.Screen.ud816
            BrowseHelper.loadResultItem(item,index,not ((ctx and ctx.blocked) or (self.udList and self.udList.blocked)))
            self.udPresetRevision=(self.udPresetRevision or 0)+1
        end)''')
    src=sub(src,'        WidgetHelper.VectorCenterOnItem(self.PresetList, FocusItem)','''        WidgetHelper.VectorCenterOnItem(self.PresetList, FocusItem)
        if self.udRefresh then self.udRefresh(self) end''')
    # Render before NI requests a logo from disk. Keep the 240 px native
    # name column in the layout even when it contains no text.
    at='    local Id, Name, PicturePath = SlotStackStudio.getPluginInfo(SlotIndex)'
    src=sub(src,at,at+'''
    if self.Controller.udModuleTitle and self.Controller.udModuleTitle(self, Id and Name) then
        return nil, "", ""
    end''')
    at='        Logo = self:getFocusChannelLogo()'
    src=sub(src,at,'''        if self.Controller.udModuleTitle then self.Controller.udModuleTitle(self) end
'''+at)
    at='            setChannelIconActive(self, false)'
    src=sub(src,at,'''            if self.Controller.udModuleTitle then self.Controller.udModuleTitle(self) end
'''+at)
    # onShow(true) clears GrooveOverviewVisible even when the previous page
    # left the plug-in pane disabled. Restore the pane on exit, while this
    # page still owns the shared pattern editor. Reuse NI's own cleanup.
    start=src.index('        self.ArrangerOV.Editor:setActive(false)',src.index('elseif self.GrooveOverviewVisible then'))
    end=src.index('        self.GrooveOverviewVisible = false',start)+len('        self.GrooveOverviewVisible = false')
    cleanup=src[start:end]
    src=sub(src,cleanup,'        self:udLeaveGroove()')
    at='function ControlPageStudio:updateRightDisplay(ForceUpdate)'
    src=sub(src,at,'function ControlPageStudio:udLeaveGroove()\n'+cleanup+'\nend\n\n'+at)
    at='        self:hidePresets()\n\n    end\n\n    PageMaschine.onShow(self, Show)'
    src=sub(src,at,'        if self.GrooveOverviewVisible then self:udLeaveGroove() end\n'+at)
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
    local function layout(self)
        local chain=NI.DATA.StateHelper.getFocusChainSlots(App)
        local n=chain and chain:size() or 0
        local width=160
        local names=self.udNames or {}
        local widths=self.udPictures or {}
        for i=0,n-1 do
            local slot=chain:at(i)
            local display=NI.DATA.SlotAlgorithms.getDisplayName(slot)
            local name=ChainHelper.getShortName(slot,display) or ""
            names[i]=name~="" and not name:find("[^ -~]") and name or nil
            if #name>15 then width=240 end
            if width==160 then
                -- Retain scalar dimensions only. Plug-in hosts may switch
                -- artwork without changing the displayed name.
                local module=slot:getModule()
                local info=module and module:getInfo()
                local id=info and info:getId()
                local cached=widths[i]
                if not cached or not id or id==NI.DATA.ModuleInfo.ID_PLUGINHOST
                    or cached.id~=id or cached.name~=display then
                    local picture=self:getPluginPicture(i)
                    local w=picture and picture:getWidth() or 0
                    cached=w>0 and {name=display,id=id,width=w} or nil
                    widths[i]=cached
                end
                if cached and cached.width+26>160 then width=240 end
            else
                widths[i]=nil
            end
        end
        for i=n,(self.udCount or 0)-1 do names[i],widths[i]=nil,nil end
        self.udCount,self.udNames,self.udPictures=n,names,widths
        local focus=NI.DATA.StateHelper.getFocusSlotIndex(App)
        if focus==NPOS or focus<0 then focus=n end
        local visible=math.floor(480/width)
        local first=math.max(0,math.min(n+1-visible,focus-math.floor(visible/2)))
        if self.udWidth~=width then
            self.udWidth=width
            self.PluginList:forceAlign()
        end
        self.PluginList:setItemOffset(first,0,0)
        self.udFirst=first
    end
    function stack:update(force)
        local changed=prevUpdate(self,force)
        if self.udFailed or not changed or not MaschineHelper:isShowingPlugins() then return changed end
        local ok,err=pcall(layout,self)
        if not ok then
            self.udFailed=true
            print("UD816 strip fallback "..tostring(err))
            pcall(function() self.PluginList:setAlign() end)
        end
        return changed
    end''')
    return t
