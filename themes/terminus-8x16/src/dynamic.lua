    local function virtual(ctx,key,parent,x,y,width,align,ink,s)
        ctx.virtual=ctx.virtual or {}
        local k=ctx.virtual[key]
        if not k then
            k={setAttribute=function() end}
            ctx.virtual[key]=k
        end
        line(ctx,parent,k,x,y,width,align,ink,s)
    end
    local function finish(ctx)
        for _,r in pairs(ctx.rows) do if r.seen~=ctx.tick then hide(r) end end
    end
    local function clear(ctx)
        for _,r in pairs(ctx.rows) do
            for _,c in ipairs(r.cells) do pcall(function() c.label:setVisible(false) end) end
            r.used=0
            r.value=nil
        end
    end
    local SceneMask=NI.UTILS.Symbol("udscene")
    local PatternMask=NI.UTILS.Symbol("udpattern")
    local GroupMask=NI.UTILS.Symbol("udgroup")
    local function mappedName(s)
        return s and s~="" and not s:find("[^ -~]")
    end
    local function ideaLayout(ctx,page)
        local song=NI.DATA.StateHelper.getFocusSong(App)
        if not song then return end
        local groups=song:getGroups()
        local focus=NI.DATA.StateHelper.getFocusGroupIndex(App)
        if page.Name=="ArrangerPageSectionsStudio" then
            local v=page.GroupList
            if not live(v) then return end
            local first=v:getItemOffset()
            for col=0,min(7,groups:size()-first-1) do
                local idx=first+col
                local group=groups:at(idx)
                local ink=idx==focus and 18 or group:getColorParameter():getValue()+1
                virtual(ctx,col,page.Screen.ScreenRight,0,81+24*col,26,"center",ink,NI.DATA.Group.getLabel(idx))
            end
            return false,false,true
        end
        if not ScenePatternHelper.isIdeaSpace() then return end
        local p=page.Screen.RootBar
        local show=not page.ScreenButtonsBar:isVisible()
        local scenes=song:getScenes()
        local start=page:getSceneBank()*8
        local titles={}
        if show then
            for i=0,min(7,scenes:size()-start-1) do
                local scene=scenes:at(start+i)
                local s=scene:getNameParameter():getValue()
                if not mappedName(s) then show=false break end
                titles[i]={s,scene:getColorParameter():getValue()+1}
            end
        end
        if show then
            for i,t in pairs(titles) do virtual(ctx,"scene"..i,p,8+i*120,8,104,"center",t[2],t[1]) end
        end
        -- Only rows with known coordinates. The native panel handles its
        -- own vertical scrolling and does not expose a pixel offset to Lua.
        local first=page.GroupBank*8
        local names,patterns={},{}
        local groupOK,patternOK=true,true
        for col=0,min(7,groups:size()-first-1) do
            local idx=first+col
            local group=groups:at(idx)
            local name=group:getDisplayName()
            if not mappedName(name) then groupOK=false end
            local muted=group:getMuteParameter():getValue()
            names[col]={NI.DATA.Group.getLabel(idx),name,
                idx==focus and 18 or (muted and 20 or group:getColorParameter():getValue()+1),
                idx==focus and 18 or (muted and 20 or 19)}
            local bank=group:getPatterns()
            if bank:size()>8 then patternOK=false end
            if patternOK then
                for row=0,bank:size()-1 do
                    local pat=bank:find(row)
                    local title=pat and pat:getNameParameter():getValue()
                    if not mappedName(title) then patternOK=false break end
                    patterns[#patterns+1]={col,row,title}
                end
            end
        end
        if groupOK then
            for i,g in pairs(names) do
                virtual(ctx,"gid"..i,p,8+120*i,234,24,"left",g[3],g[1])
                virtual(ctx,"gname"..i,p,34+120*i,234,80,"left",g[4],g[2])
            end
        end
        if patternOK then
            for i,t in ipairs(patterns) do
                virtual(ctx,i,p,7+t[1]*120,39+t[2]*24,104,"left",18,t[3])
            end
        end
        return show,patternOK,groupOK
    end
    local function arranger(page)
        local area=page.IdeaSpace or (page.Name=="ArrangerPageSectionsStudio" and page.GroupList)
        if not area then return end
        local ctx=page.udArranger
        if not ctx then
            ctx={rows={},tick=0}
            page.udArranger=ctx
        end
        if ctx.blocked then return end
        ctx.tick=ctx.tick+1
        local ok,err=pcall(function()
            local scenes,patterns,groups=ideaLayout(ctx,page)
            if page.IdeaSpace then
                if ctx.scenes~=scenes then area:setAttribute(SceneMask,scenes and "on" or "off") end
                if ctx.patterns~=patterns then area:setAttribute(PatternMask,patterns and "on" or "off") end
            end
            if ctx.groups~=groups then area:setAttribute(GroupMask,groups and "on" or "off") end
            ctx.scenes,ctx.patterns,ctx.groups=scenes,patterns,groups
            finish(ctx)
        end)
        if not ok then
            clear(ctx)
            ctx.blocked=true
            pcall(function()
                area:setAttribute(GroupMask,"off")
                if page.IdeaSpace then
                    area:setAttribute(SceneMask,"off")
                    area:setAttribute(PatternMask,"off")
                end
            end)
            print("UD816 arranger fallback "..tostring(err))
        end
    end
    -- These lists live outside the normal page hierarchy. Keep the system's
    -- selected row, scrolling, colours and touch behaviour.
    local function popup(ctx,cap)
        local data=cap.Data[cap:getFocusCap()]
        local names=data and data.CachedStrings
        if not names or #names==0 then return end
        local n=min(#names,cap.MaxItems)
        local focus=cap.CachedFocusItem
        local first=max(0,min(#names-n,(focus and focus~=NPOS and focus or 0)-floor(n/2)))
        local width=cap.FrameWidget:getWidth()
        if width<32 then return end
        local margin=cap.VectorWidget:getOuterMargin():getTop()
        for row=0,n-1 do
            local idx=first+row+1
            local color=data.Colors and data.Colors[idx]
            local ink=focus==idx-1 and 18 or (color and color+1 or 0)
            if data.LastItemInvalid and idx==#names then ink=19 end
            virtual(ctx,row,cap.FrameWidget,12,margin+2+row*cap.VectorItemHeight,width-23,"left",ink,names[idx] or "")
        end
        if not ctx.logged then
            print("UD816 popup "..width.." rows "..n.." step "..cap.VectorItemHeight)
            ctx.logged=true
        end
    end
    function UD816.dropdown(cap)
        if not cap or not cap.FrameWidget or not cap.FrameWidget:isVisible() then return end
        local ctx=cap.ud816
        if not ctx then ctx={rows={},tick=0} cap.ud816=ctx end
        if ctx.blocked or ctx.drawing then return end
        ctx.drawing=true
        ctx.tick=ctx.tick+1
        local ok,err=pcall(popup,ctx,cap)
        ctx.drawing=false
        if ok then finish(ctx) else
            ctx.blocked=true
            clear(ctx)
            print("UD816 popup fallback "..tostring(err))
            cap.VectorWidget:setAlign()
        end
    end
    local Size=NI.UTILS.Symbol("udsize")
    local function marker(parent,style)
        nextId=nextId+1
        local m=NI.GUI.insertLabel(parent,style.."_"..nextId)
        m:style("",style)
        m:setNoAlign(true)
        m:setVisible(false)
        return m
    end
    local function showNative(ctx,page)
        if ctx.band then ctx.band:setVisible(false) end
        if ctx.thumb then ctx.thumb:setVisible(false) end
        if ctx.background then ctx.background:setVisible(false) end
        if not page.RecentFiles then page.ResultList:setVisible(true) end
    end
    local function scroll(thumb,y,track,first,window,count)
        if count>window then
            local h=max(8,floor(track*window/count/4)*4)
            thumb:setAttribute(Size,"h"..h)
            thumb:setPos(475,y+floor((track-h)*first/(count-window)))
        end
        thumb:setVisible(count>window)
    end
    local function drawList(ctx,p,first,focus,count)
        if not ctx.band then ctx.band=marker(p,"UD816Band") end
        if not ctx.thumb then ctx.thumb=marker(p,"UD816Thumb") end
        local firstY=44
        ctx.band:setPos(241,firstY+(focus-first)*26)
        ctx.band:setVisible(true)
        scroll(ctx.thumb,firstY,203,first,8,count)
        for row,title in pairs(ctx.names) do
            virtual(ctx,row,p,251,firstY+3+26*row,216,"right",first+row==focus and 18 or 0,title)
        end
    end
    local function recents(ctx,page)
        -- getRecentsEnabled() tests visibility, so keep the vector live for
        -- the jog wheel, file loading and speech. Cover only its pixels.
        local v,p=page.RecentFiles,page.Screen.ScreenRight
        if not live(v) then showNative(ctx,page) return end
        local count,focus=NI.APP.getRecentFilesSize(),v:getFocusItem()
        if not focus or focus<0 or focus>=count then showNative(ctx,page) return end
        local first=max(0,min(count-8,focus-4))
        ctx.names={}
        for row=0,min(8,count)-1 do
            local s=NI.APP.getRecentFilenameAt(first+row)
            if not s or s=="" or s:find("[^ -~]") then showNative(ctx,page) return end
            ctx.names[row]=s
        end
        if not ctx.background then
            ctx.background=marker(p,"UD816RecentBG")
            ctx.background:setPos(240,36)
        end
        ctx.background:setVisible(true)
        drawList(ctx,p,first,focus,count)
        if not ctx.logged then
            print("UD816 recents synced")
            ctx.logged=true
        end
    end
    local function modules(ctx,page)
        -- The stock list reports nine complete rows while it clips the last
        -- one and shifts its item frames by a fraction of a row at the end.
        -- Drive both the selection and text from ModuleHelper's focus index.
        local v,p=page.ResultList,page.Screen.ScreenRight
        if not v or not v:isActive() then return end
        local count=ModuleHelper.getResultListSize()
        local focus=ModuleHelper.getCurrentModuleIndex()
        if not focus or focus<0 or focus>=count then
            showNative(ctx,page)
            return
        end
        local n=8
        local first=max(0,min(count-n,focus-4))
        local format=ModuleHelper.getSelectedFormat()
        local vendor=ModuleHelper.getCurrentVendor()
        local category=ModuleHelper.getCurrentType()
        if ctx.first~=first or ctx.focus~=focus or ctx.count~=count or ctx.rev~=page.udRevision or
            ctx.format~=format or ctx.vendor~=vendor or ctx.category~=category then
            ctx.names={}
            ctx.native=false
            for row=0,min(n,count)-1 do
                local name=ModuleHelper.moduleNameAt(first+row) or ""
                name=name:gsub("®",""):gsub("™",""):gsub("–","-"):gsub("’","'")
                if name=="" or name:find("[^ -~]") then ctx.native=true end
                ctx.names[row]=name
            end
            ctx.first,ctx.count,ctx.focus,ctx.rev=first,count,focus,page.udRevision
            ctx.format,ctx.vendor,ctx.category=format,vendor,category
        end
        if ctx.native then showNative(ctx,page) return end
        drawList(ctx,p,first,focus,count)
        if v:isVisible() then v:setVisible(false) end
        if not ctx.logged then
            print("UD816 modules synced")
            ctx.logged=true
        end
    end
    local function presets(ctx,page)
        local p,v=page.PluginBar,page.PresetList
        if not live(v) or not live(p) then return end
        local model=App:getDatabaseFrontend():getBrowserModel():getResultListModel()
        local count,focus=model:getItemCount(),model:getFocusItem()
        local first=max(0,min(count-5,focus-2))
        if ctx.focus~=focus or ctx.count~=count or ctx.rev~=page.udPresetRevision then
            ctx.names={}
            for row=0,min(5,count-first)-1 do ctx.names[row]=model:getItemName(first+row) or "" end
            ctx.count,ctx.focus,ctx.rev=count,focus,page.udPresetRevision
        end
        for row,s in pairs(ctx.names or {}) do
            virtual(ctx,row,p,265,10+26*row,202,"right",first+row==focus and 18 or 0,s)
        end
    end
    local function pageLists(page)
        local module=page.Name=="ModulePageStudio"
        local recent=page.RecentFiles
        if not module and not recent and not page.PresetList then return end
        local ctx=page.udList
        if not ctx then ctx={rows={},tick=0} page.udList=ctx end
        if ctx.blocked or ctx.drawing then return end
        ctx.drawing=true
        ctx.tick=ctx.tick+1
        local ok,err=pcall(module and modules or recent and recents or presets,ctx,page)
        ctx.drawing=false
        if ok then finish(ctx) else
            ctx.blocked=true
            clear(ctx)
            print("UD816 page list fallback "..tostring(err))
            if module or recent then showNative(ctx,page) end
            local v=module and page.ResultList or page.PresetList
            if v then v:setAlign() end
        end
    end
    -- The horizontal strip is shared by the module picker and control page.
    -- A strip that scrolls needs the native per-item position, so only replace
    -- the text from the outer bar when all items fit on the left display.
    local function slots(ctx,page)
        local stack=page.SlotStack
        if not stack or stack.udFailed or not stack.udNames or not live(stack.PluginList) or not MaschineHelper:isShowingPlugins() then return end
        local chain=NI.DATA.StateHelper.getFocusChainSlots(App)
        if not chain or chain:size()>2 then return end
        local selected=NI.DATA.StateHelper.getFocusSlotIndex(App)
        local x=0
        for i=0,chain:size()-1 do
            local item=stack.udNames[i]
            local slot=chain:at(i)
            if not item then
                x=x+stack:listItemLength(i)
            else
                if slot and item.width>=48 then
                    local active=slot:getActiveParameter():getValue()
                    local ink=not active and 20 or (selected==i and 0 or 19)
                    virtual(ctx,"slot"..i,page.Screen.ScreenLeft.DisplayBar,x+29,11,min(480-x-29,item.width-39),"left",ink,item.title)
                end
                x=x+item.width
            end
        end
    end
    local function productTiles(ctx,page)
        if not page.ProductList or not live(page.ProductList) then return end
        local first=page.ProductList:getItemOffset()*3
        local size=BrowseHelper.getProductCount()
        local focus=BrowseHelper.getFocusProductIndex()
        for i=0,min(5,size-first-1) do
            local index=first+i
            local name=BrowseHelper.getProductName(index)
            if name and name~="" then
                local cached=page.udProducts and page.udProducts[index%24]
                local title
                local selected=index==focus
                if cached and cached.id==index and cached.name==name then
                    title=cached.title
                    selected=cached.selected
                else
                    title=ResourceHelper.getVBShortName(name,page:getProductDisplayName(name)) or name
                end
                virtual(ctx,"product"..i,page.Screen.ScreenLeft.DisplayBar,26+(i%3)*153,9+floor(i/3)*96,
                    120,"left",selected and 18 or 0,title)
            end
        end
    end

    local function tagLayout(page)
        local attr=App:getDatabaseFrontend():getBrowserModel():getAttributesModel()
        local cap=page.Controller.CapacitiveList:getFocusCap() or 5
        local category=BrowseHelper.getFileType()
        local modes=category==NI.DB3.FILE_TYPE_INSTRUMENT or category==NI.DB3.FILE_TYPE_EFFECT
        local first=modes and cap==7 and 2 or 0
        local last=modes and cap~=7 and 1 or 2
        local pos,row,anchor=0,0,0
        local result={}
        for group=first,last do
            local n=attr:getActiveAttributeCount(group)
            if n>512 or attr:getAttributeSelectionCount(group)>1 then return nil end
            if n>0 then
                if #result>0 then pos=0 row=row+2 end
                local selected=attr:getActiveIndexOfFocusAttribute(group)
                if group==cap-5 then anchor=row end
                for index=0,n-1 do
                    local name=attr:getActiveAttributeName(group,index)
                    if not name or name=="" or name:find("[^ -~]") then return nil end
                    local length=min(#name,56)
                    if pos+length>56 then pos=0 row=row+1 end
                    local hit=index==selected
                    if hit and group==cap-5 then anchor=row end
                    result[#result+1]={s=name,x=12+8*pos,row=row,width=length*8,hit=hit,group=group}
                    pos=pos+length+2
                end
            end
        end
        if #result==0 then return nil end
        return result,min(max(row-6,0),max(0,anchor-3)),row+1
    end
    local function tags(ctx,page)
        local p=page.Screen.ScreenRight.DisplayBar
        local rows,first,count=tagLayout(page)
        if not rows then return false end
        -- The hidden native tag cloud normally masks the product's colour.
        -- Keep a constant contrast even for light Reaktor and Dirt artwork.
        if not ctx.bands.bg then
            ctx.bands.bg=marker(p,"UD816TagsBG")
            ctx.bands.bg:setPos(0,0)
        end
        ctx.bands.bg:setVisible(true)
        local used={bg=true}
        local drawn=0
        for _,item in ipairs(rows) do
            local i=item.row-first
            if i>=0 and i<7 then
                local y=8+26*i
                if item.hit then
                    local id=item.group
                    local band=ctx.bands[id]
                    if not band then
                        band=marker(p,"UD816Tag")
                        ctx.bands[id]=band
                    end
                    used[id]=true
                    band:setAttribute(Size,"w"..(min(#item.s,56)+1))
                    band:setPos(item.x-4,y)
                    band:setVisible(true)
                end
                drawn=drawn+1
                virtual(ctx,drawn,p,item.x,y+3,item.width,"left",item.hit and 18 or 19,item.s)
            end
        end
        if drawn==0 then return false end
        if count>7 then
            local thumb=ctx.bands.scroll or marker(p,"UD816Thumb")
            ctx.bands.scroll=thumb
            scroll(thumb,8,180,first,7,count)
            used.scroll=true
        end
        for key,b in pairs(ctx.bands) do if not used[key] then b:setVisible(false) end end
        if not ctx.logged then
            ctx.logged=true
            print("UD816 browser tags "..drawn.." items")
        end
        return true
    end
    local function browserTags(page)
        local widget=page.CapacitiveTagBrowser
        if not widget then return end
        local ctx=page.udTags
        local shown=page:isShowingTagBrowser()
        if not shown and not ctx then return end
        if not ctx then
            ctx={tick=0,rows={},bands={}}
            page.udTags=ctx
        end
        if ctx.blocked then return end
        if not shown and not ctx.visible then return end
        ctx.tick=ctx.tick+1
        local ok,painted=true,false
        if shown then ok,painted=pcall(tags,ctx,page) end
        if ok and painted then
            finish(ctx)
            if widget:isVisible() then widget:setVisible(false) end
            ctx.visible=true
        else
            if not ok then
                ctx.blocked=true
                print("UD816 tags fallback "..tostring(painted))
            end
            for _,b in pairs(ctx.bands) do b:setVisible(false) end
            clear(ctx)
            if shown and not widget:isVisible() then widget:setVisible(true) end
            ctx.visible=false
        end
    end
