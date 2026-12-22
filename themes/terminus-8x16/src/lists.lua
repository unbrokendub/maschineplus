    -- Vector widgets are recycled by NI. Only keep glyphs for visible slots.
    local function overlay(ctx,p,key,w,x,y,width,align,ink,s)
        s=s or ""
        if unsupported(s) then s=s:gsub("−","-"):gsub("∞","inf"):gsub("…","..."):gsub("♯","#"):gsub("♭","b") end
        if s=="" or unsupported(s) then
            if not w:isVisible() then w:setVisible(true) end
            return
        end
        ctx.keys=ctx.keys or {}
        local k=ctx.keys[key]
        if not k then
            k={setAttribute=noop}
            ctx.keys[key]=k
        end
        k.native=w
        line(ctx,p,k,x,y,width,align,ink,s)
        if w:isVisible() then w:setVisible(false) end
        return ctx.rows[k]
    end
    local function browser(ctx,page)
        productTiles(ctx,page)
        if page.CapacitiveTagBrowser and page:isShowingTagBrowser() then return end
        local v,p=page.ResultList,page.ResultsFrame
        if not v or not p or not live(p) or not live(v) then return end
        if not ctx.browserReady then
            ctx.browserReady=true
            v:setAlign()
        end
        local count=BrowseHelper.getResultListSize()
        local focus=BrowseHelper.getResultListFocusItem()
        local first=max(0,min(count-7,focus-3))
        if ctx.revision~=page.udResultsRevision or ctx.focus~=focus or ctx.count~=count then
            local model=App:getDatabaseFrontend():getBrowserModel():getResultListModel()
            ctx.results=ctx.results or {}
            ctx.selected=ctx.selected or {}
            for i=0,6 do
                ctx.results[i]=nil
                local name=first+i<count and model:getItemName(first+i) or ""
                if name~="" and not name:find("[^ -~]") then
                    ctx.results[i]=name
                    -- The white band uses isItemSelected, which can differ
                    -- from the scroll focus while changing instruments.
                    ctx.selected[i]=model:isItemSelected(first+i)
                end
            end
            ctx.revision,ctx.focus,ctx.count=page.udResultsRevision,focus,count
        end
        ctx.resultKeys=ctx.resultKeys or {}
        for i,name in pairs(ctx.results or empty) do
            local key=ctx.resultKeys[i] or {setAttribute=noop}
            ctx.resultKeys[i]=key
            line(ctx,p,key,265,11+26*i,202,"right",ctx.selected[i] and 18 or 0,name)
        end
    end
    local function formatNumber(w)
        local raw=w:getText() or ""
        if not raw:find("[^ -~]") then return raw end
        local s=raw:gsub("−","-"):gsub("–","-"):gsub("∞","inf"):gsub("°","o")
            :gsub(" "," "):gsub(" "," "):gsub(" "," ")
            :gsub("◀","L"):gsub("▶","R"):gsub("◄","L"):gsub("►","R")
            :gsub("←","L"):gsub("→","R"):gsub("↔","C"):gsub("•","C")
        return s
    end
    local function mixValue(ctx,sc,key,w,x,muted)
        local s=formatNumber(w)
        overlay(ctx,sc.RootBar,key.."value",w,x+4,253,112,"center",muted and 19 or 0,s)
    end
    local function bank(ctx,sc,v,group,sounds)
        local first=v:getOffset()
        local cache=group and ctx.groupBank or ctx.soundBank
        local revision=v.udRevision
        local reuse=revision and cache.revision==revision and cache.first==first
        for i=0,7 do
            local id=first+i
            local s=v.udState and v.udState[id]
            local keys=cache[i]
            if s and s.Visible and not s.IsAdd then
                local controls=group~=sounds and s.ControlsVisible
                local item
                if reuse and keys.ready then
                    if keys.short then keys.short.seen=ctx.tick end
                    if keys.long then keys.long.seen=ctx.tick end
                    if controls then item=v:getAt(id) end
                else
                    item=v:getAt(id)
                    keys.ready=item~=nil
                    if item then
                        local y=group and 7 or 37
                        local ink=s.Muted and 19 or (s.Focused and 18 or s.Color)
                        keys.short=overlay(ctx,sc.RootBar,keys.id,item:getNameShort(),i*120+7,y,24,"left",ink,s.NameShort)
                        keys.long=overlay(ctx,sc.RootBar,keys.name,item:getNameLong(),i*120+32,y,80,"left",s.Focused and 18 or (s.Muted and 19 or 17),s.NameLong)
                    end
                end
                if item and controls then
                    mixValue(ctx,sc,keys.prefix,item:getValueLabel(),i*120,s.Muted)
                    local peak=item:getHeadRoom()
                    if peak and peak.getText then
                        overlay(ctx,sc.RootBar,keys.peak,peak,i*120+18,94,84,"center",item:getIsClipping() and 0 or 20,formatNumber(peak))
                    end
                end
            else
                keys.ready=false
            end
        end
        cache.revision,cache.first=revision,first
    end
    local function bankKeys(side)
        local cache={}
        for i=0,7 do
            local prefix=side..i
            cache[i]={prefix=prefix,id=prefix.."id",name=prefix.."name",peak=prefix.."peak"}
        end
        return cache
    end
    local function mixer(ctx,sc,page)
        local sounds=page:isShowingSounds()
        if not ctx.attached then
            ctx.attached=true
            ctx.groupBank,ctx.soundBank=bankKeys("G"),bankKeys("S")
            ctx.valueChanged=function(vector,id,w,state)
                local group=vector==page.GroupVector
                if group==page:isShowingSounds() then return end
                local col=id-vector:getOffset()
                if col<0 or col>7 then return end
                mixValue(ctx,sc,(group and "G" or "S")..col,w,col*120,state.Muted)
            end
        end
        bank(ctx,sc,page.GroupVector,true,sounds)
        if sounds then bank(ctx,sc,page.SoundVector,false,sounds) else ctx.soundBank.revision=nil end
    end
    local function grid(ctx,sc)
        for i,p in ipairs(sc.PadButtons or empty) do
            if p.udText and live(p) and p:getWidth()>=32 then
                local ink=p.udFocus and 18 or (p:isEnabled() and (p.udInk or 0) or 19)
                overlay(ctx,p,"pad"..i,p.Label,7,5,p:getWidth()-17,"left",ink,p.udText)
            end
        end
        for i,p in ipairs(sc.GroupButtons or empty) do
            if p.udText and live(p) and p:getWidth()>=32 then
                local ink=p.udFocus and 18 or (p:isEnabled() and (p.udInk or 0) or 19)
                overlay(ctx,p,"gid"..i,p.NameShort,7,4,p:getWidth()-14,"left",ink,p.NameShort:getText())
                overlay(ctx,p,"group"..i,p.NameLong,7,21,p:getWidth()-14,"left",ink,p.udText)
            end
        end
    end
    local function sample(ctx,page)
        local p=page.InfoBarRight
        if not p or not live(p) or not live(page.SampleName) then return end
        local val,title=text(page.SampleLengthValue),text(page.SampleLengthTitle)
        local name=text(page.SampleName)
        if (name..title..val):find("[^ -~]") then return end
        local n=min(144,#val*8)
        line(ctx,p,page.SampleName,10,4,376-n,"left",0,name)
        line(ctx,p,page.SampleLengthValue,397-n,4,n,"right",0,val)
        line(ctx,p,page.SampleLengthTitle,405,4,64,"left",19,title)
    end
