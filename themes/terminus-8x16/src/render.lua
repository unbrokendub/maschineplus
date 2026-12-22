-- Only active pages are painted. Native controls keep their text, state and handlers.
local UD816 = {}
do
    local Frame=NI.UTILS.Symbol("udframe")
    local Ink=NI.UTILS.Symbol("udink")
    local Mask=NI.UTILS.Symbol("udmask")
    local floor,min,max=math.floor,math.min,math.max
    local nextId=0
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
        r.value=nil
    end
    local function line(ctx,parent,w,x,y,width,align,ink,s)
        if not parent or not w or width<8 then return end
        s=s or text(w)
        if s=="" or s:find("[^ -\127]") then return end
        local n=floor(width/8)
        if #s>n then s=n>3 and (s:sub(1,n-2).."..") or s:sub(1,n) end
        if align=="center" then x=x+floor((width-#s*8)/2)
        elseif align=="right" then x=x+width-#s*8 end
        local r=ctx.rows[w]
        if not r then
            r={w=w,used=0,cells={}}
            ctx.rows[w]=r
        end
        r.seen=ctx.tick
        if r.value==s and r.x==x and r.y==y and r.ink==ink then return end
        for i=1,#s do
            local c=r.cells[i]
            if not c then
                nextId=nextId+1
                local l=NI.GUI.insertLabel(parent,"UD816_"..nextId)
                l:style("","UD816Glyph")
                l:setNoAlign(true)
                c={label=l}
                r.cells[i]=c
            end
            local l=c.label
            if c.ink~=ink then l:setAttribute(Ink,"c"..ink) c.ink=ink end
            local code=s:byte(i)-32
            if c.code~=code then l:setAttribute(Frame,"g"..code) c.code=code end
            local col=x+(i-1)*8
            if c.x~=col or c.y~=y then l:setPos(col,y) c.x=col c.y=y end
            if i>r.used then l:setVisible(true) end
        end
        for i=#s+1,r.used do r.cells[i].label:setVisible(false) end
        if r.used==0 then w:setAttribute(Mask,"on") end
        r.x,r.y,r.ink,r.value,r.used=x,y,ink,s,#s
    end
    local function buttons(ctx,sc)
        for _,group in ipairs(sc.udHeaders or {}) do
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
    local function cpuValue(b)
        local ctx,w=b.udContext,b.CPUValue
        if not ctx or ctx.blocked or not w then return end
        local r=ctx.rows[w]
        local s=text(w)
        if live(b.CPUWarningIcon) or s=="" then
            if r then hide(r) end
        else
            line(ctx,b.udBar,w,b.udCPUx-40,4,40,"right",0,s)
        end
    end
    local function info(ctx,b)
        if not b or not live(b.udBar) then return end
        local p=b.udBar
        local x=470
        local function right(w,col,gap)
            local s=text(w)
            if s=="" then return end
            local n=min(144,#s*8)
            x=x-n
            line(ctx,p,w,x,4,n,"right",col,s)
            x=x-gap
        end
        -- Icon widgets stay in NI's layout. Never unmask the entire bar
        -- when the overload indicator replaces the CPU percentage.
        local fields={b.GroupSoundNumber,b.GroupSoundName,b.LabelTitle,b.LabelValue,b.Transport,b.CPUValue,b.CPUTitle}
        for _,w in ipairs(fields) do if text(w):find("[^ -~]") then return end end
        right(b.Transport,b.udScene or 0,10)
        right(b.LabelTitle,19,5)
        right(b.LabelValue,b.udValue or 0,18)
        if live(b.SceneTempoLockIcon) then x=x-21 end
        right(b.CPUTitle,19,5)
        if b.CPUValue then
            b.udContext,b.udCPUx,b.udCPU=ctx,x,cpuValue
            cpuValue(b)
            if live(b.CPUWarningIcon) or live(b.CPUValue) then x=x-50 end
        end
        if live(b.ScanWheel) then x=x-26 end
        line(ctx,p,b.GroupSoundNumber,0,4,24,"center",18)
        local left=live(b.GroupSoundNumber) and 34 or 8
        local width=min(x-left-6,b.GroupSoundName:getWidth()-8)
        line(ctx,p,b.GroupSoundName,left,4,width,"left",b.udName or 0)
    end
    local function params(ctx,sc)
        for _,v in ipairs(sc.ParameterWidgets or {}) do
            if v.MainBar and live(v.MainBar) then
                local n=104
                if live(v.MacroAssigned) then n=n-16 end
                if live(v.Modulated) then n=n-16 end
                line(ctx,v.MainBar,v.Name,9,0,n,"left",19)
                local val,unit=text(v.Value),text(v.Unit)
                if not (val..unit):find("[^ -~]") then
                    local u=min(#unit,5)*8
                    local avail=104-u-(u>0 and 8 or 0)
                    line(ctx,v.MainBar,v.Value,9,18,avail,"left",0,val)
                    line(ctx,v.MainBar,v.Unit,17+min(avail,8*#val),18,u,"left",19,unit)
                end
            end
        end
        for i,w in ipairs(sc.ParameterGroupName or {}) do
            local side=i<=4 and sc.ScreenLeft or sc.ScreenRight
            local bar=side.ParamBar or (sc.udParamBars and sc.udParamBars[i<=4 and 1 or 2])
            if live(bar) and live(w) then
                local col=(i-1)%4
                local width=min(480-120*col,max(120,w:getWidth()))
                local pages=col==3 and text(w):find("%d+/%d+")
                line(ctx,bar,w,120*col+10,5,width-20,pages and "right" or "left",pages and 19 or 0)
            end
        end
    end
    local function extra(ctx,sc,page)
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
    local function refresh(ctx,sc,page)
        ctx.tick=ctx.tick+1
        if page.GroupVector and page.SoundVector and sc.RootBar then
            mixer(ctx,sc,page)
        else
        if page.IdeaSpace then
            for i,g in ipairs(sc.udHeaders or {}) do g.offset=(i-1)*480 end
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
                ctx.skipList=true
                print("UD816 list "..tostring(err))
                page.ResultList:setAlign()
                page.ProductList:setAlign()
            end
        end
        browserTags(page)
        pageLists(page)
        if page.SlotStack and not page.SlotStack.udFailed then
            local ok,err=pcall(slots,ctx,page)
            if not ok then
                page.SlotStack.udFailed=true
                print("UD816 strip fallback "..tostring(err))
                if page.SlotStack.PluginList then page.SlotStack.PluginList:setAlign() end
            end
        end
        grid(ctx,sc)
        sample(ctx,page)
        end
        for _,r in pairs(ctx.rows) do if r.seen~=ctx.tick then hide(r) end end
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
        if page.ResultsFrame or page.PresetList or page.Name=="ModulePageStudio" then page.udRefresh=UD816.update end
        ctx.refreshing=true
        local ok,err=pcall(refresh,ctx,sc,page)
        ctx.refreshing=false
        if not ok then
            ctx.blocked=true
            for _,r in pairs(ctx.rows) do
                pcall(function() r.w:setAttribute(Mask,"off") end)
                for _,c in ipairs(r.cells) do pcall(function() c.label:setVisible(false) end) end
            end
            if page.GroupVector and page.SoundVector then
                page.GroupVector:setAlign()
                page.SoundVector:setAlign()
            elseif page.ResultList and page.ResultsFrame then
                page.ResultList:setAlign()
            end
            print("UD816 fallback "..tostring(page.Name).." "..tostring(err))
        end
    end
end
