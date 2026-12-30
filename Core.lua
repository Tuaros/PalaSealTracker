--------------------------------------------------------------------------
-- PalaSealTracker: two glowing crescents, one on each side of your character, in the colour of your
-- active Paladin Seal (Seal - Character - Seal).
--
-- How the Seal is found
--   The Seal is detected from your own successful casts (UNIT_SPELLCAST_SUCCEEDED): casting a Seal
--   shows it and starts its timer, casting it again restarts the timer. This client does not let addons
--   read buffs reliably in combat, so in combat the timer decides when the Seal ends. Out of combat the
--   real buff is read after every change: that corrects the timer, notices a Seal that was cancelled,
--   and learns the true Seal duration, so the next in-combat timer uses it.
--
-- Why it is light
--   There is no loop that runs all the time. The only OnUpdate script runs while a Seal is active (to
--   count down), while a swap animation plays or while the "no Seal" warning shows in combat, and it
--   switches itself off afterwards. Nothing scans party members, nameplates, bags or the combat log.
--------------------------------------------------------------------------

local ADDON, ns = ...
PalaSealTracker = ns   -- handy for /dump while testing

local MEDIA = "Interface\\AddOns\\PalaSealTracker\\Media\\"
ns.MEDIA = MEDIA

ns.SEAL_ORDER = { "RIGHTEOUSNESS", "COMMAND", "CRUSADER", "JUSTICE", "WISDOM", "LIGHT", "FURY" }

ns.SEAL_LABELS = {
    RIGHTEOUSNESS = "Seal of Righteousness",
    COMMAND       = "Seal of Command",
    CRUSADER      = "Seal of the Crusader",
    JUSTICE       = "Seal of Justice",
    WISDOM        = "Seal of Wisdom",
    LIGHT         = "Seal of Light",
    FURY          = "Seal of Fury",
}

local SEAL_FILES = {
    RIGHTEOUSNESS = "righteousness", COMMAND = "command", CRUSADER = "crusader", JUSTICE = "justice",
    WISDOM = "wisdom", LIGHT = "light", FURY = "fury",
}

ns.DEFAULT_COLORS = {
    RIGHTEOUSNESS = { 1.00, 0.85, 0.10 },  -- gold
    COMMAND       = { 0.90, 0.10, 0.10 },  -- red
    CRUSADER      = { 1.00, 0.55, 0.00 },  -- orange
    JUSTICE       = { 0.20, 0.40, 1.00 },  -- blue
    WISDOM        = { 0.60, 0.20, 1.00 },  -- purple
    LIGHT         = { 1.00, 1.00, 1.00 },  -- white
    FURY          = { 0.80, 0.20, 0.60 },  -- magenta
}

-- Crescent styles. perSeal styles carry the Seal's own symbol (one picture per Seal); the others are
-- shared by all Seals and coloured by the Seal colour. "builtInFlames" styles already burn, so the
-- Flames option does nothing for them.
ns.STYLES = {
    { key = "simple",    label = "Simple",     perSeal = true, fire = "_simple_glow", core = "_simple_core" },
    { key = "holyflame", label = "Holy Flame", perSeal = true, fire = "_flame_fire", metal = "_flame_metal", core = "_flame_core", builtInFlames = true },
    { key = "radiant",   label = "Radiant" },
    { key = "runic",     label = "Runic",   metal = true },
    { key = "wing",      label = "Wing" },
    { key = "chain",     label = "Chains",  metal = true },
    { key = "blades",    label = "Blades",  metal = true },
    { key = "thorns",    label = "Thorns",  metal = true },
    { key = "shield",    label = "Shield",  metal = true },
    { key = "crystal",   label = "Crystal" },
    -- from SealGlow; with Flames on these use their own burning versions instead of the flames overlay
    { key = "bone",      label = "Bone",      metal = true, flameVariant = true },
    { key = "boneskull", label = "Bone Skull", metal = true, flameVariant = true },
    { key = "gravechain", label = "Grave Chain", metal = true, flameVariant = true },
    { key = "bonethorns", label = "Bone Thorns", metal = true, builtInFlames = true },
    { key = "classic",   label = "Classic",    flameVariant = true },
    { key = "feathered", label = "Feathered",  flameVariant = true },
    { key = "angelwing", label = "Angel Wing", flameVariant = true },
    { key = "runearc",   label = "Rune Arc",   flameVariant = true },
    { key = "holycross", label = "Holy Cross", flameVariant = true },
}
local STYLE_BY_KEY = {}
for index, style in ipairs(ns.STYLES) do style.index = index; STYLE_BY_KEY[style.key] = style end
ns.STYLE_BY_KEY = STYLE_BY_KEY

-- The look each Seal starts with, chosen to fit what the Seal does
ns.THEMATIC = {
    RIGHTEOUSNESS = { style = "radiant",   flames = false },  -- holy damage on every swing: radiant light
    CRUSADER      = { style = "holyflame", flames = true  },  -- the crusader's burning cross
    FURY          = { style = "shield",    flames = false },  -- absorb shield and taunt: a shield with a barrier
    COMMAND       = { style = "blades",    flames = false },  -- an extra weapon hit: a fan of blades
    JUSTICE       = { style = "chain",     flames = false },  -- stuns and slows: chains of justice
    LIGHT         = { style = "wing",      flames = false },  -- heals: angelic wings
    WISDOM        = { style = "runic",     flames = false },  -- restores mana: arcane runes
}

ns.ANIMATIONS = {
    { key = "none",  label = "None" },
    { key = "fade",  label = "Crossfade" },
    { key = "zoom",  label = "Zoom" },
    { key = "flip",  label = "Flip" },
    { key = "slide", label = "Sweep in" },
    { key = "flash", label = "Flash" },
}

-- How the "no Seal" warning moves
ns.WARN_EFFECTS = {
    { key = "blink",  label = "Blink" },
    { key = "beat",   label = "Heartbeat" },
    { key = "breathe", label = "Breathe" },
    { key = "steady", label = "Steady" },
}

-- When the crescents show
ns.VISIBILITY = {
    { key = "always", label = "Always" },
    { key = "combat", label = "In combat" },
    { key = "fade",   label = "Dim outside" },
}

-- The crescents empty while the Seal runs out
ns.DRAINS = {
    { key = "off",  label = "Off" },
    { key = "top",  label = "From the top" },
    { key = "ends", label = "From both ends" },
}

-- Sounds shortly before the Seal ends. id: used when the client does not know the name
ns.EXPIRY_SOUNDS = {
    { key = "ping",  label = "Ping",        kit = "MAP_PING",              id = 3175 },
    { key = "tell",  label = "Chime",       kit = "TELL_MESSAGE",          id = 3081 },
    { key = "ready", label = "Ready check", kit = "READY_CHECK",           id = 8960 },
    { key = "alarm", label = "Alarm",       kit = "ALARM_CLOCK_WARNING_3", id = 12889 },
}

-- Spell IDs of every Seal rank we know of. A rank that is not listed is matched by its name instead.
local SEAL_SPELL_IDS = {
    [20375] = "COMMAND", [20915] = "COMMAND", [20918] = "COMMAND", [20919] = "COMMAND", [20920] = "COMMAND", [20921] = "COMMAND",
    [21084] = "RIGHTEOUSNESS", [20287] = "RIGHTEOUSNESS", [20288] = "RIGHTEOUSNESS", [20289] = "RIGHTEOUSNESS",
    [20290] = "RIGHTEOUSNESS", [20291] = "RIGHTEOUSNESS", [20292] = "RIGHTEOUSNESS", [20293] = "RIGHTEOUSNESS",
    [21082] = "CRUSADER", [20162] = "CRUSADER", [20305] = "CRUSADER", [20306] = "CRUSADER", [20307] = "CRUSADER", [20308] = "CRUSADER",
    [20164] = "JUSTICE", [20165] = "LIGHT", [20166] = "WISDOM",
    [1311649] = "FURY", [1311656] = "FURY", [20163] = "FURY", [20419] = "FURY", [20420] = "FURY",
    [20421] = "FURY", [20422] = "FURY", [20423] = "FURY",
}

local SEAL_NAMES = {
    ["seal of righteousness"] = "RIGHTEOUSNESS", ["seal of command"] = "COMMAND",
    ["seal of the crusader"] = "CRUSADER", ["seal of crusader"] = "CRUSADER", ["seal of justice"] = "JUSTICE",
    ["seal of light"] = "LIGHT", ["seal of wisdom"] = "WISDOM", ["seal of fury"] = "FURY",
}

ns.DEFAULTS = {
    enabled = true, locked = true,
    size = 220, gap = 70, alpha = 1, x = 0, y = -10,
    showIdle = false, idleAlpha = 0.35,
    showTimer = true, warnPulse = true, warnSeconds = 5,
    duration = 30, learnDuration = true, combatCheck = true,
    missingWarn = true, warnEffect = "blink", warnEdges = true, edgeAlpha = 0.6, warnSound = false,
    warnColor = {}, idleColor = {},   -- empty: red / the Seal's own colour
    judgementGlow = true, judgementCD = 10,
    visibility = "always", oocAlpha = 0.35,
    drain = "off",
    expirySound = false, expirySoundKey = "ping", expiryCombat = true,
    echoPips = true, echoSize = 32, echoY = 6, echoEmpty = true, echoReady = 3,
    pips = {},   -- Echo dot shape per Seal; empty: the shape of the Seal's crescent style
    minimap = true, minimapAngle = 200,
    animation = "fade", animTime = 0.35,
    styles = {}, flames = {}, colors = {},
    optWidth = 480, optHeight = 620,
}
local DEFAULTS = ns.DEFAULTS
local MIN_DURATION, MAX_DURATION = 10, 120

local MIN_JUDGEMENT_CD, MAX_JUDGEMENT_CD = 5, 15
local MISSING_DELAY = 1.5   -- seconds in combat without a Seal before the warning starts
local DRAIN_DEMO = 3        -- seconds, preview of the emptying crescents
local FLARE_TIME = 1.2      -- length of the "Judgement is ready" flare

-- known: false until a Seal was cast or the buffs were read once (a /reload in combat hides the Seal)
local state = { seal = nil, lastSeal = nil, expires = 0, castAt = 0, spellID = nil }
ns.state = state

--------------------------------------------------------------------------
-- Settings
--------------------------------------------------------------------------

local function Secret(value)
    return issecretvalue and issecretvalue(value)
end
ns.Secret = Secret

local function InitDB()
    PalaSealTrackerDB = type(PalaSealTrackerDB) == "table" and PalaSealTrackerDB or {}
    local db = PalaSealTrackerDB
    db.judgementEnds = nil   -- removed option (Judgement does not end a Seal in WoW Forever)
    db.combatAuras = nil     -- replaced by combatCheck
    -- version 1.0 sizes were for a round emblem: start the crescents at their own default size
    if not db.crescentVersion then
        db.size, db.x, db.y, db.crescentVersion = nil, nil, nil, 1
        if db.animation == "spin" then db.animation = nil end
    end
    for key, value in pairs(DEFAULTS) do
        if db[key] == nil or type(db[key]) ~= type(value) then
            db[key] = type(value) == "table" and {} or value
        end
    end
    -- 1.1 had only "simple" / "detailed": keep the Seals that were switched to simple
    if type(db.themes) == "table" then
        db.styles = type(db.styles) == "table" and db.styles or {}
        for seal, theme in pairs(db.themes) do
            if theme == "simple" then db.styles[seal] = "simple" end
        end
        db.themes = nil
    end
    for seal, key in pairs(db.styles) do
        if not STYLE_BY_KEY[key] then db.styles[seal] = nil end
    end
    for seal, key in pairs(db.pips) do
        if not STYLE_BY_KEY[key] then db.pips[seal] = nil end
    end
    for key, list in pairs({ warnEffect = ns.WARN_EFFECTS, visibility = ns.VISIBILITY, drain = ns.DRAINS, expirySoundKey = ns.EXPIRY_SOUNDS }) do
        local known = false
        for _, choice in ipairs(list) do known = known or choice.key == db[key] end
        if not known then db[key] = DEFAULTS[key] end
    end
    ns.db = db
end

function ns.Theme(seal)
    local key = ns.db and ns.db.styles[seal]
    if key and STYLE_BY_KEY[key] then return key end
    local thematic = ns.THEMATIC[seal]
    return thematic and thematic.style or "simple"
end

function ns.Flames(seal)
    local value = ns.db and ns.db.flames[seal]
    if value == nil then
        local thematic = ns.THEMATIC[seal]
        value = thematic and thematic.flames or false
    end
    return value and true or false
end

function ns.Color(seal)
    local custom = ns.db and ns.db.colors[seal]
    if type(custom) == "table" and custom[1] and custom[2] and custom[3] then
        return custom[1], custom[2], custom[3]
    end
    local c = ns.DEFAULT_COLORS[seal] or { 1, 1, 1 }
    return c[1], c[2], c[3]
end

-- Colour of the "no Seal" warning (crescents and screen edges)
function ns.WarnColor()
    local c = ns.db.warnColor
    if c[1] and c[2] and c[3] then return c[1], c[2], c[3] end
    return 1, 0.05, 0.03
end

-- Colour of the last Seal while no Seal is active; nil = keep the Seal's own colour
function ns.IdleColor()
    local c = ns.db.idleColor
    if c[1] and c[2] and c[3] then return c[1], c[2], c[3] end
end

--------------------------------------------------------------------------
-- One crescent ("side"): a stack of up to three textures
--   fire  - tinted with the Seal colour, additive (flames or the soft glow)
--   metal - the gold blade and medallion, normal blend, not tinted (detailed style only)
--   core  - a lighter tint of the Seal colour, additive (white-hot lines and stars)
--   flash - a spare copy of the fire layer, only used by the Flash animation
--   ghost - a faint copy of the fire layer, shows the emptied part of a draining crescent
--------------------------------------------------------------------------

function ns.NewSide(parent, mirrored)
    local side = { mirrored = mirrored }
    side.ghost = parent:CreateTexture(nil, "BORDER", nil, -2)
    side.flames = parent:CreateTexture(nil, "BORDER", nil, 0)
    side.flamesCore = parent:CreateTexture(nil, "BORDER", nil, 2)
    side.fire = parent:CreateTexture(nil, "ARTWORK", nil, 0)
    side.metal = parent:CreateTexture(nil, "ARTWORK", nil, 2)
    side.core = parent:CreateTexture(nil, "ARTWORK", nil, 4)
    side.flash = parent:CreateTexture(nil, "ARTWORK", nil, 6)
    side.ghost:SetBlendMode("ADD")
    side.flames:SetBlendMode("ADD")
    side.flamesCore:SetBlendMode("ADD")
    side.fire:SetBlendMode("ADD")
    side.core:SetBlendMode("ADD")
    side.flash:SetBlendMode("ADD")
    side.metal:SetBlendMode("BLEND")
    side.list = { side.flames, side.flamesCore, side.fire, side.metal, side.core, side.flash }
    for _, tex in ipairs(side.list) do
        if mirrored then tex:SetTexCoord(1, 0, 0, 1) else tex:SetTexCoord(0, 1, 0, 1) end
    end
    if mirrored then side.ghost:SetTexCoord(1, 0, 0, 1) else side.ghost:SetTexCoord(0, 1, 0, 1) end
    side.ghost:Hide()
    side.flash:Hide()
    return side
end

-- style: a style key (nil = the Seal's own); flames: nil = the Seal's own setting
-- dim: the faded last Seal (own colour if one is set); warn: all in the warning colour
function ns.PaintSide(side, seal, styleKey, dim, flames, warn)
    local file = SEAL_FILES[seal]
    if not file then
        for _, tex in ipairs(side.list) do tex:Hide() end
        side.ghost:Hide()
        return
    end
    local style = STYLE_BY_KEY[styleKey or ns.Theme(seal)] or ns.STYLES[1]
    if flames == nil then flames = ns.Flames(seal) end
    flames = flames and not style.builtInFlames

    local r, g, b = ns.Color(seal)
    local tintMetal = warn
    if warn then
        r, g, b = ns.WarnColor()
        dim = true
    elseif dim and ns.IdleColor() then
        r, g, b = ns.IdleColor()
        tintMetal = true
    end
    local lr, lg, lb = r + (1 - r) * 0.6, g + (1 - g) * 0.6, b + (1 - b) * 0.6
    local fireFile, metalFile, coreFile
    if style.perSeal then
        fireFile = MEDIA .. file .. style.fire .. ".png"
        coreFile = MEDIA .. file .. style.core .. ".png"
        metalFile = style.metal and (MEDIA .. file .. style.metal .. ".png")
    else
        local base = MEDIA .. "style_" .. style.key .. ((flames and style.flameVariant) and "_flame" or "")
        fireFile = base .. "_fire.png"
        coreFile = base .. "_core.png"
        metalFile = style.metal and (base .. "_metal.png")
        if style.flameVariant then flames = false end   -- its own burning picture replaces the overlay
    end

    side.fire:SetTexture(fireFile)
    side.core:SetTexture(coreFile)
    side.flash:SetTexture(fireFile)
    side.ghost:SetTexture(fireFile)
    side.ghost:SetVertexColor(r, g, b)
    side.ghost:SetAlpha(0.22)   -- after the colour, which resets it
    if metalFile then
        side.metal:SetTexture(metalFile)
        if tintMetal then
            side.metal:SetVertexColor(0.3 + 0.7 * r, 0.3 + 0.7 * g, 0.3 + 0.7 * b)
        else
            side.metal:SetVertexColor(1, 1, 1)
        end
        side.metal:SetDesaturated(dim and true or false)
        side.metal:Show()
    else
        side.metal:Hide()
    end
    if flames then
        side.flames:SetTexture(MEDIA .. "overlay_flames_fire.png")
        side.flamesCore:SetTexture(MEDIA .. "overlay_flames_core.png")
        side.flames:SetVertexColor(r, g, b)
        side.flamesCore:SetVertexColor(lr, lg, lb)
        side.flames:SetDesaturated(dim and true or false)
        side.flamesCore:SetDesaturated(dim and true or false)
        side.flames:Show()
        side.flamesCore:Show()
    else
        side.flames:Hide()
        side.flamesCore:Hide()
    end
    side.flash:SetVertexColor(lr, lg, lb)
    side.fire:SetVertexColor(r, g, b)
    side.core:SetVertexColor(lr, lg, lb)
    side.fire:SetDesaturated(dim and true or false)
    side.core:SetDesaturated(dim and true or false)
    side.fire:Show()
    side.core:Show()
end

-- Places a side's textures: h = crescent height, gap = distance from the centre to the crescent's inner
-- edge. sx/sy scale it, out moves it further outward, flash = 0..1 strength of the Flash copy.
-- fill = 0..1 how much of the crescent is left, cut off from the top or from both ends.
function ns.PlaceSide(side, anchor, h, gap, sx, sy, out, flash, fill, bothEnds)
    local w = h / 2
    local x = gap + w / 2 + (out or 0)
    if side.mirrored then x = -x end
    fill = math.max(0.004, math.min(1, fill or 1))
    local width, height = math.max(1, w * (sx or 1)), math.max(1, h * (sy or 1))
    local top, bottom = 1 - fill, 1            -- the part of the picture that is still there
    if bothEnds then top, bottom = (1 - fill) / 2, (1 + fill) / 2 end
    local y = height * (0.5 - (top + bottom) / 2)
    local cropped = fill < 1
    for _, tex in ipairs(side.list) do
        tex:ClearAllPoints()
        tex:SetPoint("CENTER", anchor, "CENTER", x, y)
        tex:SetSize(width, math.max(1, height * fill))
        if cropped or side.cropped then
            if side.mirrored then tex:SetTexCoord(1, 0, top, bottom) else tex:SetTexCoord(0, 1, top, bottom) end
        end
    end
    side.cropped = cropped
    if cropped then
        side.ghost:ClearAllPoints()
        side.ghost:SetPoint("CENTER", anchor, "CENTER", x, 0)
        side.ghost:SetSize(width, height)
        side.ghost:Show()
    else
        side.ghost:Hide()
    end
    if flash and flash > 0 then
        local grow = 1 + 0.25 * flash
        side.flash:SetSize(width * grow, math.max(1, height * fill * grow))
        side.flash:SetAlpha(flash)
        side.flash:Show()
    else
        side.flash:Hide()
    end
end

--------------------------------------------------------------------------
-- The display: two "slots" (each a left + right crescent), so the old Seal can animate out while
-- the new one comes in
--------------------------------------------------------------------------

local display = CreateFrame("Frame", "PalaSealTrackerFrame", UIParent)
display:SetFrameStrata("MEDIUM")
display:SetClampedToScreen(true)
display:SetMovable(true)
display:RegisterForDrag("LeftButton")
display:Hide()
ns.display = display

-- Light along the screen edges for the "no Seal" warning: one picture behind the rest of the interface
local edges = CreateFrame("Frame", nil, UIParent)
edges:SetFrameStrata("BACKGROUND")
edges:SetAllPoints(UIParent)
edges:Hide()
edges.tex = edges:CreateTexture(nil, "BACKGROUND")
edges.tex:SetAllPoints()
edges.tex:SetTexture(MEDIA .. "edge_glow.png")
ns.edges = edges

local function NewSlot(level)
    local slot = CreateFrame("Frame", nil, display)
    slot:SetAllPoints()
    slot:SetFrameLevel(display:GetFrameLevel() + level)
    slot.left = ns.NewSide(slot, true)
    slot.right = ns.NewSide(slot, false)
    slot.fill = 1   -- how much of the crescents is left (they can empty with the Seal)
    slot:Hide()
    return slot
end

local cur, old = NewSlot(1), NewSlot(2)

local overlay = CreateFrame("Frame", nil, display)
overlay:SetAllPoints()
overlay:SetFrameLevel(display:GetFrameLevel() + 6)

local timerText = overlay:CreateFontString(nil, "OVERLAY")
timerText:SetPoint("BOTTOM", display, "BOTTOM", 0, 0)
timerText:Hide()

local dragText = overlay:CreateFontString(nil, "OVERLAY", "GameFontNormal")
dragText:SetPoint("BOTTOM", display, "TOP", 0, 2)
dragText:SetText("PalaSealTracker - drag me, then lock with /pst lock")
dragText:Hide()

local dragBorder = overlay:CreateTexture(nil, "BACKGROUND")
dragBorder:SetAllPoints()
dragBorder:SetColorTexture(1, 0.82, 0, 0.10)
dragBorder:Hide()

local function SetSlotTransform(slot, sx, sy, out, alpha, flash)
    local db = ns.db
    local bothEnds = db.drain == "ends"
    ns.PlaceSide(slot.left, slot, db.size, db.gap, sx, sy, out, flash, slot.fill, bothEnds)
    ns.PlaceSide(slot.right, slot, db.size, db.gap, sx, sy, out, flash, slot.fill, bothEnds)
    slot:SetAlpha(math.max(0, math.min(1, alpha or 1)))
end

local function ResetSlot(slot)
    SetSlotTransform(slot, 1, 1, 0, 1, 0)
end

-- mode: "active", "preview", "idle" (greyed) or "missing" (warning colour)
local function PaintSlot(slot, seal, mode)
    slot.seal = seal
    ns.PaintSide(slot.left, seal, nil, mode == "idle", nil, mode == "missing")
    ns.PaintSide(slot.right, seal, nil, mode == "idle", nil, mode == "missing")
end

--------------------------------------------------------------------------
-- Swap animations
--------------------------------------------------------------------------

local anim   -- { t, dur, kind, hasOld } while one is playing

local function EaseOut(p) return 1 - (1 - p) ^ 3 end

local function ApplyAnim(p)
    local e = EaseOut(p)
    local kind, size = anim.kind, ns.db.size
    local oldAlpha = anim.hasOld and 1 or 0
    if kind == "fade" then
        SetSlotTransform(old, 1, 1, 0, oldAlpha * (1 - p))
        SetSlotTransform(cur, 1, 1, 0, p)
    elseif kind == "zoom" then
        SetSlotTransform(old, 1 + 0.4 * e, 1 + 0.4 * e, 0, oldAlpha * (1 - e))
        SetSlotTransform(cur, 0.3 + 0.7 * e, 0.3 + 0.7 * e, 0, e)
    elseif kind == "flip" then
        local c = math.cos(p * math.pi)
        if c > 0 then
            SetSlotTransform(old, c, 1, 0, oldAlpha)
            SetSlotTransform(cur, 0.01, 1, 0, 0)
        else
            SetSlotTransform(old, 0.01, 1, 0, 0)
            SetSlotTransform(cur, -c, 1, 0, 1)
        end
    elseif kind == "slide" then
        -- the old crescents sweep outward and fade, the new ones sweep in from further out
        SetSlotTransform(old, 1, 1, size * 0.5 * e, oldAlpha * (1 - e))
        SetSlotTransform(cur, 1, 1, size * 0.5 * (1 - e), e)
    elseif kind == "flash" then
        SetSlotTransform(old, 1, 1, 0, oldAlpha * math.max(0, 1 - p * 3))
        SetSlotTransform(cur, 1, 1, 0, math.min(1, p * 3), 1 - e)
    end
end

local function FinishAnim()
    if not anim then return end
    anim = nil
    old:Hide()
    ResetSlot(old)
    ResetSlot(cur)
end

local function SwapTo(seal, mode, animate)
    if cur:IsShown() and cur.seal == seal then
        PaintSlot(cur, seal, mode)   -- same Seal: only the look changes; a running animation goes on
        return
    end
    FinishAnim()
    local kind = ns.db.animation
    if animate and kind ~= "none" then
        local hadOld = cur:IsShown() and cur.seal ~= nil
        old, cur = cur, old
        old:SetFrameLevel(display:GetFrameLevel() + 1)
        cur:SetFrameLevel(display:GetFrameLevel() + 2)
        cur.fill = 1
        PaintSlot(cur, seal, mode)
        cur:Show()
        if hadOld then old:Show() else old:Hide() end
        anim = { t = 0, dur = math.max(0.05, ns.db.animTime), kind = kind, hasOld = hadOld }
        ApplyAnim(0)
    else
        cur.fill = 1
        PaintSlot(cur, seal, mode)
        ResetSlot(cur)
        cur:Show()
        old:Hide()
    end
end

--------------------------------------------------------------------------
-- Countdown, pulse and expiry. The OnUpdate script only exists while it has work to do.
--------------------------------------------------------------------------

local flare   -- { t } while the "Judgement is ready" flare plays

local demo    -- { t } while the options preview the emptying crescents

-- Empties the crescents with the time left. Moves in steps of about one pixel, so most ticks do nothing.
local function UpdateFill()
    local db = ns.db
    local fill = 1
    if db.drain ~= "off" then
        if demo then
            fill = 1 - demo.t / DRAIN_DEMO
        elseif ns.mode == "active" and state.seal then
            fill = (state.expires - GetTime()) / math.max(1, state.total or db.duration)
        end
    end
    fill = math.max(0, math.min(1, math.ceil(fill * db.size) / db.size))
    if fill ~= cur.fill then
        cur.fill = fill
        if not anim and not flare then ResetSlot(cur) end
    end
end

-- Strength of the warning right now, 0..1. All effects stay slower than two flashes a second.
local function WarnStrength(kind)
    local t = GetTime()
    if kind == "steady" then return 1 end
    if kind == "breathe" then return (math.sin(t * 2.2) + 1) / 2 end
    if kind == "beat" then
        -- two beats close together, then a rest
        local p = t % 1.4
        local function beat(at, width) return math.max(0, 1 - math.abs(p - at) / width) end
        return math.max(beat(0.18, 0.18), 0.7 * beat(0.52, 0.20))
    end
    return (math.sin(t * 5) + 1) / 2
end

local function UpdateWarning()
    local db = ns.db
    local strength = WarnStrength(db.warnEffect)
    timerText:Hide()
    UpdateFill()
    display:SetAlpha((ns.baseAlpha or 1) * (0.3 + 0.7 * strength))
    if db.warnEffect == "beat" and not anim then
        local scale = 1 + 0.12 * strength
        SetSlotTransform(cur, scale, scale, 0, 1)
    end
    edges:SetAlpha(db.edgeAlpha * (0.1 + 0.9 * strength))
end

local function UpdateTimer()
    local db = ns.db
    if ns.mode == "missing" then UpdateWarning() return end
    UpdateFill()
    if ns.mode ~= "active" or not state.seal then
        timerText:Hide()
        if not anim then display:SetAlpha(ns.baseAlpha or 1) end
        return
    end
    local left = state.expires - GetTime()
    if db.showTimer and left > 0 then
        timerText:SetText(left >= 10 and string.format("%d", math.floor(left)) or string.format("%.1f", left))
        if left <= db.warnSeconds then timerText:SetTextColor(1, 0.3, 0.2) else timerText:SetTextColor(1, 1, 1) end
        timerText:Show()
    else
        timerText:Hide()
    end
    local alpha = ns.baseAlpha or 1
    if db.warnPulse and left <= db.warnSeconds then
        alpha = alpha * (0.4 + 0.6 * (math.sin(GetTime() * 7) + 1) / 2)
    end
    display:SetAlpha(alpha)
end

local tickAcc = 0
local ticking = false

local function StopTicker()
    if ticking then
        display:SetScript("OnUpdate", nil)
        ticking = false
    end
end

-- true while the OnUpdate script has something to do
local function Busy()
    return (anim or flare or demo or state.seal or ns.mode == "missing") and true or false
end

local function Tick(_, elapsed)
    if demo then
        demo.t = demo.t + elapsed
        if demo.t >= DRAIN_DEMO then demo = nil end
        UpdateFill()
    end
    if flare then
        flare.t = flare.t + elapsed
        local p = flare.t / FLARE_TIME
        if p >= 1 then
            flare = nil
            if not anim then ResetSlot(cur) end
        elseif not anim then
            -- two swells, the second one weaker
            SetSlotTransform(cur, 1, 1, 0, 1, math.abs(math.sin(p * 2 * math.pi)) * (1 - 0.5 * p))
        end
    end
    if anim then
        anim.t = anim.t + elapsed
        local p = anim.t / anim.dur
        if p >= 1 then FinishAnim() else ApplyAnim(p) end
    end
    if ns.mode == "missing" then UpdateWarning() end   -- every frame, so it moves smoothly
    tickAcc = tickAcc + elapsed
    if tickAcc >= 0.05 then
        tickAcc = 0
        if state.seal then
            if GetTime() >= state.expires then
                state.seal = nil
                ns.ApplyVisual(true)
                if not display:IsShown() then return end
            else
                UpdateTimer()
            end
        end
    end
    if not Busy() then StopTicker() end
end

local function EnsureTicker()
    if Busy() and display:IsShown() and not ticking then
        ticking = true
        tickAcc = 0
        display:SetScript("OnUpdate", Tick)
    end
end

--------------------------------------------------------------------------
-- Deciding what to show
--------------------------------------------------------------------------

-- "No Seal" warning: in combat, alive, a Paladin, and we are sure there is no Seal. It waits a moment, so
-- recasting a Seal that has just run out does not set it off.
local function MissingSeal()
    if not (ns.db.missingWarn and state.inCombat and state.known) or state.seal
        or (UnitIsDeadOrGhost and UnitIsDeadOrGhost("player"))
        or (UnitClass and select(2, UnitClass("player")) ~= "PALADIN") then
        state.missingSince = nil
        return false
    end
    if not state.missingSince then
        local since = GetTime()
        state.missingSince = since
        C_Timer.After(MISSING_DELAY + 0.05, function()
            if state.missingSince == since then ns.ApplyVisual(true) end
        end)
    end
    return GetTime() - state.missingSince >= MISSING_DELAY
end

-- animate: play the swap animation if the Seal changes
function ns.ApplyVisual(animate)
    local db = ns.db
    if not db then return end
    if state.seal and GetTime() >= state.expires then state.seal = nil end
    local missing = MissingSeal()
    if ns.RefreshEcho then ns.RefreshEcho() end
    if not db.enabled or (ns.otherClass and not ns.optionsOpen) then
        FinishAnim()
        flare, demo = nil, nil
        ns.mode = nil
        edges:Hide()
        StopTicker()
        display:Hide()
        cur:Hide()
        return
    end

    local fighting = state.inCombat
    local away = db.visibility == "combat" and not fighting and not ns.optionsOpen
    local seal, mode
    if ns.testMissing then
        seal, mode = state.lastSeal or "RIGHTEOUSNESS", "missing"
    elseif ns.preview then
        seal, mode = ns.preview, "preview"
    elseif state.seal and not away then
        seal, mode = state.seal, "active"
    elseif missing then
        seal, mode = state.lastSeal or "RIGHTEOUSNESS", "missing"
    elseif db.showIdle and state.lastSeal and not away then
        seal, mode = state.lastSeal, "idle"
    elseif not db.locked and not fighting then
        seal, mode = state.lastSeal or "RIGHTEOUSNESS", "idle"   -- something to drag into place
    end
    local before = ns.mode
    ns.mode = mode
    if before == "missing" and mode ~= "missing" and not anim then ResetSlot(cur) end   -- undo the heartbeat size
    if mode == "missing" and db.warnEdges then
        edges.tex:SetVertexColor(ns.WarnColor())
        edges:Show()
    else
        edges:Hide()
    end
    if mode == "missing" and before ~= "missing" and db.warnSound and PlaySound then
        pcall(PlaySound, SOUNDKIT and SOUNDKIT.RAID_WARNING or 8959, "Master")
    end

    -- never catches the mouse in a fight, even when it was left unlocked
    local movable = not db.locked and not fighting
    if not movable and ns.StopDrag then ns.StopDrag() end   -- a fight started while dragging
    display:EnableMouse(movable)
    dragText:SetShown(movable)
    dragBorder:SetShown(movable)

    if flare and mode ~= "active" and mode ~= "preview" then
        flare = nil
        if not anim then ResetSlot(cur) end   -- do not leave the glow standing
    end
    if mode ~= "preview" then demo = nil end
    if not seal then
        FinishAnim()
        StopTicker()
        cur:Hide()
        display:Hide()
        return
    end

    local wasShown = display:IsShown()
    display:Show()
    SwapTo(seal, mode, animate and true or false)
    if not wasShown and not anim then ResetSlot(cur) end
    ns.baseAlpha = db.alpha * (mode == "idle" and db.idleAlpha or 1)
    if db.visibility == "fade" and not fighting and not ns.optionsOpen and db.locked then
        ns.baseAlpha = ns.baseAlpha * db.oocAlpha
    end
    display:SetAlpha(ns.baseAlpha)
    UpdateTimer()
    EnsureTicker()
end

function ns.ApplyLayout()
    local db = ns.db
    display:SetSize(2 * (db.gap + db.size / 2), db.size)
    display:ClearAllPoints()
    display:SetPoint("CENTER", UIParent, "CENTER", db.x, db.y)
    local fontSize = math.max(10, math.floor(db.size * 0.08 + 0.5))
    timerText:SetFont(STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF", fontSize, "OUTLINE")
    if not anim then
        ResetSlot(cur)
        ResetSlot(old)
    end
end

-- Repaint after a colour or style change (no animation)
function ns.Refresh()
    FinishAnim()
    cur:Hide()
    ns.ApplyVisual(false)
end

-- Options panel "Preview" button: show the next Seal with the chosen animation
function ns.PreviewNext()
    local from = ns.preview or (cur:IsShown() and cur.seal) or state.lastSeal
    local index = 0
    for i, seal in ipairs(ns.SEAL_ORDER) do if seal == from then index = i end end
    ns.preview = ns.SEAL_ORDER[index % #ns.SEAL_ORDER + 1]
    ns.ApplyVisual(true)
end

-- The Seal's crescents flare up: Judgement is ready again
function ns.Flare()
    if not display:IsShown() or (ns.mode ~= "active" and ns.mode ~= "preview") then return end
    flare = { t = 0 }
    EnsureTicker()
end

-- "Test" buttons in the options
function ns.TestFlare()
    ns.testMissing = nil
    ns.preview = ns.preview or state.seal or state.lastSeal or "RIGHTEOUSNESS"
    ns.ApplyVisual(false)
    ns.Flare()
end

function ns.TestDrain()
    ns.testMissing = nil
    ns.preview = ns.preview or state.seal or state.lastSeal or "RIGHTEOUSNESS"
    demo = ns.db.drain ~= "off" and { t = 0 } or nil
    ns.ApplyVisual(false)
    UpdateFill()
    EnsureTicker()
end

function ns.PlayExpirySound()
    if not PlaySound then return end
    for _, sound in ipairs(ns.EXPIRY_SOUNDS) do
        if sound.key == ns.db.expirySoundKey then
            pcall(PlaySound, SOUNDKIT and SOUNDKIT[sound.kit] or sound.id, "Master")
        end
    end
end

function ns.TestMissing()
    local token = {}
    ns.testMissing = token
    if not anim then ResetSlot(cur) end
    ns.ApplyVisual(false)
    C_Timer.After(3, function()
        if ns.testMissing == token then
            ns.testMissing = nil
            ns.ApplyVisual(false)
        end
    end)
end

local dragging = false
display:SetScript("OnDragStart", function(self)
    if not ns.db.locked and not state.inCombat then
        dragging = true
        self:StartMoving()
    end
end)
function ns.StopDrag()
    if not dragging then return end
    dragging = false
    local self = display
    self:StopMovingOrSizing()
    local x, y = self:GetCenter()
    local ux, uy = UIParent:GetCenter()
    local scale = self:GetEffectiveScale() / UIParent:GetEffectiveScale()
    ns.db.x = math.floor(x * scale - ux + 0.5)
    ns.db.y = math.floor(y * scale - uy + 0.5)
    ns.ApplyLayout()
    if ns.RefreshOptions then ns.RefreshOptions() end
end
display:SetScript("OnDragStop", ns.StopDrag)

--------------------------------------------------------------------------
-- Seal tracking
--------------------------------------------------------------------------

local typeCache = {}   -- spellID -> seal key or false

local function SpellName(spellID)
    local name
    if C_Spell and C_Spell.GetSpellName then
        local ok, result = pcall(C_Spell.GetSpellName, spellID)
        if ok then name = result end
    elseif GetSpellInfo then
        local ok, result = pcall(GetSpellInfo, spellID)
        if ok then name = result end
    end
    if type(name) == "string" and not Secret(name) then return name end
end
ns.SpellName = SpellName

-- Seal names in the language of the client, looked up from the spell IDs. Names can still be loading at
-- first, so a few tries are made, some seconds apart.
local localNames, nameTries, nextTry, namesDone = {}, 0, 0, false
local function SealByName(name)
    name = name:lower()
    if SEAL_NAMES[name] then return SEAL_NAMES[name] end
    if not namesDone and GetTime() >= nextTry then
        nameTries, nextTry = nameTries + 1, GetTime() + 3
        namesDone = true
        for id, seal in pairs(SEAL_SPELL_IDS) do
            local text = SpellName(id)
            if text then localNames[text:lower()] = seal else namesDone = false end
        end
        if nameTries >= 5 then namesDone = true end
    end
    return localNames[name]
end

local function SealOfCast(spellID)
    if type(spellID) ~= "number" or Secret(spellID) then return nil end
    local cached = typeCache[spellID]
    if cached ~= nil then return cached or nil end
    local seal = SEAL_SPELL_IDS[spellID]
    if not seal then
        local name = SpellName(spellID)
        if not name then return nil end   -- not loaded yet: do not remember a wrong answer
        seal = SealByName(name) or false
        -- Only the name fits: it must be a spell the player knows. Echoes and procs can carry a Seal's name
        -- without being a cast of that Seal.
        if seal and IsPlayerSpell then
            local ok, known = pcall(IsPlayerSpell, spellID)
            if ok and not Secret(known) and not known then return nil end
        end
    end
    typeCache[spellID] = seal
    return seal or nil
end

--------------------------------------------------------------------------
-- Judgement ready: this client hides real cooldowns from addons in combat, so a timer of our own starts
-- when you cast Judgement. If the real cooldown can be read, its length replaces the setting.
--------------------------------------------------------------------------

local JUDGEMENT_ID = 20271
local judgementCast   -- a new table for every cast, so an older timer cannot fire for a newer cast

local function IsJudgement(spellID)
    if type(spellID) ~= "number" or Secret(spellID) then return false end
    return spellID == JUDGEMENT_ID or SpellName(spellID) == "Judgement"
end

local function LearnJudgementCooldown(spellID)
    if not (C_Spell and C_Spell.GetSpellCooldown) then return end
    local ok, info = pcall(C_Spell.GetSpellCooldown, spellID)
    if not ok or Secret(info) or type(info) ~= "table" then return end
    local duration = info.duration
    if Secret(duration) or type(duration) ~= "number" then return end
    -- shorter answers are the global cooldown
    if duration >= MIN_JUDGEMENT_CD and duration <= MAX_JUDGEMENT_CD and duration ~= ns.db.judgementCD then
        ns.db.judgementCD = duration
        if ns.RefreshOptions then ns.RefreshOptions() end
    end
end

local function OnJudgement(spellID)
    local cast = { at = GetTime() }
    judgementCast = cast
    local function check()
        if judgementCast ~= cast then return end
        local left = cast.at + ns.db.judgementCD - GetTime()
        if left > 0.02 then C_Timer.After(left, check) return end   -- the length was learned meanwhile
        judgementCast = nil
        if ns.db.judgementGlow and ns.mode == "active" then ns.Flare() end
    end
    C_Timer.After(0.2, function()
        pcall(LearnJudgementCooldown, spellID)
        check()
    end)
end

-- Sound shortly before the Seal ends. One timer per cast; it does nothing if the Seal changed meanwhile.
local alertFor   -- the end time the timer was started for
local alerted    -- the end time the sound was played for
local function ScheduleExpirySound()
    local expires = state.expires
    if not state.seal or (alertFor and math.abs(alertFor - expires) < 0.2) then return end
    alertFor = expires
    local function check()
        if alertFor ~= expires or not state.seal then return end
        local left = expires - GetTime() - ns.db.warnSeconds
        if left > 0.05 then C_Timer.After(left, check) return end
        if alerted and math.abs(expires - alerted) < 10 then return end   -- same cast, only its end was corrected
        if ns.db.enabled and ns.db.expirySound and (state.inCombat or not ns.db.expiryCombat) then
            alerted = expires
            ns.PlayExpirySound()
        end
    end
    -- woken at the longest lead time first, so a changed setting still counts
    C_Timer.After(math.max(0, expires - GetTime() - 10), check)
end

local SignalsSayGoneProbe   -- set below (the purge check), used right after a cast to learn the signals

local function OnCast(spellID)
    local seal = SealOfCast(spellID)
    if not seal then
        if IsJudgement(spellID) then OnJudgement(spellID) end
        return
    end
    state.known = true
    state.lost = nil
    state.seal, state.lastSeal = seal, seal
    state.spellID = spellID
    state.buffSeen, state.judgementSeen = false, false
    state.castAt = GetTime()
    state.expires = GetTime() + ns.db.duration
    state.total = ns.db.duration
    ScheduleExpirySound()
    ns.ApplyVisual(true)
    C_Timer.After(0.5, function() pcall(SignalsSayGoneProbe) end)
end

-- Reads the real Seal buff. Returns ok (false = could not tell), seal key or nil, expirationTime, duration.
-- In combat only when "Check buffs in combat" is on; an unreadable (secret) buff makes it give up, so
-- an unreadable buff list is never mistaken for "no Seal".
local function ReadSealAura()
    if InCombatLockdown() then return false end   -- in combat see the purge check below
    for i = 1, 40 do
        local name, expires, duration, id
        if C_UnitAuras and C_UnitAuras.GetAuraDataByIndex then
            local ok, aura = pcall(C_UnitAuras.GetAuraDataByIndex, "player", i, "HELPFUL")
            if not ok then return false end
            if type(aura) ~= "table" then break end
            name, expires, duration, id = aura.name, aura.expirationTime, aura.duration, aura.spellId
        elseif UnitBuff then
            local ok, auraName, _, _, _, auraDuration, auraExpires, _, _, _, auraID = pcall(UnitBuff, "player", i)
            if not ok then return false end
            if not auraName then break end
            name, expires, duration, id = auraName, auraExpires, auraDuration, auraID
        else
            return false
        end
        if type(name) ~= "string" or Secret(name) then return false end
        if type(id) ~= "number" or Secret(id) then id = nil end
        local seal = id and (SEAL_SPELL_IDS[id] or (id == state.spellID and state.lastSeal)) or SealByName(name)
        if seal then
            if type(expires) ~= "number" or Secret(expires) or expires <= 0 then expires = nil end
            if type(duration) ~= "number" or Secret(duration) or duration <= 0 then duration = nil end
            return true, seal, expires, duration
        end
    end
    return true, nil, nil, nil
end

local QueueSync

local function SyncFromAura()
    local ok, seal, expires, duration = ReadSealAura()
    if not ok then return end
    state.known = true
    local db = ns.db
    if duration and db.learnDuration then
        local learned = math.floor(duration + 0.5)
        if learned >= MIN_DURATION and learned <= MAX_DURATION and learned ~= db.duration then
            db.duration = learned
            if ns.RefreshOptions then ns.RefreshOptions() end
        end
    end
    if seal then
        ns.LearnFromSeal()
        local changed = seal ~= state.seal
        if changed then state.castAt = GetTime() end
        state.seal, state.lastSeal = seal, seal
        state.expires = expires or ((not changed and state.expires > GetTime()) and state.expires) or (GetTime() + db.duration)
        state.total = duration or db.duration
        ScheduleExpirySound()
        ns.ApplyVisual(changed)
    else
        ns.LearnFromNoSeal()
        if state.seal and GetTime() - state.castAt > 1.5 then
            state.seal = nil   -- cancelled or ran out
            ns.ApplyVisual(true)
        elseif state.seal then
            QueueSync(1.6)     -- just cast: the buff may not be listed yet, so look again
        end
    end
end

local syncQueued = false
function QueueSync(delay)
    if syncQueued then return end
    syncQueued = true
    C_Timer.After(delay or 0.3, function()
        syncQueued = false
        local ok, err = pcall(SyncFromAura)
        if not ok and not ns.syncErrorShown then
            ns.syncErrorShown = true
            print("|cfff5c542PalaSealTracker|r could not read your buffs: " .. tostring(err))
        end
    end)
end

--------------------------------------------------------------------------
-- In-combat purge check
--
-- The combat log cannot be used on this server (SealGlow found that just registering for it makes the
-- game block the addon), and the buff list is unreadable in combat. Two cheaper signals are used
-- instead, each only after it has proved itself on this client:
--   1. Judgement needs an active Seal: if it turns unusable (and not for lack of mana), the Seal is gone.
--   2. Asking for the exact Seal buff by its spell ID: if that answer is readable in combat, a missing
--      buff means the Seal is gone.
-- "Proved" means: seen to say "Seal present" while we know a Seal is up, and (for Judgement) seen to say
-- "no Seal" out of combat when the buff list confirms there is none. Until then nothing is cleared.
-- On top of that, a signal must have said "Seal present" for the current cast in the current fight before
-- its "no" counts: a buff can have another ID than its spell, and some fights may hide more than others.
-- Silence and stuns make Judgement unusable too, so its "no" is ignored while the Seal spell itself cannot be
-- cast either. And should a Seal be cleared by mistake, it comes back as soon as a signal shows it again.
-- Two checks in a row must agree (0.3 sec apart), so a one-frame hiccup never clears a Seal.
--------------------------------------------------------------------------

-- Silenced, stunned, feared...: true, false or nil (cannot tell). Casting a Seal needs no Seal, so if that is
-- not possible either (and not for lack of mana), an unusable Judgement says nothing about the Seal.
local function CannotCast(fn)
    if C_LossOfControl and C_LossOfControl.GetActiveLossOfControlDataCount then
        local ok, count = pcall(C_LossOfControl.GetActiveLossOfControlDataCount)
        if ok and not Secret(count) and type(count) == "number" and count > 0 then return true end
    end
    local ok, usable, noMana = pcall(fn, state.spellID or 21084)   -- 21084: Seal of Righteousness, rank 1
    if not ok or Secret(usable) or Secret(noMana) then return nil end
    return not usable and not noMana
end

local function JudgementState()
    -- returns "yes" (usable, or only short of mana), "no" (unusable), or nil (cannot tell); then noMana
    local fn = (C_Spell and C_Spell.IsSpellUsable) or IsUsableSpell
    if not fn then return nil end
    if IsPlayerSpell and not IsPlayerSpell(JUDGEMENT_ID) then return nil end
    local ok, usable, noMana = pcall(fn, JUDGEMENT_ID)
    if not ok or Secret(usable) or Secret(noMana) then return nil end
    if usable or noMana then return "yes", noMana end
    if UnitIsDeadOrGhost and UnitIsDeadOrGhost("player") then return nil end
    if CannotCast(fn) ~= false then return nil end
    return "no"
end

local function SealBuffState()
    -- "yes" / "no" for the buff of the Seal we cast, or nil (cannot tell)
    local id = state.spellID
    if not id or not (C_UnitAuras and C_UnitAuras.GetPlayerAuraBySpellID) then return nil end
    local ok, aura = pcall(C_UnitAuras.GetPlayerAuraBySpellID, id)
    if not ok or Secret(aura) then return nil end
    if type(aura) == "table" then return "yes" end
    return "no"
end

-- learning: what each signal has been seen to do
local learn = { judgementYes = false, judgementNo = false, buffYes = false }
ns.learn = learn

local function SignalsSayGone()
    local sinceCast = GetTime() - state.castAt
    local judgement, buff = JudgementState(), SealBuffState()
    -- a "yes" only counts when seen IN combat: a signal that works out of combat but goes blind in
    -- combat would otherwise look like a purge the moment a fight starts
    if InCombatLockdown() then
        if judgement == "yes" then learn.judgementYes = true; state.judgementSeen = true end
        if buff == "yes" then learn.buffYes = true; state.buffSeen = true; ns.db.buffSignalOK = true end
        if learn.judgementYes and learn.judgementNo then ns.db.judgementSignalOK = true end
    end
    if sinceCast < 1.5 or not InCombatLockdown() then return false end
    local judgementTrusted = ns.db.judgementSignalOK or (learn.judgementYes and learn.judgementNo)
    if state.buffSeen and buff == "no" then return true, "buff" end
    if judgementTrusted and state.judgementSeen and judgement == "no" and buff ~= "yes" then return true, "Judgement" end
    return false
end

-- out of combat, when the buff list says "no Seal", see whether Judgement agrees (teaches signal 1)
SignalsSayGoneProbe = function() if state.seal then SignalsSayGone() end end

function ns.LearnFromNoSeal()
    if JudgementState() == "no" then
        learn.judgementNo = true
        if learn.judgementYes then ns.db.judgementSignalOK = true end
    end
end

function ns.LearnFromSeal() end   -- "yes" answers are only learned in combat (see SignalsSayGone)

-- A Seal the check has cleared, but that is still there after all: Judgement is usable or the buff is listed
local function BringBack()
    local lost = state.lost
    if GetTime() >= lost.expires then state.lost = nil return end
    local judgement, noMana = JudgementState()
    local trusted = ns.db.judgementSignalOK or (learn.judgementYes and learn.judgementNo)
    if SealBuffState() == "yes" or (trusted and judgement == "yes" and not noMana) then
        state.seal, state.expires, state.lost = lost.seal, lost.expires, nil
        alertFor = nil
        ScheduleExpirySound()
        ns.ApplyVisual(true)
    end
end

local checkQueued, strikes = false, 0
function ns.QueueCombatCheck()
    if checkQueued or not ns.db.combatCheck or not (state.seal or state.lost) then return end
    checkQueued = true
    C_Timer.After(0.3, function()
        checkQueued = false
        if not InCombatLockdown() then strikes, state.lost = 0, nil return end
        if not state.seal then
            strikes = 0
            if state.lost then pcall(BringBack) end
            return
        end
        local ok, gone, why = pcall(SignalsSayGone)
        if ok and gone then
            strikes = strikes + 1
            if strikes >= 2 then
                strikes = 0
                state.lost = { seal = state.seal, expires = state.expires }
                state.seal = nil
                ns.lastRemoval = why
                ns.ApplyVisual(true)
            else
                ns.QueueCombatCheck()   -- confirm once more before clearing
            end
        else
            strikes = 0
        end
    end)
end

function ns.CombatCheckStatus()
    local db = ns.db
    if not db.combatCheck then return "|cff999999off|r" end
    local parts = {}
    if db.buffSignalOK or learn.buffYes then parts[#parts + 1] = "buff check" end
    if db.judgementSignalOK or (learn.judgementYes and learn.judgementNo) then parts[#parts + 1] = "Judgement check" end
    if #parts == 0 then
        return "|cffffcc00learning|r (cast a Seal, fight a bit, and let one run out out of combat)"
    end
    return "|cff44ff44active|r: " .. table.concat(parts, " + ")
end

--------------------------------------------------------------------------
-- Events
--------------------------------------------------------------------------

local events = CreateFrame("Frame")
events:RegisterEvent("ADDON_LOADED")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("PLAYER_REGEN_ENABLED")
events:RegisterEvent("PLAYER_REGEN_DISABLED")
events:RegisterEvent("PLAYER_DEAD")
events:RegisterEvent("PLAYER_ALIVE")
events:RegisterEvent("SPELL_UPDATE_USABLE")
if events.RegisterUnitEvent then
    events:RegisterUnitEvent("UNIT_SPELLCAST_SUCCEEDED", "player")
    events:RegisterUnitEvent("UNIT_AURA", "player")
else
    events:RegisterEvent("UNIT_SPELLCAST_SUCCEEDED")
    events:RegisterEvent("UNIT_AURA")
end

events:SetScript("OnEvent", function(_, event, arg1, arg2, arg3)
    if event == "UNIT_SPELLCAST_SUCCEEDED" then
        if arg1 == "player" and ns.db then OnCast(arg3) end
    elseif event == "UNIT_AURA" then
        if arg1 == "player" and ns.db then
            if InCombatLockdown() then ns.QueueCombatCheck() else QueueSync(0.25) end
        end
    elseif event == "SPELL_UPDATE_USABLE" then
        if ns.db and (state.seal or state.lost) and InCombatLockdown() then ns.QueueCombatCheck() end
    elseif event == "PLAYER_REGEN_DISABLED" then
        -- a new fight: both signals must show the Seal again before they may clear it
        state.buffSeen, state.judgementSeen = false, false
        state.inCombat = true
        if ns.db then
            ns.QueueCombatCheck()
            ns.ApplyVisual(true)
            alertFor = nil
            ScheduleExpirySound()   -- the fight may start when the Seal is about to end
        end
    elseif event == "PLAYER_REGEN_ENABLED" then
        state.inCombat = false
        state.lost = nil
        if ns.db then ns.ApplyVisual(false) end
        QueueSync(0.5)
    elseif event == "PLAYER_ENTERING_WORLD" then
        state.inCombat = InCombatLockdown() and true or false
        if ns.db then ns.ApplyVisual(false) end
        QueueSync(1)
    elseif event == "PLAYER_DEAD" then
        state.seal, state.lost = nil, nil
        if ns.db then ns.ApplyVisual(false) end
    elseif event == "PLAYER_ALIVE" then
        if ns.db then ns.ApplyVisual(false) end
    elseif event == "ADDON_LOADED" and arg1 == ADDON then
        InitDB()
        state.inCombat = InCombatLockdown() and true or false
        local _, class = UnitClass("player")
        if class and class ~= "PALADIN" then
            -- nothing to track: no events, no minimap button; /pst still opens the options
            ns.otherClass = true
            events:UnregisterAllEvents()
        end
        ns.ApplyLayout()
        ns.ApplyVisual(false)
        if ns.ApplyMinimapButton then ns.ApplyMinimapButton() end
        if ns.InitEcho and not ns.otherClass then ns.InitEcho() end
    end
end)

--------------------------------------------------------------------------
-- /pst
--------------------------------------------------------------------------

SLASH_PALASEALTRACKER1 = "/pst"
SLASH_PALASEALTRACKER2 = "/palaseal"
SlashCmdList["PALASEALTRACKER"] = function(msg)
    local command = strtrim(msg or ""):lower()
    local db = ns.db
    if not db then return end
    if command == "lock" or command == "unlock" then
        db.locked = (command == "lock")
        ns.ApplyVisual(false)
        if ns.RefreshOptions then ns.RefreshOptions() end
        print("|cfff5c542PalaSealTracker|r " .. (db.locked and "locked." or "unlocked: drag the crescents to move them."))
    elseif command == "reset" then
        db.x, db.y = DEFAULTS.x, DEFAULTS.y
        ns.ApplyLayout()
        if ns.RefreshOptions then ns.RefreshOptions() end
        print("|cfff5c542PalaSealTracker|r position reset.")
    elseif command == "minimap" then
        db.minimap = not db.minimap
        if ns.ApplyMinimapButton then ns.ApplyMinimapButton() end
        if ns.RefreshOptions then ns.RefreshOptions() end
        print("|cfff5c542PalaSealTracker|r minimap button " .. (db.minimap and "shown." or "hidden (/pst minimap to bring it back)."))
    elseif command == "status" then
        local left = state.seal and math.max(0, state.expires - GetTime()) or 0
        print("|cfff5c542PalaSealTracker|r seal: " .. (state.seal and (ns.SEAL_LABELS[state.seal] .. string.format(" (%.0fs left)", left)) or "none")
            .. ", timer " .. ns.db.duration .. "s, in-combat purge check: " .. ns.CombatCheckStatus()
            .. (ns.lastRemoval and (", last removal noticed by the " .. ns.lastRemoval .. " check") or ""))
    elseif command == "echo" then
        if ns.PrintEcho then ns.PrintEcho() end
    elseif command == "help" then
        print("|cfff5c542PalaSealTracker|r /pst - options,  /pst lock | unlock,  /pst reset (position),  /pst status,  /pst echo,  /pst minimap")
    else
        ns.ToggleOptions()
    end
end
