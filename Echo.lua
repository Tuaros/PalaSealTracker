--------------------------------------------------------------------------
-- Echo dots, for the Retribution talent Unsealed Wrath: every melee swing stores a copy of the active Seal
-- (up to 3, for 15 seconds) and a swing with another Seal releases them all. Up to three dots show the
-- stored copies in the stored Seal's colour, shaped to match that Seal's crescent style.
--
-- Buffs are hidden from addons in combat, so the copies are counted from PLAYER_SWING. The event is used
-- only as "a swing happened": what it carries can be hidden too, so a miss is counted like a hit.
-- Without the talent nothing is shown and the swing event is not even registered.
--------------------------------------------------------------------------

local _, ns = ...

local ECHO_TALENT = 1310735   -- Unsealed Wrath
local MAX_ECHOES, ECHO_TIME = 3, 15
local POP_TIME = 0.25

local echo = { seal = nil, stacks = 0, expires = 0 }
ns.echo = echo

local frame = CreateFrame("Frame", nil, UIParent)
frame:SetFrameStrata("MEDIUM")
frame:Hide()
ns.echoFrame = frame

local dots = {}
for i = 1, MAX_ECHOES do
    local dot = {}
    dot.glow = frame:CreateTexture(nil, "BORDER")
    dot.glow:SetTexture(ns.MEDIA .. "pip_glow.png")
    dot.glow:SetBlendMode("ADD")
    dot.tint = frame:CreateTexture(nil, "ARTWORK", nil, 0)
    dot.body = frame:CreateTexture(nil, "ARTWORK", nil, 2)
    dots[i] = dot
end
ns.echoDots = dots

-- Shape of a Seal's dots: the one chosen for it, or the one that belongs to its crescent style
function ns.PipStyle(seal)
    local key = ns.db and ns.db.pips[seal]
    if key and ns.STYLE_BY_KEY[key] then return key end
    return ns.Theme(seal)
end

-- A dot is two pictures: tint (glass, runes, fire, coloured rim) takes the Seal colour, body (metal, bone,
-- stone and the highlights) lies on top in its own colours.
function ns.PaintPip(body, tint, seal, key)
    local r, g, b = ns.Color(seal)
    local file = ns.MEDIA .. "pip_" .. (key or ns.PipStyle(seal))
    tint:SetTexture(file .. "_tint.png")
    tint:SetVertexColor(r + (1 - r) * 0.15, g + (1 - g) * 0.15, b + (1 - b) * 0.15)
    body:SetTexture(file .. ".png")
end

local function PlaceDot(i, scale)
    local size = ns.db.echoSize
    local x = (i - (MAX_ECHOES + 1) / 2) * size * 1.3
    local dot = dots[i]
    for _, texture in ipairs({ dot.tint, dot.body }) do
        texture:ClearAllPoints()
        texture:SetPoint("CENTER", frame, "CENTER", x, 0)
        texture:SetSize(size * scale, size * scale)
    end
    dot.glow:ClearAllPoints()
    dot.glow:SetPoint("CENTER", frame, "CENTER", x, 0)
    dot.glow:SetSize(size * 2 * scale, size * 2 * scale)
end

--------------------------------------------------------------------------
-- Showing them. The OnUpdate script only runs while the newest dot pops in or the dots pulse.
--------------------------------------------------------------------------

local pop    -- { i, t } while the newest dot pops in
local demo   -- { seal, stacks } while the options show an example

local function Current()
    if demo then return demo.seal, demo.stacks end
    if ns.hasEcho and ns.db.echoPips and echo.seal and GetTime() < echo.expires then return echo.seal, echo.stacks end
end

local function Animate(_, elapsed)
    local _, stacks = Current()
    if not stacks then ns.RefreshEcho() return end
    if pop then
        pop.t = pop.t + elapsed
        local p = math.min(1, pop.t / POP_TIME)
        PlaceDot(pop.i, 1 + 0.7 * (1 - p) ^ 2)
        if p >= 1 then pop = nil end
    end
    local ready = ns.db.echoReady > 0 and stacks >= ns.db.echoReady
    if ready then
        local strength = (math.sin(GetTime() * 6) + 1) / 2
        for i = 1, stacks do dots[i].glow:SetAlpha(0.35 + 0.65 * strength) end
    elseif not pop then
        frame:SetScript("OnUpdate", nil)
    end
end

function ns.RefreshEcho()
    local db = ns.db
    if not db then return end
    local seal, stacks = Current()
    -- the same rules as the crescents, except for the test
    local outside = not demo and not ns.state.inCombat and not ns.optionsOpen
    if not seal or not (db.enabled or demo) or (outside and db.visibility == "combat") then
        pop = nil
        frame:SetScript("OnUpdate", nil)
        frame:Hide()
        return
    end
    frame:ClearAllPoints()
    frame:SetPoint("BOTTOM", ns.display, "TOP", 0, db.echoY)
    frame:SetSize(db.echoSize * 1.3 * MAX_ECHOES, db.echoSize)
    frame:SetAlpha(db.alpha * (outside and db.visibility == "fade" and db.oocAlpha or 1))
    local r, g, b = ns.Color(seal)
    for i, dot in ipairs(dots) do
        local filled = i <= stacks
        ns.PaintPip(dot.body, dot.tint, seal)
        for _, texture in ipairs({ dot.tint, dot.body }) do
            texture:SetDesaturated(not filled)
            texture:SetAlpha(filled and 1 or 0.25)
            texture:SetShown(filled or db.echoEmpty)
        end
        dot.glow:SetVertexColor(r, g, b)
        dot.glow:SetAlpha(0.5)
        dot.glow:SetShown(filled)
        if not (pop and pop.i == i) then PlaceDot(i, 1) end
    end
    frame:Show()
    local ready = db.echoReady > 0 and stacks >= db.echoReady
    frame:SetScript("OnUpdate", (pop or ready) and Animate or nil)
end

--------------------------------------------------------------------------
-- Counting
--------------------------------------------------------------------------

local function Clear()
    echo.seal, echo.stacks, echo.expires = nil, 0, 0
    ns.RefreshEcho()
end

local function OnSwing()
    local now = GetTime()
    if echo.seal and now >= echo.expires then echo.seal, echo.stacks = nil, 0 end
    local active = ns.state.seal
    if active and now >= ns.state.expires then active = nil end
    if not active then ns.RefreshEcho() return end   -- no Seal: nothing stored, nothing released
    local before = echo.stacks
    if echo.seal ~= active then
        echo.seal, echo.stacks = active, 1            -- another Seal releases the old copies
        before = 0
    else
        echo.stacks = math.min(MAX_ECHOES, echo.stacks + 1)
    end
    echo.expires = now + ECHO_TIME
    if echo.stacks > before then pop = { i = echo.stacks, t = 0 } end
    ns.RefreshEcho()
    local expires = echo.expires
    C_Timer.After(ECHO_TIME + 0.05, function()
        if echo.expires == expires then Clear() end
    end)
end

-- "Test" in the options: the dots fill one by one, with or without the talent
function ns.TestEcho(seal)
    local mine = { seal = seal or ns.preview or ns.state.seal or ns.state.lastSeal or "RIGHTEOUSNESS", stacks = 1 }
    demo = mine
    pop = { i = 1, t = 0 }
    ns.RefreshEcho()
    for i = 2, MAX_ECHOES do
        C_Timer.After((i - 1) * 0.6, function()
            if demo ~= mine then return end
            mine.stacks = i
            pop = { i = i, t = 0 }
            ns.RefreshEcho()
        end)
    end
    C_Timer.After(5, function() if demo == mine then ns.StopEchoTest() end end)
end

function ns.StopEchoTest()
    demo, pop = nil, nil
    ns.RefreshEcho()
end

--------------------------------------------------------------------------
-- The talent
--------------------------------------------------------------------------

local function Yes(fn, ...)
    if type(fn) ~= "function" then return false end
    local ok, value = pcall(fn, ...)
    return ok and not ns.Secret(value) and value and true or false
end

local function KnowsTalent()
    if Yes(IsPlayerSpell, ECHO_TALENT) or Yes(C_SpellBook and C_SpellBook.IsSpellKnown, ECHO_TALENT)
        or Yes(IsSpellKnown, ECHO_TALENT) then
        return true
    end
    -- old-style talent trees: look for it by name
    if type(GetNumTalentTabs) ~= "function" or type(GetNumTalents) ~= "function" or type(GetTalentInfo) ~= "function" then return false end
    local wanted = ns.SpellName(ECHO_TALENT) or "Unsealed Wrath"
    local ok, found = pcall(function()
        for tab = 1, GetNumTalentTabs() do
            for i = 1, GetNumTalents(tab) do
                local name, _, _, _, rank = GetTalentInfo(tab, i)
                if name == wanted and type(rank) == "number" and rank > 0 then return true end
            end
        end
        return false
    end)
    return ok and found or false
end

local events = CreateFrame("Frame")
ns.echoEvents = events
local watching = false
local swingEvent   -- true / false: could the swing event be registered

-- Swings are only watched with the talent and the option on
function ns.UpdateEcho()
    ns.hasEcho = not ns.otherClass and KnowsTalent()
    local watch = ns.hasEcho and ns.db.echoPips and true or false
    if watch ~= watching then
        watching = watch
        if watch then
            swingEvent = pcall(events.RegisterEvent, events, "PLAYER_SWING")
        else
            pcall(events.UnregisterEvent, events, "PLAYER_SWING")
        end
    end
    if not watch then Clear() else ns.RefreshEcho() end
end

local lastSwing   -- for /pst echo: what the last swing event carried

events:SetScript("OnEvent", function(_, event, ...)
    if not ns.db then return end
    if event == "PLAYER_SWING" then
        if not watching then return end
        local parts = {}
        for i = 1, math.min(8, select("#", ...)) do
            local value = select(i, ...)
            parts[i] = ns.Secret(value) and "hidden" or tostring(value)
        end
        lastSwing = #parts > 0 and table.concat(parts, ", ") or "nothing"
        OnSwing()
    elseif event == "PLAYER_DEAD" then
        Clear()
    elseif event == "PLAYER_EQUIPMENT_CHANGED" then
        if (...) == 16 then Clear() end   -- another main-hand weapon loses the copies
    else
        local had = ns.hasEcho
        ns.UpdateEcho()
        if had ~= ns.hasEcho and ns.RefreshOptions then ns.RefreshOptions() end
    end
end)

function ns.InitEcho()
    -- not every client knows every event
    for _, event in ipairs({ "PLAYER_ENTERING_WORLD", "PLAYER_DEAD", "PLAYER_EQUIPMENT_CHANGED", "SPELLS_CHANGED",
        "PLAYER_TALENT_UPDATE", "CHARACTER_POINTS_CHANGED", "TRAIT_CONFIG_UPDATED" }) do
        pcall(events.RegisterEvent, events, event)
    end
    ns.UpdateEcho()
end

function ns.PrintEcho()
    ns.UpdateEcho()
    print("|cfff5c542PalaSealTracker|r Unsealed Wrath: " .. (ns.hasEcho and "|cff44ff44learned|r" or "|cffffcc00not found|r")
        .. ", dots " .. (ns.db.echoPips and "on" or "off")
        .. ", stored: " .. (echo.seal and (echo.stacks .. "x " .. ns.SEAL_LABELS[echo.seal]) or "none")
        .. (swingEvent == false and ", |cffff4444this client has no swing event|r" or "")
        .. ", last swing carried: " .. (lastSwing or "no swing seen yet"))
end
