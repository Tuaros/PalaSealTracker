import sys, lupa
from lupa import LuaRuntime

root = sys.argv[1]
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute(open(sys.argv[2]).read())
ns = lua.table()
for f in ("Core.lua", "Echo.lua", "Options.lua", "Minimap.lua"):
    src = open(f"{root}/{f}").read()
    chunk = lua.eval("function(src, name) return assert(load(src, name)) end")(src, f)
    chunk("PalaSealTracker", ns)

lua.execute(r'''
local ns = PalaSealTracker
local events
for _, f in ipairs(AllFrames) do if f.events.ADDON_LOADED then events = f end end
local function fire(...) events.scripts.OnEvent(events, ...) end
local display = PalaSealTrackerFrame
local function tick(sec) local steps = math.floor(sec / 0.02) for i = 1, steps do Advance(0.02) local s = display.scripts.OnUpdate if s and display:IsVisible() then s(display, 0.02) end RunTimers() end end
local function check(cond, msg) if not cond then error("FAIL: " .. msg) end print("ok - " .. msg) end

PalaSealTrackerDB = { crescentVersion = 1, size = 300, themes = { COMMAND = "simple", LIGHT = "detailed" } }
fire("ADDON_LOADED", "PalaSealTracker")
check(PalaSealTrackerDB.size == 300 and PalaSealTrackerDB.gap == 70, "1.1 settings kept, new defaults added")
check(PalaSealTrackerDB.themes == nil and ns.Theme("COMMAND") == "simple" and ns.Theme("LIGHT") == "wing", "1.1 simple style kept, others thematic")
check(ns.Theme("JUSTICE") == "chain" and ns.Theme("FURY") == "shield" and ns.Flames("CRUSADER"), "thematic defaults")
-- every style on every seal, with and without flames
local seen = {}
for _, seal in ipairs(ns.SEAL_ORDER) do
  for i = 1, #ns.STYLES do
    PalaSealTrackerDB.styles[seal] = ns.STYLES[i].key; seen[ns.Theme(seal)] = true
    for _, f in ipairs({true, false}) do
      PalaSealTrackerDB.flames[seal] = f
      ns.preview = seal; ns.Refresh()
    end
  end
  PalaSealTrackerDB.styles[seal] = nil; PalaSealTrackerDB.flames[seal] = nil
end
local count = 0 for _ in pairs(seen) do count = count + 1 end
check(count == #ns.STYLES and #ns.STYLES == 19, "all 19 styles drawable")
PalaSealTrackerDB.styles.JUSTICE = nil
ns.preview = nil; ns.Refresh()
check(not display:IsShown(), "hidden with no seal")

fire("UNIT_SPELLCAST_SUCCEEDED", "player", "guid", 20375)
check(display:IsShown() and ns.state.seal == "COMMAND", "Seal of Command by spell ID")
check(display.scripts.OnUpdate ~= nil, "ticker running while seal active")
tick(1)
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "guid", 99999)
check(ns.state.seal == "WISDOM", "Seal of Wisdom found by name (unknown rank)")
tick(0.1)
tick(1)
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "guid", 5)
check(ns.state.seal == "WISDOM", "other spells ignored")
inCombat = true
fire("UNIT_AURA", "player")
tick(29)
check(ns.state.seal == nil and not display:IsShown(), "seal expires after 30s and display hides")
tick(1)
check(display.scripts.OnUpdate == nil, "ticker stops when idle")

-- out of combat aura sync: seal cancelled
inCombat = false
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "guid", 21084)
tick(2)
AURAS = {}
fire("UNIT_AURA", "player")
tick(0.5)
check(ns.state.seal == nil, "cancelled seal noticed out of combat")
-- aura sync gives the exact expiry
AURAS = { { name = "Seal of Light", expirationTime = GetTime() + 12 } }
fire("UNIT_AURA", "player")
tick(0.5)
check(ns.state.seal == "LIGHT" and math.abs(ns.state.expires - (GetTime() + 11.5)) < 0.1, "seal + expiry read from buff")
AURAS = {}

-- every animation, every theme
for _, a in ipairs(ns.ANIMATIONS) do
  PalaSealTrackerDB.animation = a.key
  for _, id in ipairs({20164, 20166, 20163, 21082}) do
    fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", id)
    tick(0.5)
  end
end
check(true, "all animations played")
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 12345)
check(ns.state.seal == "RIGHTEOUSNESS" or ns.state.seal ~= nil, "Judgement does not end the seal")
check(PalaSealTrackerDB.judgementEnds == nil, "Judgement option removed")
-- duration learned from the real buff out of combat
AURAS = { { name = "Seal of Justice", expirationTime = GetTime() + 25, duration = 25 } }
fire("UNIT_AURA", "player"); tick(0.5)
check(PalaSealTrackerDB.duration == 25 and ns.state.seal == "JUSTICE", "duration learned from buff (25s)")
-- in combat: unreadable buffs never clear the seal
inCombat = true; PalaSealTrackerDB.combatAuras = true
issecretvalue = function(v) return v == "SECRET" end
AURAS = { { name = "SECRET" } }
fire("UNIT_AURA", "player"); tick(2)
check(ns.state.seal == "JUSTICE", "secret buffs in combat do not clear the seal")
AURAS = {}; issecretvalue = nil; inCombat = false; PalaSealTrackerDB.combatAuras = false
-- the left crescent is mirrored
local slotTex = {}
for _, f in ipairs(AllFrames) do if f.parent == PalaSealTrackerFrame then slotTex[#slotTex+1] = f end end
check(#slotTex >= 2, "display has its two slots")
PalaSealTrackerDB.showIdle = true
tick(31)
check(display:IsShown() and ns.mode == "idle", "faded last seal shown when option is on")

-- options
SlashCmdList.PALASEALTRACKER("")
check(PalaSealTrackerOptions and PalaSealTrackerOptions:IsShown(), "/pst opens options")
ns.PreviewNext(); tick(1)
check(ns.mode == "preview", "preview works")
for _, f in ipairs(AllFrames) do
  if f.kind == "Button" or f.kind == "CheckButton" then
    if f.scripts.OnClick then f.scripts.OnClick(f, "LeftButton") end
    if f.scripts.OnEnter then f.scripts.OnEnter(f) end
  end
  if f.kind == "Slider" and f.scripts.OnValueChanged then f:SetValue(0.5); f:SetValue(64) end
end
if ColorPickerFrame.info then ColorPickerFrame.info.swatchFunc() end
tick(2)
check(true, "every button, check box and slider clicked without errors")
SlashCmdList.PALASEALTRACKER("unlock"); SlashCmdList.PALASEALTRACKER("reset"); SlashCmdList.PALASEALTRACKER("lock")
PalaSealTrackerDB.minimap = true; ns.ApplyMinimapButton()
if not PalaSealTrackerOptions:IsShown() then SlashCmdList.PALASEALTRACKER("") end
SlashCmdList.PALASEALTRACKER("")
check(not PalaSealTrackerOptions:IsShown() and ns.preview == nil, "/pst closes options and ends preview")
-- ===== purge check =====
local function reset() end
-- 1) client that hides everything in combat: a seal must never be cleared early
reset(); SIM.blindInCombat = true; inCombat = true
SIM.buffUp = true; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20375); tick(3)
for i = 1, 5 do fire("UNIT_AURA", "player"); fire("SPELL_UPDATE_USABLE"); tick(1) end
check(ns.state.seal == "COMMAND", "blind client: seal kept until its timer")
SIM.blindInCombat = false; inCombat = false; tick(31)
-- 2) buff check works in combat: purge is noticed within a second
reset(); inCombat = true; SIM.buffUp = true
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20375); tick(3)
check(ns.state.seal == "COMMAND" and ns.state.buffSeen, "buff seen in combat")
SIM.buffUp = false; fire("UNIT_AURA", "player"); tick(1.2)
check(ns.state.seal == nil and ns.lastRemoval:find("^buff"), "purge noticed in combat (buff check)")
-- 3) only Judgement answers
SIM.buffApi = false; SIM.buffUp = true; inCombat = true
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20164); tick(3)
check(ns.state.seal == "JUSTICE" and ns.state.judgementSeen, "Judgement seen usable")
SIM.buffUp = false; fire("SPELL_UPDATE_USABLE"); tick(1.2)
check(ns.state.seal == nil and ns.lastRemoval:find("^Judgement"), "cancelled Seal noticed in combat (Judgement check)")
-- 3b) a signal proved with one Seal, or in an earlier fight, must not clear another Seal
local function leaveCombat() inCombat = false; fire("PLAYER_REGEN_ENABLED"); tick(1) end
local function enterCombat() fire("PLAYER_REGEN_DISABLED"); inCombat = true; tick(1) end
local function poke() for i = 1, 5 do fire("UNIT_AURA", "player"); fire("SPELL_UPDATE_USABLE"); tick(0.5) end end
reset(); SIM.buffApi = true; SIM.buffUp = true; inCombat = true
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20375); tick(3); poke()
check(ns.state.buffSeen, "buff seen for Seal of Command")
SIM.hiddenBuffID = 20164
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20164); tick(3); poke()
check(ns.state.seal == "JUSTICE", "a Seal whose own buff was never seen is kept")
SIM.hiddenBuffID = nil
AURAS = { { name = "Seal of Command", expirationTime = GetTime() + 30, duration = 30 } }
leaveCombat(); fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20375); tick(1)
PalaSealTrackerDB.judgementSignalOK, PalaSealTrackerDB.buffSignalOK = true, true
SIM.blindInCombat = true; enterCombat(); tick(2); poke()
check(ns.state.seal == "COMMAND", "a later fight where both signals are hidden keeps the Seal")
SIM.blindInCombat = false; leaveCombat(); fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20375); tick(2)
enterCombat(); SIM.buffUp = false; fire("UNIT_AURA", "player"); tick(1.2)
check(ns.state.seal == nil, "Seal cast before the fight, purged in it: noticed")
AURAS = {}; SIM.buffApi = false; inCombat = true
-- 4) option off: nothing cleared
PalaSealTrackerDB.combatCheck = false; SIM.buffUp = true
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20164); tick(2); SIM.buffUp = false; fire("SPELL_UPDATE_USABLE"); tick(1)
check(ns.state.seal == "JUSTICE", "purge check off: timer only")
PalaSealTrackerDB.combatCheck = true; inCombat = false; SIM.buffApi = true
SlashCmdList.PALASEALTRACKER("status")
-- bone styles with their own flame pictures
PalaSealTrackerDB.styles.FURY = "boneskull"; PalaSealTrackerDB.flames.FURY = true
ns.preview = "FURY"; ns.Refresh()
local found = false
for _, f in ipairs(AllFrames) do end
check(ns.STYLE_BY_KEY.bone and ns.STYLE_BY_KEY.boneskull and #ns.STYLES == 19, "Bone and Bone Skull styles present (19 styles)")
ns.preview = nil; ns.Refresh()
-- minimap button
check(PalaSealTrackerMinimapButton:IsShown(), "minimap button shown")
PalaSealTrackerMinimapButton.scripts.OnClick(PalaSealTrackerMinimapButton, "LeftButton")
check(PalaSealTrackerOptions:IsShown(), "minimap left-click opens options")
PalaSealTrackerMinimapButton.scripts.OnClick(PalaSealTrackerMinimapButton, "LeftButton")
PalaSealTrackerMinimapButton.scripts.OnClick(PalaSealTrackerMinimapButton, "RightButton")
check(PalaSealTrackerDB.locked == false, "minimap right-click unlocks")
PalaSealTrackerMinimapButton.scripts.OnClick(PalaSealTrackerMinimapButton, "RightButton")
PalaSealTrackerMinimapButton.scripts.OnDragStart(PalaSealTrackerMinimapButton)
PalaSealTrackerMinimapButton.scripts.OnUpdate(PalaSealTrackerMinimapButton, 0.02)
PalaSealTrackerMinimapButton.scripts.OnDragStop(PalaSealTrackerMinimapButton)
check(math.abs(PalaSealTrackerDB.minimapAngle - 153.4) < 1, "dragging moves the button around the minimap")
SlashCmdList.PALASEALTRACKER("minimap")
check(not PalaSealTrackerMinimapButton:IsShown(), "/pst minimap hides it")
SlashCmdList.PALASEALTRACKER("minimap")
-- ===== 1.4: alerts =====
reset(); SIM.buffApi = true; SIM.hiddenBuffID = nil; SIM.blindInCombat = false; SIM.buffUp = false; AURAS = {}
if PalaSealTrackerOptions:IsShown() then SlashCmdList.PALASEALTRACKER("") end
PalaSealTrackerDB.locked = true; PalaSealTrackerDB.showIdle = false; PalaSealTrackerDB.enabled = true
PalaSealTrackerDB.warnEffect = "blink"; PalaSealTrackerDB.drain = "off"; PalaSealTrackerDB.visibility = "always"; PalaSealTrackerDB.expirySound = false; PalaSealTrackerDB.missingWarn = true;
PalaSealTrackerDB.duration = 30; PalaSealTrackerDB.animation = "fade"
ns.state.seal = nil; ns.testMissing = nil; ns.preview = nil; leaveCombat(); tick(5)
check(not display:IsShown() and display.scripts.OnUpdate == nil, "no warning and no loop out of combat")
fire("PLAYER_REGEN_DISABLED"); inCombat = true; tick(1)
check(not display:IsShown(), "warning waits a moment at the start of a fight")
tick(1)
check(display:IsShown() and ns.mode == "missing", "red warning in combat without a Seal")
local lo, hi = 1, 0
for i = 1, 100 do tick(0.02); lo = math.min(lo, display.alpha); hi = math.max(hi, display.alpha) end
check(hi - lo > 0.3, "the warning blinks")
SIM.buffUp = true; fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20375); tick(1)
check(ns.mode == "active", "casting a Seal ends the warning")
tick(29.5)
check(ns.state.seal == nil and ns.mode ~= "missing", "Seal just ran out: no red yet")
tick(2)
check(ns.mode == "missing", "Seal ran out in combat: red warning")
leaveCombat()
check(not display:IsShown() and display.scripts.OnUpdate == nil, "warning and loop stop after the fight")
PalaSealTrackerDB.missingWarn = false; enterCombat(); tick(3)
check(not display:IsShown(), "warning option off")
PalaSealTrackerDB.missingWarn = true; leaveCombat()
PLAYERCLASS = "MAGE"; enterCombat(); tick(3)
check(not display:IsShown(), "no warning on other classes")
PLAYERCLASS = nil; leaveCombat()
ns.state.known = false; ns.state.missingSince = nil; fire("PLAYER_REGEN_DISABLED"); inCombat = true; tick(3)
check(not display:IsShown(), "no warning when the Seal is unknown (reload in combat)")
leaveCombat(); DEAD = true; ns.state.known = true; enterCombat(); tick(3)
check(not display:IsShown(), "no warning while dead")
DEAD = nil; leaveCombat()
ns.state.seal = nil; leaveCombat(); tick(1)
SlashCmdList.PALASEALTRACKER("")
ns.TestMissing(); check(ns.mode == "missing", "warning test button"); tick(4); check(ns.mode ~= "missing", "warning test ends")
check(display.scripts.OnUpdate == nil, "loop stops after the test")
SlashCmdList.PALASEALTRACKER("")
-- ===== the style list =====
wipe(PalaSealTrackerDB.styles)
SlashCmdList.PALASEALTRACKER("")
if PalaSealTrackerStyleList:IsShown() then PalaSealTrackerStyleList:Hide() end
local pickers = {}
for _, f in ipairs(AllFrames) do if f.kind == "Button" and f.text == ns.STYLE_BY_KEY[ns.Theme("JUSTICE")].label then pickers[#pickers + 1] = f end end
check(#pickers == 1, "Justice has one style button showing its style")
pickers[1]:Click()
local list = PalaSealTrackerStyleList
check(list:IsShown() and list.seal == "JUSTICE" and #list.entries == #ns.STYLES, "the button opens a list of every style")
local marked = {}
for _, e in ipairs(list.entries) do if e.chosen:IsShown() then marked[#marked + 1] = e.key end end
check(#marked == 1 and marked[1] == "chain", "current style is marked")
list.entries[ns.STYLE_BY_KEY.holycross.index]:Click()
check(PalaSealTrackerDB.styles.JUSTICE == "holycross" and not list:IsShown() and ns.preview == "JUSTICE", "choosing sets the style, closes the list and previews it")
check(pickers[1].text == "Holy Cross", "button shows the new style")
pickers[1]:Click(); pickers[1]:Click(); check(not list:IsShown(), "second click closes the list")
pickers[1]:Click(); SlashCmdList.PALASEALTRACKER("")
check(not list:IsShown(), "closing the options closes the list")
-- ===== 1.5: warning colour and effects =====
local db, edges = PalaSealTrackerDB, ns.edges
local function findButton(text) for _, f in ipairs(AllFrames) do if f.kind == "Button" and f.text == text then return f end end end
local function findSwatch(key) for _, f in ipairs(AllFrames) do if rawget(f, "colorKey") == key then return f end end end
ns.testMissing, ns.preview = nil, nil; ns.state.seal = nil; ns.state.known = true; ns.state.lastSeal = "JUSTICE"; SIM.buffUp = false
db.enabled, db.locked, db.showIdle, db.missingWarn = true, true, false, true
db.warnEdges, db.edgeAlpha, db.warnSound, db.warnEffect, db.warnColor, db.idleColor = true, 0.6, false, "blink", {}, {}
leaveCombat(); tick(5)
check(not edges:IsShown(), "no light on the screen edges out of combat")
SOUNDS = {}; enterCombat(); tick(2)
check(ns.mode == "missing" and edges:IsShown() and edges.tex.color[1] == 1 and edges.tex.color[2] < 0.1, "edges light up red by default")
check(#SOUNDS == 0, "sound is off by default")
for _, effect in ipairs(ns.WARN_EFFECTS) do
    db.warnEffect = effect.key
    local a, z, m = 1, 0, 0
    for i = 1, 300 do tick(0.02); a = math.min(a, edges.alpha); z = math.max(z, edges.alpha); m = math.max(m, edges.alpha) end
    check(m <= 0.6001 and (effect.key == "steady" and z - a < 0.001 or effect.key ~= "steady" and z - a > 0.4), "effect " .. effect.key)
end
db.warnEffect = "beat"; local big = 0
local function tallest() local h = 0; for _, f in ipairs(AllFrames) do if f.parent == display and rawget(f, "left") and f:IsShown() then h = math.max(h, f.left.fire.h) end end return h end
for i = 1, 200 do tick(0.02); big = math.max(big, tallest()) end
check(big > db.size * 1.08, "heartbeat grows the crescents")
fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", 20164); tick(1)
check(not edges:IsShown() and ns.mode == "active" and tallest() == db.size, "casting a Seal ends it and restores the size")
ns.state.expires = GetTime(); db.warnSound = true; tick(3)
check(ns.mode == "missing" and #SOUNDS == 1, "sound plays once"); tick(5); check(#SOUNDS == 1, "and does not repeat")
db.warnEdges = false; ns.ApplyVisual(false); check(not edges:IsShown(), "edges can be turned off"); db.warnEdges = true
leaveCombat(); check(not edges:IsShown() and display.scripts.OnUpdate == nil, "nothing left running after the fight")
db.warnSound = false; SlashCmdList.PALASEALTRACKER("")
findSwatch("warnColor"):Click(); ColorPickerFrame.info.swatchFunc()
check(db.warnColor[2] == 0.9 and edges:IsShown() and edges.tex.color[2] == 0.9, "warning colour picked and shown at once")
tick(4); check(not edges:IsShown(), "the test ends by itself")
db.showIdle = true; ns.preview = nil
findSwatch("idleColor"):Click(); ColorPickerFrame.info.swatchFunc()
local painted
for _, f in ipairs(AllFrames) do if f.parent == display and rawget(f, "left") and f:IsShown() then painted = f.left.fire.color end end
check(ns.mode == "idle" and painted[2] == 0.9, "last Seal shown in the chosen colour")
db.idleColor = {}; ns.ApplyVisual(false)
for _, f in ipairs(AllFrames) do if f.parent == display and rawget(f, "left") and f:IsShown() then painted = f.left.fire.color end end
local jr = ns.Color("JUSTICE"); check(painted[1] == jr, "default keeps the Seal's own colour")
findButton("Heartbeat"):Click(); check(db.warnEffect == "beat" and ns.mode == "missing", "effect button")
SlashCmdList.PALASEALTRACKER(""); check(not edges:IsShown(), "closing the options stops the test")
-- ===== 1.6 =====
local echoFrame, echoEvents = ns.echoFrame, ns.echoEvents
local function etick(sec) for i = 1, math.floor(sec / 0.02) do tick(0.02) local s = echoFrame.scripts.OnUpdate if s and echoFrame:IsShown() then s(echoFrame, 0.02) end end end
local function eevent(...) echoEvents.scripts.OnEvent(echoEvents, ...) end
local function slot() for _, f in ipairs(AllFrames) do if f.parent == display and rawget(f, "left") and f:IsShown() then return f end end end
local function fresh()
    for key, value in pairs(ns.DEFAULTS) do db[key] = type(value) == "table" and {} or value end
    db.animation = "none"; AURAS = {}; SIM.buffUp = false; SIM.buffApi = false; DEAD = nil; PLAYERCLASS = nil; SOUNDS = {}
    ns.testMissing, ns.preview = nil, nil; ns.state.seal = nil; ns.state.known = true; ns.state.lastSeal = nil
    leaveCombat(); tick(3); ns.ApplyLayout(); ns.ApplyVisual(false)
end
local function cast(id) fire("UNIT_SPELLCAST_SUCCEEDED", "player", "g", id) end

-- fixes
fresh(); SPELLNAMES[20375] = "Siegel des Befehls"
cast(20375); AURAS = { { name = "Siegel des Befehls", spellId = 20375, expirationTime = GetTime() + 30, duration = 30 } }
tick(3); fire("UNIT_AURA", "player"); tick(1)
check(ns.state.seal == "COMMAND", "German client: Seal kept out of combat (by ID)")
AURAS[1].spellId = 777; fire("UNIT_AURA", "player"); tick(1)
check(ns.state.seal == "COMMAND", "German client: Seal kept out of combat (by its translated name)")
AURAS = {}; fire("UNIT_AURA", "player"); tick(1); check(ns.state.seal == nil, "cancelled Seal still noticed")
fresh(); db.animation = "fade"; db.animTime = 1.5
cast(20164); tick(3); cast(20375)
AURAS = { { name = "Seal of Command", spellId = 20375, expirationTime = GetTime() + 30, duration = 30 } }
fire("UNIT_AURA", "player"); tick(0.6)
local shown = 0; for _, f in ipairs(AllFrames) do if f.parent == display and rawget(f, "left") and f:IsShown() then shown = shown + 1 end end
check(shown == 2, "swap animation is not cut short by the buff check"); tick(2)
fresh(); db.locked = false; ns.ApplyVisual(false)
check(display:IsShown() and ns.mode == "idle", "unlocked: something to drag, options closed too"); db.locked = true; ns.ApplyVisual(false)
check(not display:IsShown(), "locked again: hidden")
fresh(); cast(20375); fire("UNIT_AURA", "player"); tick(3)
check(ns.state.seal == nil, "Seal cancelled right after casting is noticed")

-- expiry sound
fresh(); db.expirySound = true; enterCombat(); SOUNDS = {}; cast(20375); tick(24.5)
check(#SOUNDS == 0, "no sound too early"); tick(1); check(#SOUNDS == 1, "sound 5 seconds before the end"); tick(4); check(#SOUNDS == 1, "only once")
cast(20375); tick(20); cast(20375); tick(20); check(#SOUNDS == 1, "recast in time: no sound"); db.warnSeconds = 8; tick(3); check(#SOUNDS == 2, "changed lead time counts at once")
fresh(); db.expirySound = true; cast(20375); AURAS = { { name = "Seal of Command", spellId = 20375, expirationTime = GetTime() + 30, duration = 30 } }
tick(28); check(#SOUNDS == 0, "quiet out of combat"); fresh(); db.expirySound = true; db.expiryCombat = false; cast(20375); tick(28); check(#SOUNDS == 1, "unless wanted")

-- visibility
fresh(); db.visibility = "combat"; cast(20375); tick(1)
check(not display:IsShown(), "only in combat: hidden outside"); enterCombat(); check(display:IsShown() and ns.mode == "active", "shown when the fight starts")
leaveCombat(); check(not display:IsShown(), "hidden after the fight")
fresh(); db.visibility = "fade"; cast(20375); tick(1); check(math.abs(display.alpha - 0.35) < 0.01, "faded out of combat")
enterCombat(); check(display.alpha > 0.99, "full in combat"); leaveCombat(); check(math.abs(display.alpha - 0.35) < 0.01, "faded again")
fresh(); db.visibility = "combat"; cast(20375); tick(40); enterCombat(); check(ns.state.seal == nil, "Seal that ran out while hidden is not shown")

-- emptying crescents
fresh(); cast(20375); tick(15); check(slot().fill == 1, "drain off: full")
db.drain = "top"; tick(0.2); local s = slot()
check(s.fill > 0.45 and s.fill < 0.53 and math.abs(s.left.fire.h - db.size * s.fill) < 0.01, "half empty at half time")
check(math.abs(s.left.fire.coord[3] - (1 - s.fill)) < 0.001 and s.left.fire.coord[1] == 1 and s.right.fire.coord[1] == 0 and s.left.ghost:IsShown(), "cut from the top, mirrored side too, faint rest shown")
db.drain = "ends"; tick(1); s = slot(); check(math.abs(s.left.fire.coord[3] + s.left.fire.coord[4] - 1) < 0.001, "cut from both ends")
cast(20375); tick(0.1); check(slot().fill > 0.98, "full again after a recast"); db.drain = "off"; tick(0.2)
check(slot().left.fire.coord[3] == 0 and slot().left.fire.h == db.size and not slot().left.ghost:IsShown(), "switched off: whole picture back")
db.drain = "top"; tick(16); SlashCmdList.PALASEALTRACKER(""); ns.TestDrain(); tick(1.5); check(slot().fill < 0.6, "preview empties them"); tick(3); check(slot().fill == 1, "and fills them again"); SlashCmdList.PALASEALTRACKER("")

-- Echo dots
fresh(); SIM.talent = false; ns.InitEcho(); enterCombat(); cast(20375)
check(not echoEvents.events.PLAYER_SWING, "no talent: swings are not watched"); eevent("PLAYER_SWING"); check(not echoFrame:IsShown(), "no talent: no dots")
SIM.talent = true; eevent("SPELLS_CHANGED"); check(ns.hasEcho and echoEvents.events.PLAYER_SWING, "talent learned: swings watched")
eevent("PLAYER_SWING"); check(echoFrame:IsShown() and ns.echo.stacks == 1, "first copy")
check(ns.echoDots[1].body.texture:find("pip_blades.png") and ns.echoDots[1].tint.texture:find("pip_blades_tint.png") and ns.echoDots[1].tint.color[1] > 0.8 and ns.echoDots[1].glow:IsShown() and not ns.echoDots[2].glow:IsShown(), "dots match the Seal's style")
etick(1); check(echoFrame.scripts.OnUpdate == nil, "no loop while the dots rest")
for i = 1, 4 do eevent("PLAYER_SWING"); etick(0.5) end check(ns.echo.stacks == 3 and echoFrame.scripts.OnUpdate, "three at most, pulsing when full")
cast(20164); eevent("PLAYER_SWING"); check(ns.echo.seal == "JUSTICE" and ns.echo.stacks == 1 and ns.echoDots[1].body.texture:find("pip_chain"), "another Seal releases them and starts its own")
db.styles.JUSTICE = "wing"; ns.RefreshEcho(); check(ns.echoDots[1].body.texture:find("pip_wing"), "wings on the Seal: wing dots")
db.pips.JUSTICE = "crystal"; ns.RefreshEcho(); check(ns.echoDots[1].body.texture:find("pip_crystal"), "own dot shape")
etick(14); check(echoFrame:IsShown(), "still stored after 14 s"); etick(1.2); check(not echoFrame:IsShown() and ns.echo.seal == nil, "gone after 15 s")
cast(20375); eevent("PLAYER_SWING"); eevent("PLAYER_EQUIPMENT_CHANGED", 16); check(not echoFrame:IsShown(), "new weapon clears them")
eevent("PLAYER_SWING"); ns.state.seal = nil; eevent("PLAYER_SWING"); check(ns.echo.stacks == 1, "a swing without a Seal changes nothing")
SIM.talent = false; eevent("SPELLS_CHANGED"); check(not echoFrame:IsShown() and not echoEvents.events.PLAYER_SWING, "respec: dots gone")
SIM.talent = true; db.echoPips = false; ns.UpdateEcho(); check(not echoEvents.events.PLAYER_SWING, "option off: swings not watched")
SIM.talent = false; ns.UpdateEcho(); ns.TestEcho("LIGHT"); check(echoFrame:IsShown(), "test works without the talent"); etick(6); check(not echoFrame:IsShown() and echoFrame.scripts.OnUpdate == nil, "test ends")
leaveCombat(); SlashCmdList.PALASEALTRACKER(""); db.pips = {}
local dotButton; for _, f in ipairs(AllFrames) do if rawget(f, "dotSeal") == "JUSTICE" then dotButton = f end end
dotButton:Click(); local dl = PalaSealTrackerDotList; check(dl:IsShown() and #dl.entries == 20 and dl.entries[1].chosen:IsShown(), "dot list: match + 19 shapes")
dl.entries[1 + ns.STYLE_BY_KEY.boneskull.index]:Click(); check(db.pips.JUSTICE == "boneskull" and not dl:IsShown() and echoFrame:IsShown(), "choosing a shape sets and shows it")
dotButton:Click(); dl.entries[1]:Click(); check(db.pips.JUSTICE == nil, "back to matching"); SlashCmdList.PALASEALTRACKER(""); check(not echoFrame:IsShown(), "closing the options ends the test")
SlashCmdList.PALASEALTRACKER("echo")

-- found by the review
fresh(); db.locked = false; inCombat = true; ns.state.inCombat = false; fire("PLAYER_ENTERING_WORLD")
check(not display:IsShown() and ns.state.inCombat, "reload in combat while unlocked: nothing in the way of the mouse")
fresh(); enterCombat(); cast(20164); SPELLNAMES[999001] = "Seal of Command"; local known = IsPlayerSpell; IsPlayerSpell = function(id) return id ~= 999001 and known(id) end
cast(999001); check(ns.state.seal == "JUSTICE", "a proc named like a Seal is not a cast"); SPELLNAMES[999002] = "Seal of Command"; cast(999002); check(ns.state.seal == "COMMAND", "an unlisted rank the player knows is"); IsPlayerSpell = known
fresh(); db.expirySound, db.expiryCombat = true, false; enterCombat(); cast(20375); tick(26); check(#SOUNDS == 1, "sound played")
AURAS = { { name = "Seal of Command", spellId = 20375, expirationTime = ns.state.expires + 0.5, duration = 30 } }; leaveCombat(); tick(2); check(#SOUNDS == 1, "corrected end time does not play it again")
fresh(); db.expirySound = true; cast(20375); AURAS = { { name = "Seal of Command", spellId = 20375, expirationTime = GetTime() + 30, duration = 30 } }
tick(26); check(#SOUNDS == 0, "quiet before the fight"); enterCombat(); tick(0.1); check(#SOUNDS == 1, "fight starts just before the end: sound")
fresh(); db.visibility = "fade"; ns.TestEcho("LIGHT"); check(echoFrame.alpha > 0.99, "Echo test in full"); ns.StopEchoTest()
SIM.talent = true; ns.UpdateEcho(); enterCombat(); cast(20375); eevent("PLAYER_SWING"); check(echoFrame.alpha > 0.99, "dots full in combat")
leaveCombat(); check(math.abs(echoFrame.alpha - 0.35) < 0.01, "dots dimmed outside too"); db.visibility = "combat"; ns.ApplyVisual(false); check(not echoFrame:IsShown(), "and hidden with In combat")
db.enabled = false; ns.TestEcho("LIGHT"); check(echoFrame:IsShown(), "Echo test works with the crescents off"); ns.StopEchoTest(); db.enabled = true; SIM.talent = false; ns.UpdateEcho()
fresh(); db.locked = false; ns.ApplyVisual(false); display.scripts.OnDragStart(display); local stopped = false; display.StopMovingOrSizing = function() stopped = true end
enterCombat(); check(stopped, "a fight ends the dragging"); db.locked = true

-- silence, stun and real loss of the Seal
fresh(); SIM.buffApi = false; SIM.buffUp = true; enterCombat(); cast(20164); tick(3); poke()
SIM.silenced = true; poke(); check(ns.state.seal == "JUSTICE" and ns.mode == "active", "silenced: Seal stays")
SIM.silenced = false; poke(); check(ns.state.seal == "JUSTICE", "and after it")
C_LossOfControl = { GetActiveLossOfControlDataCount = function() return 1 end }; SIM.buffUp = false; poke(); check(ns.state.seal == "JUSTICE", "stunned: Judgement is not believed")
C_LossOfControl = nil; poke(); check(ns.state.seal == nil, "Seal cancelled in combat: noticed")
tick(1.5); check(ns.mode == "missing", "and warned about"); poke(); check(ns.state.seal == nil, "a cancelled Seal does not come back")
SIM.buffUp = true; poke(); check(ns.state.seal == "JUSTICE" and ns.mode == "active", "wrongly cleared Seal comes back by itself")
SIM.silenced = true; SIM.buffUp = false; poke(); SIM.silenced = false; poke(); check(ns.state.seal == nil, "lost during a silence: noticed after it")
cast(20375); check(ns.state.lost == nil and ns.state.seal == "COMMAND", "new cast wins")
SIM.buffUp = false; fire("SPELL_UPDATE_USABLE"); tick(1); check(ns.state.seal == "COMMAND", "not cleared right after a cast")
issecretvalue = function(v) return v == "SECRET" end; local usable = C_Spell.IsSpellUsable; C_Spell.IsSpellUsable = function() return "SECRET", "SECRET" end
SIM.buffUp = true; cast(20164); tick(3); poke(); check(ns.state.seal == "JUSTICE", "hidden answers clear nothing"); SlashCmdList.PALASEALTRACKER("status"); C_Spell.IsSpellUsable = usable; issecretvalue = nil
SIM.buffUp = false

-- the tip about the Cooldown Manager
local said = {}; local realPrint = print; print = function(...) said[#said + 1] = tostring((...)) end
local function tips() local n = 0; for _, line in ipairs(said) do if line:find("tip:", 1, true) then n = n + 1 end end return n end
fresh(); db.trackerFound, db.trackerHint = nil, nil; SIM.buffApi = false; SIM.buffUp = true
leaveCombat(); tick(4); local none = tips(); enterCombat(); cast(20164); tick(2); poke(); local during = tips(); leaveCombat(); tick(4); local after = tips()
enterCombat(); cast(20164); tick(2); poke(); leaveCombat(); tick(4); local again = tips(); print = realPrint
check(none == 0 and during == 0 and after == 1 and again == 1, "tip: not before a fight, not in it, once after it")
check(ns.TrackerStatus():find("Recommended"), "options recommend it")
-- Blizzard's Cooldown Manager
local entry = { cooldownInfo = { spellID = 1, linkedSpellIDs = { 20375, 20164 } }, isActive = true }
local other = { cooldownInfo = { spellID = 25780, linkedSpellIDs = {} }, isActive = true }
BuffBarCooldownViewer = { shown = true, IsVisible = function(v) return v.shown end, GetChildren = function() return other, {}, entry end }
fresh(); SIM.buffApi = false; SIM.buffUp = true; enterCombat(); cast(20164); tick(2); poke(); check(ns.state.trackerSeen, "Cooldown Manager followed"); check(db.trackerFound and ns.TrackerStatus():find("Following"), "options say it is followed"); db.trackerHint = nil; ns.TrackerHint(); check(db.trackerHint == nil, "no tip for players who have it")
SIM.silenced = true; poke(); check(ns.state.seal == "JUSTICE", "silenced: Seal stays")
entry.isActive = false; SIM.buffUp = false; fire("UNIT_AURA", "player"); tick(0.8); check(ns.state.seal == nil and ns.lastRemoval:find("^Cooldown Manager"), "cancelled during a silence: noticed at once")
tick(1.6); check(ns.mode == "missing", "and warned about")
entry.isActive = true; fire("UNIT_AURA", "player"); tick(0.5); check(ns.state.seal == "JUSTICE", "and back if it is there"); SIM.silenced = false
SIM.buffUp = false; poke(); check(ns.state.seal == "JUSTICE", "Cooldown Manager outranks Judgement")
entry.isActive = false; cast(20375); tick(0.5); entry.isActive = true; poke(); check(ns.state.seal == "COMMAND", "changing Seals is not a loss")
BuffBarCooldownViewer.shown = false; entry.isActive = false; SIM.buffUp = true; poke(); check(ns.state.seal == "COMMAND", "a hidden Cooldown Manager is not asked")
SIM.buffUp = false; poke(); check(ns.state.seal == nil and ns.lastRemoval:find("^Judgement"), "then Judgement is used")
BuffBarCooldownViewer.shown = true; entry.isActive = "SECRET"; issecretvalue = function(v) return v == "SECRET" end; SIM.buffUp = true; cast(20164); tick(2); poke(); check(ns.state.seal == "JUSTICE" and not ns.state.trackerSeen, "hidden answer ignored"); issecretvalue = nil
BuffBarCooldownViewer.GetChildren = function() error("blocked") end; poke(); check(ns.state.seal == "JUSTICE", "errors are harmless"); BuffBarCooldownViewer = nil; SIM.buffUp = false

-- other classes (last: it switches the events off)
fresh(); PLAYERCLASS = "MAGE"; fire("ADDON_LOADED", "PalaSealTracker")
check(next(events.events) == nil and not PalaSealTrackerMinimapButton:IsShown() and not display:IsShown(), "other classes: no events, no button")
db.locked = false; ns.ApplyVisual(false); check(not display:IsShown(), "other classes: nothing on screen")
print("ALL TESTS PASSED")
''')
