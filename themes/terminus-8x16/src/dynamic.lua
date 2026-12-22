    local function finish(ctx)
        for _,r in pairs(ctx.rows) do if r.seen~=ctx.tick then hide(r) end end
    end
    -- A stale widget must not interrupt cleanup of the remaining controls.
    local function visible(w,value)
        if w then pcall(function() w:setVisible(value) end) end
    end
    local function unmask(w,key)
        if w then pcall(function() w:setAttribute(key,"off") end) end
    end
    local function resetRow(r)
        if not r then return end
        unmask(r.w,Mask)
        for _,c in ipairs(r.cells) do visible(c.label,false) end
        r.used=0
        r.value,r.source=nil,nil
    end
    local function clear(ctx)
        for _,r in pairs(ctx.rows) do resetRow(r) end
    end
    local SceneMask=NI.UTILS.Symbol("udscene")
    local PatternMask=NI.UTILS.Symbol("udpattern")
    local GroupMask=NI.UTILS.Symbol("udgroup")
    local function mappedName(s)
        return s and s~="" and not s:find("[^ -~]")
    end
    -- This context belongs only to the 240 px title column. Reuse up to
    -- three rows and never touch them from the controller timer.
    local function drawTitle(ctx,parent,name)
        ctx.tick=ctx.tick+1
        local lines={}
        if mappedName(name) and #name<=44 then
            local s=name:upper():gsub(" +"," "):match("^ *(.-) *$")
            while #s>0 and #lines<3 do
                local n=#s
                if n>14 then
                    local space=s:sub(1,15):match(".*() ")
                    n=space and space-1 or 14
                end
                lines[#lines+1]=s:sub(1,n)
                s=s:sub(n+1):gsub("^ +","")
            end
            if #s>0 then lines={} end
        end
        for i,s in ipairs(lines) do
            virtual(ctx,i,parent,0,72-16*#lines+32*(i-1),240,"center",0,s)
        end
        finish(ctx)
        return #lines>0
    end
    function UD816.moduleTitle(page,name)
        local ctx=page.udTitleRows
        if not ctx then
            if not name or name=="" then return false end
            ctx={rows={},tick=0,large=true}
            page.udTitleRows=ctx
        end
        if ctx.blocked then return false end
        if ctx.name==name then return ctx.drawn end
        local ok,drawn=pcall(drawTitle,ctx,page.PluginBar,name)
        if not ok then
            ctx.blocked=true
            clear(ctx)
            print("UD816 title fallback "..tostring(drawn))
            return false
        end
        ctx.name,ctx.drawn=name,drawn
        return drawn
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
        local titles=ctx.titles
        local lastScene=min(7,scenes:size()-start-1)
        if show then
            for i=0,lastScene do
                local scene=scenes:at(start+i)
                local s=scene:getNameParameter():getValue()
                if not mappedName(s) then show=false break end
                titles[i]=s
                ctx.colors[i]=scene:getColorParameter():getValue()+1
            end
        end
        if show then
            for i=0,lastScene do virtual(ctx,"scene"..i,p,8+i*120,8,104,"center",ctx.colors[i],titles[i]) end
        end
        -- Only rows with known coordinates. The native panel handles its
        -- own vertical scrolling and does not expose a pixel offset to Lua.
        local first=page.GroupBank*8
        local names,patterns=ctx.names,ctx.patternNames
        local lastGroup,total=min(7,groups:size()-first-1),0
        local groupOK,patternOK=true,true
        for col=0,lastGroup do
            local idx=first+col
            local group=groups:at(idx)
            local name=group:getDisplayName()
            if not mappedName(name) then groupOK=false end
            local muted=group:getMuteParameter():getValue()
            local g=names[col]
            if not g then g={} names[col]=g end
            g[1],g[2]=NI.DATA.Group.getLabel(idx),name
            g[3]=idx==focus and 18 or (muted and 20 or group:getColorParameter():getValue()+1)
            g[4]=idx==focus and 18 or (muted and 20 or 19)
            if patternOK then
                local bank=group:getPatterns()
                local n=bank:size()
                if n>8 then patternOK=false end
                for row=0,patternOK and n-1 or -1 do
                    local pat=bank:find(row)
                    local title=pat and pat:getNameParameter():getValue()
                    if not mappedName(title) then patternOK=false break end
                    total=total+1
                    local t=patterns[total]
                    if not t then t={} patterns[total]=t end
                    t[1],t[2],t[3]=col,row,title
                end
            end
        end
        if groupOK then
            for i=0,lastGroup do
                local g=names[i]
                virtual(ctx,"gid"..i,p,8+120*i,234,24,"left",g[3],g[1])
                virtual(ctx,"gname"..i,p,34+120*i,234,80,"left",g[4],g[2])
            end
        end
        if patternOK then
            for i=1,total do
                local t=patterns[i]
                virtual(ctx,i,p,7+t[1]*120,39+t[2]*24,104,"left",18,t[3])
            end
        end
        return show,patternOK,groupOK
    end
    local function drawArranger(ctx,page,area)
        local scenes,patterns,groups=ideaLayout(ctx,page)
        if page.IdeaSpace then
            if ctx.scenes~=scenes then area:setAttribute(SceneMask,scenes and "on" or "off") end
            if ctx.patterns~=patterns then area:setAttribute(PatternMask,patterns and "on" or "off") end
        end
        if ctx.groups~=groups then area:setAttribute(GroupMask,groups and "on" or "off") end
        ctx.scenes,ctx.patterns,ctx.groups=scenes,patterns,groups
        finish(ctx)
    end
    local function restoreArranger(page,ctx)
        ctx.blocked=true
        clear(ctx)
        local area=page.IdeaSpace or page.GroupList
        unmask(area,GroupMask)
        if page.IdeaSpace then
            unmask(area,SceneMask)
            unmask(area,PatternMask)
        end
    end
    local function arranger(page)
        local area=page.IdeaSpace or (page.Name=="ArrangerPageSectionsStudio" and page.GroupList)
        if not area then return end
        local ctx=page.udArranger
        if not ctx then
            ctx={rows={},tick=0,titles={},colors={},names={},patternNames={}}
            page.udArranger=ctx
        end
        if ctx.blocked then return end
        ctx.tick=ctx.tick+1
        local ok,err=pcall(drawArranger,ctx,page,area)
        if not ok then
            restoreArranger(page,ctx)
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
    local function drawPopup(ctx,cap)
        if not cap.FrameWidget:isVisible() then return end
        ctx.tick=ctx.tick+1
        popup(ctx,cap)
        finish(ctx)
    end
    function UD816.dropdown(cap)
        if not cap or not cap.FrameWidget then return end
        local ctx=cap.ud816
        if not ctx then ctx={rows={},tick=0} cap.ud816=ctx end
        if ctx.blocked or ctx.drawing then return end
        ctx.drawing=true
        local ok,err=pcall(drawPopup,ctx,cap)
        ctx.drawing=false
        if not ok then
            ctx.blocked=true
            clear(ctx)
            print("UD816 popup fallback "..tostring(err))
            realign(cap.VectorWidget)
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
        if ctx.drawn then
            visible(ctx.band,false)
            visible(ctx.thumb,false)
            visible(ctx.background,false)
            ctx.drawn=false
        end
        if page.Name=="ModulePageStudio" then visible(page.ResultList,true) end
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
        if not ctx.drawn or ctx.bandFirst~=first or ctx.bandFocus~=focus or ctx.bandCount~=count then
            ctx.drawn=true
            ctx.band:setPos(241,firstY+(focus-first)*26)
            ctx.band:setVisible(true)
            scroll(ctx.thumb,firstY,203,first,8,count)
            ctx.bandFirst,ctx.bandFocus,ctx.bandCount=first,focus,count
        end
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
        ctx.names=ctx.names or {}
        for row=min(8,count),7 do ctx.names[row]=nil end
        for row=0,min(8,count)-1 do
            local s=NI.APP.getRecentFilenameAt(first+row)
            if not s or s=="" or s:find("[^ -~]") then showNative(ctx,page) return end
            ctx.names[row]=s
        end
        if not ctx.background then
            ctx.background=marker(p,"UD816RecentBG")
            ctx.background:setPos(240,36)
        end
        if not ctx.drawn then ctx.background:setVisible(true) end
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
        if not v or not v:isActive() then
            if v then showNative(ctx,page) end
            return
        end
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
    local function restoreList(page,ctx)
        ctx.blocked=true
        clear(ctx)
        ctx.drawn=true
        showNative(ctx,page)
        realign(page.PresetList or page.ResultList)
    end
    local function drawPageList(fn,ctx,page)
        fn(ctx,page)
        finish(ctx)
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
        local ok,err=pcall(drawPageList,module and modules or recent and recents or presets,ctx,page)
        ctx.drawing=false
        if not ok then
            restoreList(page,ctx)
            print("UD816 page list fallback "..tostring(err))
        end
    end
    -- Match the vector's complete columns on both PLUG-IN and module pages.
    -- Cache by screen column so growing a chain does not allocate more glyphs.
    local function slots(ctx,page)
        local stack=page.SlotStack
        if not stack or stack.udFailed or not stack.udNames or not live(stack.PluginList) or not MaschineHelper:isShowingPlugins() then return end
        local chain=NI.DATA.StateHelper.getFocusChainSlots(App)
        if not chain then return end
        local selected=NI.DATA.StateHelper.getFocusSlotIndex(App)
        local first,width=stack.udFirst,stack.udWidth
        for col=0,floor(480/width)-1 do
            local i=first+col
            local title=stack.udNames[i]
            if title and i<chain:size() then
                local slot=chain:at(i)
                local active=slot:getActiveParameter():getValue()
                local ink=not active and 20 or (selected==i and 0 or 19)
                virtual(ctx,"slot"..col,page.Screen.ScreenLeft.DisplayBar,col*width+29,11,width-39,"left",ink,title)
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

    -- DB notifications invalidate names even if the new list is the same
    -- length. Selection, file type and capacitive focus also change between
    -- notifications. Never retain database handles across callbacks.
    local function tagLayout(ctx,page)
        local attr=App:getDatabaseFrontend():getBrowserModel():getAttributesModel()
        local cap=page.Controller.CapacitiveList:getFocusCap() or 5
        local category=BrowseHelper.getFileType()
        local modes=category==NI.DB3.FILE_TYPE_INSTRUMENT or category==NI.DB3.FILE_TYPE_EFFECT
        local first=modes and cap==7 and 2 or 0
        local last=modes and cap~=7 and 1 or 2
        local rebuild=not ctx.valid or ctx.revision~=page.udTagRevision or ctx.category~=category
            or ctx.firstGroup~=first or ctx.lastGroup~=last
        local changed=ctx.cap~=cap
        for group=first,last do
            local n=attr:getActiveAttributeCount(group)
            if n>512 or attr:getAttributeSelectionCount(group)>1 then return false end
            local index=n>0 and attr:getActiveIndexOfFocusAttribute(group) or -1
            if ctx.counts[group]~=n then rebuild=true end
            if ctx.selected[group]~=index then changed=true end
            ctx.counts[group],ctx.selected[group]=n,index
        end
        local items=ctx.items
        if rebuild then
            local pos,row,total=0,0,0
            for group=first,last do
                local n=ctx.counts[group]
                if n>0 and total>0 then pos=0 row=row+2 end
                ctx.starts[group]=total+1
                for index=0,n-1 do
                    local name=attr:getActiveAttributeName(group,index)
                    if not mappedName(name) then return false end
                    local length=min(#name,56)
                    if pos+length>56 then pos=0 row=row+1 end
                    total=total+1
                    local item=items[total]
                    if not item then item={} items[total]=item end
                    item.s,item.x,item.row,item.width=name,12+8*pos,row,length*8
                    item.group,item.index=group,index
                    pos=pos+length+2
                end
            end
            if total==0 then return false end
            ctx.total,ctx.height=total,row+1
            ctx.firstGroup,ctx.lastGroup=first,last
            ctx.revision,ctx.category,ctx.valid=page.udTagRevision,category,true
        elseif not changed and ctx.visible then
            return true
        end
        ctx.cap=cap
        local group,anchor=cap-5,0
        if group>=first and group<=last and ctx.counts[group]>0 then
            local i=ctx.selected[group]
            if not i or i<0 or i>=ctx.counts[group] then i=0 end
            anchor=items[ctx.starts[group]+i].row
        end
        local top=min(max(ctx.height-7,0),max(0,anchor-3))
        -- Find the first visible tag without walking the entire cloud.
        local lo,hi=1,ctx.total
        while lo<hi do
            local mid=floor((lo+hi)/2)
            if items[mid].row<top then lo=mid+1 else hi=mid end
        end
        return items,top,lo
    end
    local function tags(ctx,page)
        local p=page.Screen.ScreenRight.DisplayBar
        local rows,first,start=tagLayout(ctx,page)
        if not rows or rows==true then return rows end
        ctx.tick=ctx.tick+1
        local count=ctx.height
        -- The hidden native tag cloud normally masks the product's colour.
        -- Keep a constant contrast even for light Reaktor and Dirt artwork.
        if not ctx.bands.bg then
            ctx.bands.bg=marker(p,"UD816TagsBG")
            ctx.bands.bg:setPos(0,0)
        end
        if not ctx.visible then ctx.bands.bg:setVisible(true) end
        local used=ctx.used
        used.bg,used.scroll=true,false
        used[0],used[1],used[2]=false,false,false
        local drawn=0
        for j=start,ctx.total do
            local item=rows[j]
            local i=item.row-first
            if i>=7 then break end
            local hit=item.index==ctx.selected[item.group]
            local y=8+26*i
            if hit then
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
            virtual(ctx,drawn,p,item.x,y+3,item.width,"left",hit and 18 or 19,item.s)
        end
        if drawn==0 then return false end
        if count>7 then
            local thumb=ctx.bands.scroll or marker(p,"UD816Thumb")
            ctx.bands.scroll=thumb
            scroll(thumb,8,180,first,7,count)
            used.scroll=true
        end
        for key,b in pairs(ctx.bands) do if not used[key] then b:setVisible(false) end end
        finish(ctx)
        -- Move unused cells to the page pool after hiding them. A transition
        -- needs at most two viewports (2 x 7 rows x 56 cells).
        for _,r in pairs(ctx.rows) do
            for i=#r.cells,r.used+1,-1 do
                ctx.free[#ctx.free+1]=r.cells[i]
                r.cells[i]=nil
            end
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
            ctx={tick=0,rows={},bands={},free={},counts={},selected={},items={},starts={},used={}}
            page.udTags=ctx
        end
        if ctx.blocked then return end
        if not shown and not ctx.visible then return end
        local ok,painted=true,false
        if shown then ok,painted=pcall(tags,ctx,page) end
        if ok and painted then
            if widget:isVisible() then widget:setVisible(false) end
            ctx.visible=true
        else
            if not ok then
                ctx.blocked=true
                print("UD816 tags fallback "..tostring(painted))
            end
            ctx.valid=false
            if ctx.visible or not ok then
                for _,b in pairs(ctx.bands) do visible(b,false) end
                clear(ctx)
            end
            if shown then visible(widget,true) end
            ctx.visible=false
        end
    end
