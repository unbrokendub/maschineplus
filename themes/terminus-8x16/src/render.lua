-- Only active pages are painted. Native controls keep their text, state and handlers.
local UD816 = {}
do
    local Frame=NI.UTILS.Symbol("udframe")
    local Ink=NI.UTILS.Symbol("udink")
    local Mask=NI.UTILS.Symbol("udmask")
    local floor,min,max=math.floor,math.min,math.max
    local nextId=0
    local empty={}
    local words={}
    local inks,frames={},{}
    for i=0,20 do inks[i]="c"..i end
    for i=0,95 do frames[i]="g"..i end
    local function noop() end
    local function realign(v)
        if v then pcall(function() v:setAlign() end) end
    end
    local function live(w)
        return w and w:isActive() and w:isVisible()
    end
    local function text(w)
        if not live(w) then return "" end
        local s=w:getText() or ""
        if s:find("[^ -~]") then
            s=s:gsub("♯","#"):gsub("♭","b"):gsub("−","-"):gsub("…","..."):gsub("–","-"):gsub("∞","inf"):gsub("°","o"):gsub("★",string.char(127))
        end
        return s
    end
    local function hide(r)
        if r.used==0 then return end
        r.w:setAttribute(Mask,"off")
        for i=1,r.used do r.cells[i].label:setVisible(false) end
        r.used=0
        r.value,r.source=nil,nil
    end
    local function line(ctx,parent,w,x,y,width,align,ink,s)
        if not parent or not w or width<8 then return end
        s=s or text(w)
        local r=ctx.rows[w]
        if r and r.source==s and r.origin==x and r.y==y and r.width==width and
            r.align==align and r.ink==ink and r.used>0 then
            r.seen=ctx.tick
            return
        end
        if s=="" or s:find("[^ -\127]") then return end
        local origin,source=x,s
        local advance=ctx.large and 16 or 8
        local n=floor(width/advance)
        if #s>n then s=n>3 and (s:sub(1,n-2).."..") or s:sub(1,n) end
        if align=="center" then x=x+floor((width-#s*advance)/2)
        elseif align=="right" then x=x+width-#s*advance end
        if not r then
            r={w=w,used=0,cells={}}
            ctx.rows[w]=r
        end
        r.seen=ctx.tick
        r.source,r.origin,r.width,r.align=source,origin,width,align
        if r.value==s and r.x==x and r.y==y and r.ink==ink then return end
        -- Reuse the first glyph widget for a whole label. Match the displayed
        -- text after clipping and keep the original width for alignment.
        local bank=not ctx.large and words[ink]
        local word=bank and bank[s]
        local used=word and 1 or #s
        local sheet=word and word[1] or ink
        for i=1,used do
            local c=r.cells[i]
            if not c and ctx.free and #ctx.free>0 then
                -- Only tags share a pool. They all have the same parent.
                c=table.remove(ctx.free)
                r.cells[i]=c
            end
            if not c then
                nextId=nextId+1
                local l=NI.GUI.insertLabel(parent,"UD816_"..nextId)
                c={label=l}
                r.cells[i]=c
                l:style("",ctx.large and "UD816Title" or "UD816Glyph")
                l:setNoAlign(true)
            end
            local l=c.label
            local code=word and word[2] or s:byte(i)-32
            if c.ink~=sheet then
                -- Bind the smaller frame first so even an eager style resolver
                -- never indexes outside either strip during a transition.
                if c.code and code<c.code then l:setAttribute(Frame,frames[code]) c.code=code end
                l:setAttribute(Ink,word and sheet or inks[ink] or "c"..ink)
                c.ink=sheet
            end
            if c.code~=code then l:setAttribute(Frame,frames[code]) c.code=code end
            local col=x+(i-1)*advance
            if c.x~=col or c.y~=y then l:setPos(col,y) c.x=col c.y=y end
            if i>r.used then l:setVisible(true) end
        end
        for i=used+1,r.used do r.cells[i].label:setVisible(false) end
        if r.used==0 then w:setAttribute(Mask,"on") end
        r.x,r.y,r.ink,r.value,r.used=x,y,ink,s,used
    end
    local function buttons(ctx,sc)
        for _,group in ipairs(sc.udHeaders or empty) do
            if live(group.bar) then
                for _,item in ipairs(group.list) do
                    local w=item.w
                    if item.arrow and live(item.arrow.Label) then
                        line(ctx,group.parent,item.arrow.Label,item.x+24+(group.offset or 0),8,192,"center",17)
                    elseif live(w) then
                        local style=w:getStyle()
                        if style~="ArrowRight" and style~="ArrowLeft" and style~="BrowseIcon" and
                            (style:find("^Head") or style=="ScreenButton" or style=="PreviousButton" or style=="NextButton" or style=="PerformToggle") then
                            local color=(w:isSelected() or style=="HeadFixed") and 18 or (w:isEnabled() and 17 or 20)
                            line(ctx,group.parent,w,item.x+6+(group.offset or 0),8,108,"center",color)
                        end
                    end
                end
            end
        end
    end
    local function cpuValue(b,s,warning)
        local ctx,w=b.udContext,b.CPUValue
        if not ctx or ctx.blocked or not w then return end
        local r=ctx.rows[w]
        s=s or text(w)
        if warning==nil then warning=live(b.CPUWarningIcon) end
        if warning or s=="" then
            if r then hide(r) end
        else
            line(ctx,b.udBar,w,b.udCPUx-40,4,40,"right",0,s)
        end
    end
    local function right(ctx,p,x,w,s,col,gap)
        if s=="" then return x end
        local n=min(144,#s*8)
        line(ctx,p,w,x-n,4,n,"right",col,s)
        return x-n-gap
    end
    local function unsupported(s)
        return s:find("[^ -~]")~=nil
    end
    local function info(ctx,b)
        if not b then return end
        local p=b.udBar
        if not live(p) then b.udCPU=nil return end
        -- Snapshot each native label once. Keep the whole bar native if it
        -- contains unsupported characters so the two layouts cannot overlap.
        local number,name=text(b.GroupSoundNumber),text(b.GroupSoundName)
        local title,value=text(b.LabelTitle),text(b.LabelValue)
        local transport,cpu,caption=text(b.Transport),text(b.CPUValue),text(b.CPUTitle)
        if unsupported(number) or unsupported(name) or unsupported(title) or unsupported(value)
            or unsupported(transport) or unsupported(cpu) or unsupported(caption) then
            b.udCPU=nil
            return
        end
        local x=right(ctx,p,470,b.Transport,transport,b.udScene or 0,10)
        x=right(ctx,p,x,b.LabelTitle,title,19,5)
        x=right(ctx,p,x,b.LabelValue,value,b.udValue or 0,18)
        if live(b.SceneTempoLockIcon) then x=x-21 end
        x=right(ctx,p,x,b.CPUTitle,caption,19,5)
        if b.CPUValue then
            local warning=live(b.CPUWarningIcon)
            b.udContext,b.udCPUx,b.udCPU=ctx,x,cpuValue
            cpuValue(b,cpu,warning)
            if warning or cpu~="" then x=x-50 end
        end
        if live(b.ScanWheel) then x=x-26 end
        line(ctx,p,b.GroupSoundNumber,0,4,24,"center",18,number)
        local left=live(b.GroupSoundNumber) and 34 or 8
        local width=min(x-left-6,b.GroupSoundName:getWidth()-8)
        line(ctx,p,b.GroupSoundName,left,4,width,"left",b.udName or 0,name)
    end
    local function params(ctx,sc)
        for _,v in ipairs(sc.ParameterWidgets or empty) do
            if v.MainBar and live(v.MainBar) then
                local n=104
                if live(v.MacroAssigned) then n=n-16 end
                if live(v.Modulated) then n=n-16 end
                line(ctx,v.MainBar,v.Name,9,0,n,"left",19)
                local val,unit=text(v.Value),text(v.Unit)
                if not unsupported(val) and not unsupported(unit) then
                    local u=min(#unit,5)*8
                    local avail=104-u-(u>0 and 8 or 0)
                    line(ctx,v.MainBar,v.Value,9,18,avail,"left",0,val)
                    line(ctx,v.MainBar,v.Unit,17+min(avail,8*#val),18,u,"left",19,unit)
                end
            end
        end
        for i,w in ipairs(sc.ParameterGroupName or empty) do
            local side=i<=4 and sc.ScreenLeft or sc.ScreenRight
            local bar=side.ParamBar or (sc.udParamBars and sc.udParamBars[i<=4 and 1 or 2])
            if live(bar) and live(w) then
                local col=(i-1)%4
                local width=min(480-120*col,max(120,w:getWidth()))
                local label=text(w)
                local pages=col==3 and label:find("%d+/%d+")
                line(ctx,bar,w,120*col+10,5,width-20,pages and "right" or "left",pages and 19 or 0,label)
            end
        end
    end
    local function virtual(ctx,key,parent,x,y,width,align,ink,s)
        ctx.virtual=ctx.virtual or {}
        local k=ctx.virtual[key]
        if not k then
            k={setAttribute=noop}
            ctx.virtual[key]=k
        end
        line(ctx,parent,k,x,y,width,align,ink,s)
    end
    -- A multiline label stays native unless every line fits. In particular,
    -- never crop the end of a confirmation or a file name in a warning.
    local function wrapMessage(s)
        if not s or s=="" or #s>550 then return end
        s=s:gsub("\r\n","\n")
        if s:find("[^ -~\n]") then return end
        local lines={}
        for part in (s.."\n"):gmatch("(.-)\n") do
            local paragraph=part
            while #paragraph>55 do
                local cut=paragraph:sub(1,56):match("^.*() ")
                if not cut or cut<2 then return end
                lines[#lines+1]=paragraph:sub(1,cut-1)
                paragraph=paragraph:sub(cut+1)
            end
            lines[#lines+1]=paragraph
        end
        if #lines<=10 then return lines end
    end
    local function message(ctx,parent,w,s,center,side,limit)
        if not s or not live(w) then return end
        local cache=ctx[side]
        if not cache or cache.source~=s then
            cache={source=s,lines=wrapMessage(s),keys={}}
            ctx[side]=cache
        end
        local lines=cache.lines
        if not lines or #lines>limit then return end
        local y=center-8-10*(#lines-1)
        local first=true
        for i,v in ipairs(lines) do
            if v~="" then
                if first then
                    line(ctx,parent,w,20,y,440,"center",0,v)
                    first=false
                else
                    local key=cache.keys[i] or (side..i)
                    cache.keys[i]=key
                    virtual(ctx,key,parent,20,y,440,"center",0,v)
                end
            end
            y=y+20
        end
    end
    local function dialog(ctx,sc,page)
        local title=page.udTitle or page.LeftText
        local icon=live(page.Icon)
        message(ctx,sc.ScreenLeft,page.LeftLabel,title,icon and 201 or 136,"dialogLeft",icon and 4 or 10)
        if page.Name=="TextInputPage" then
            -- Only read the public display label in ordinary entry mode.
            -- Leave password handling and unsupported text entirely to NI.
            if page.IsPasswordMode or not live(page.TextBox) then return end
            local value=page.TextBox:getText() or ""
            if unsupported(value) then return end
            -- The native trailing cursor must stay visible during long edits.
            line(ctx,page.Container,page.TextBox,12,32,456,"left",18,value:sub(-57))
        else
            message(ctx,sc.ScreenRight,page.RightLabel,page.udMessage or page.RightText,153,"dialogRight",10)
        end
    end
    local function extra(ctx,sc,page)
        if page.PluginBar and page.SoundInfoLabel and not page.GrooveOverviewVisible then
            line(ctx,sc.ScreenRight.DisplayBar,page.SoundInfoLabel,21,4,443,"right",0)
        end
        if page.Name=="TextInputPage" or page.Name=="SaveDialogPageStudio" or page.Name=="ModalDialogPage" then
            dialog(ctx,sc,page)
        elseif page.UserChordInfoLabel then
            line(ctx,sc.ScreenLeft.DisplayBar,page.UserChordInfoLabel,5,5,464,"left",0)
        end
        if page.ParamBarLeft and page.ParamBarRight and page.ParamLabels then
            for i,w in ipairs(page.ParamLabels) do
                local p=i<=4 and page.ParamBarLeft or page.ParamBarRight
                if live(p) and w:getStyle()=="BrowserParam" then
                    line(ctx,p,w,120*((i-1)%4)+7,11,106,"center",w:isEnabled() and 0 or 19)
                end
            end
        end
        if live(page.PatternInfoBar) then
            local pattern=NI.DATA.StateHelper.getFocusEventPattern(App)
            local ink=pattern and (pattern:getColorParameter():getValue()+1) or 0
            line(ctx,sc.ScreenRight,page.PatternInfoBar,20,39,448,"left",ink)
        end
        if page.Name=="SettingsPage" and page.Tabs and page.CurrentIndex then
            local tab=page.Tabs[page.CurrentIndex]
            if tab and live(tab.WiFiStatusLabel) then
                line(ctx,sc.ScreenRight,tab.WiFiStatusLabel,0,181,240,"center",0)
            end
        end
        if page.TileStates and page.Tiles and page.Details then
            for i,w in ipairs(page.TileStates) do
                line(ctx,sc.ScreenLeft,w,(i-1)*120,165,120,"center",w:isSelected() and 0 or 19)
            end
            if live(page.Details) then
                line(ctx,sc.ScreenRight,page.DetailTitle,122,64,350,"left",0)
                line(ctx,sc.ScreenRight,page.DetailState,122,89,350,"left",19)
            end
        end
    end
    -- LISTS
    local function restoreStrip(ctx,stack)
        stack.udFailed=true
        if ctx.virtual then
            for i=0,2 do resetRow(ctx.rows[ctx.virtual["slot"..i]]) end
        end
        realign(stack.PluginList)
    end
    local function restoreBrowser(ctx,page)
        ctx.skipList=true
        for _,key in pairs(ctx.resultKeys or empty) do resetRow(ctx.rows[key]) end
        if ctx.virtual then
            for i=0,5 do resetRow(ctx.rows[ctx.virtual["product"..i]]) end
        end
        realign(page.ResultList)
        realign(page.ProductList)
    end
    local function restorePage(ctx,page)
        ctx.blocked=true
        clear(ctx)
        for _,key in pairs(ctx.keys or empty) do visible(key.native,true) end
        if page.udArranger then restoreArranger(page,page.udArranger) end
        if page.udList then restoreList(page,page.udList) end
        if page.udTags then
            local tags=page.udTags
            tags.blocked=true
            clear(tags)
            for _,b in pairs(tags.bands) do visible(b,false) end
            visible(page.CapacitiveTagBrowser,true)
        end
        if page.SlotStack then restoreStrip(ctx,page.SlotStack) end
        if page.ResultsFrame then restoreBrowser(ctx,page) end
        realign(page.GroupVector)
        realign(page.SoundVector)
        realign(page.PresetList)
    end
    local function refresh(ctx,sc,page)
        ctx.tick=ctx.tick+1
        if page.GroupVector and page.SoundVector and sc.RootBar then
            mixer(ctx,sc,page)
            finish(ctx)
            return
        end
        if page.IdeaSpace then
            for i,g in ipairs(sc.udHeaders or empty) do g.offset=(i-1)*480 end
        end
        buttons(ctx,sc)
        arranger(page)
        info(ctx,sc.ScreenLeft.InfoBar)
        info(ctx,sc.ScreenRight.InfoBar)
        params(ctx,sc)
        extra(ctx,sc,page)
        if page.ResultsFrame and not ctx.skipList then
            local ok,err=pcall(browser,ctx,page)
            if not ok then
                restoreBrowser(ctx,page)
                print("UD816 list "..tostring(err))
            end
        end
        browserTags(page)
        pageLists(page)
        if page.SlotStack and not page.SlotStack.udFailed then
            local ok,err=pcall(slots,ctx,page)
            if not ok then
                restoreStrip(ctx,page.SlotStack)
                print("UD816 strip fallback "..tostring(err))
            end
        end
        grid(ctx,sc)
        sample(ctx,page)
        finish(ctx)
    end
    function UD816.update(page)
        local sc=page and page.Screen
        if not sc or not ((sc.ScreenLeft and sc.ScreenRight) or (page.GroupVector and page.SoundVector and sc.RootBar)) then return end
        if not sc.ud816 then
            sc.ud816={rows={},tick=0}
            print("UD816 page "..tostring(page.Name))
        end
        local ctx=sc.ud816
        if ctx.blocked or ctx.refreshing then return end
        if page.ResultsFrame or page.PresetList or page.Name=="ModulePageStudio" or page.Name=="TextInputPage" then page.udRefresh=UD816.update end
        ctx.refreshing=true
        local ok,err=pcall(refresh,ctx,sc,page)
        ctx.refreshing=false
        if not ok then
            restorePage(ctx,page)
            print("UD816 fallback "..tostring(page.Name).." "..tostring(err))
        end
    end
end
