-- Minimal fake WoW API: enough to load the addon, fire events and run OnUpdate.
local now = 100
function GetTime() return now end
function Advance(dt) now = now + dt end
local log = {}
function print(...) local t = {} for i = 1, select("#", ...) do t[#t + 1] = tostring(select(i, ...)) end log[#log + 1] = table.concat(t, " "); io.write("[print] ", table.concat(t, " "), "\n") end

local allFrames = {}
local function newObject(kind, name, parent)
    local o = { kind = kind, name = name, parent = parent, shown = (kind ~= "Frame" and kind ~= "Button" and kind ~= "CheckButton") or true, scripts = {}, w = 0, h = 0, alpha = 1, events = {} }
    o.shown = true
    setmetatable(o, { __index = function(t, k)
        return function(self, ...) return nil end
    end })
    function o:SetScript(s, f) self.scripts[s] = f end
    function o:GetScript(s) return self.scripts[s] end
    function o:HookScript(s, f) local old = self.scripts[s]; self.scripts[s] = function(...) if old then old(...) end f(...) end end
    function o:Show() self.shown = true; if self.scripts.OnShow then self.scripts.OnShow(self) end end
    function o:Hide() local was = self.shown; self.shown = false; if was and self.scripts.OnHide then self.scripts.OnHide(self) end end
    function o:SetShown(v) if v then self:Show() else self:Hide() end end
    function o:IsShown() return self.shown end
    function o:IsVisible() local f = self while f do if not rawget(f, "shown") then return false end f = rawget(f, "parent") end return true end
    function o:SetSize(w, h) self.w, self.h = w, h end
    function o:SetWidth(w) self.w = w end
    function o:SetHeight(h) self.h = h end
    function o:GetWidth() return self.w end
    function o:GetHeight() return self.h end
    function o:SetAlpha(a) assert(type(a) == "number" and a >= 0 and a <= 1.0001, "bad alpha " .. tostring(a)); self.alpha = a end
    function o:GetAlpha() return self.alpha end
    function o:GetFrameLevel() return 1 end
    function o:GetCenter() return 500, 400 end
    function o:GetEffectiveScale() return 1 end
    function o:GetPoint() return "CENTER", nil, "CENTER", 0, 0 end
    function o:RegisterEvent(e) self.events[e] = true end
    function o:UnregisterEvent(e) self.events[e] = nil end
    function o:UnregisterAllEvents() self.events = {} end
    function o:SetTexCoord(...) self.coord = { ... } end
    function o:RegisterUnitEvent(e) self.events[e] = true end
    function o:SetTexture(t) self.texture = t end
    function o:SetVertexColor(r, g, b) assert(type(r) == "number" and type(g) == "number" and type(b) == "number", "bad colour"); self.color = { r, g, b } end
    function o:SetBackdropColor(r, g, b) assert(type(r) == "number" and type(g) == "number" and type(b) == "number", "bad colour"); self.backdrop = { r, g, b } end
    function o:SetText(t) self.text = t end
    function o:GetText() return self.text end
    function o:GetStringWidth() return 50 end
    function o:SetChecked(v) self.checked = v end
    function o:GetChecked() return self.checked end
    function o:SetValue(v) self.value = v; if self.scripts.OnValueChanged then self.scripts.OnValueChanged(self, v) end end
    function o:CreateTexture() return newObject("Texture", nil, self) end
    function o:CreateFontString() return newObject("FontString", nil, self) end
    function o:SetRotation(r) assert(type(r) == "number") self.rotation = r end
    function o:Click(btn) if self.scripts.OnClick then self.scripts.OnClick(self, btn or "LeftButton") end end
    return o
end

function CreateFrame(kind, name, parent, template)
    local f = newObject(kind, name, parent)
    if name then _G[name] = f end
    allFrames[#allFrames + 1] = f
    if template and template:find("Slider") then f.Low = newObject("FontString"); f.High = newObject("FontString"); f.Text = newObject("FontString") end
    return f
end
AllFrames = allFrames
UIParent = newObject("Frame", "UIParent")
GameTooltip = newObject("Frame", "GameTooltip")
ColorPickerFrame = newObject("Frame", "ColorPickerFrame")
function ColorPickerFrame:SetupColorPickerAndShow(info) self.info = info end
function ColorPickerFrame:GetColorRGB() return 0.1, 0.9, 0.3 end
UISpecialFrames = {}
SlashCmdList = {}
STANDARD_TEXT_FONT = "Fonts\\FRIZQT__.TTF"
inCombat = false
function InCombatLockdown() return inCombat end
function strtrim(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
function GetScreenWidth() return 1920 end
function GetScreenHeight() return 1080 end
local timers = {}
C_Timer = { After = function(d, f) timers[#timers + 1] = { at = now + d, f = f } end }
function RunTimers() local list = timers; timers = {}; for _, t in ipairs(list) do if t.at <= now then t.f() else timers[#timers + 1] = t end end end
SPELLNAMES = { [12345] = "Judgement", [99999] = "Seal of Wisdom", [5] = "Fireball" }
C_Spell = { GetSpellName = function(id) return SPELLNAMES[id] end }
AURAS = {}
C_UnitAuras = { GetAuraDataByIndex = function(unit, i) return AURAS[i] end }

Minimap = CreateFrame("Frame", "Minimap")
function Minimap:GetWidth() return 140 end
function Minimap:GetCenter() return 1800, 900 end
function GetCursorPosition() return 1700, 950 end
function IsPlayerSpell(id) if id == 1310735 then return SIM.talent and true or false end return true end
function UnitIsDeadOrGhost() return DEAD or false end
function UnitClass() return "x", PLAYERCLASS or "PALADIN" end
SIM = { buffUp = false, blindInCombat = false, buffApi = true, judgementWorks = true }
C_Spell.IsSpellUsable = function(id)
  if SIM.silenced then return false, false end
  if id ~= 20271 then return true, false end
  if SIM.blindInCombat and inCombat then return false, false end
  if not SIM.judgementWorks then return true, false end
  return SIM.buffUp, false
end
C_UnitAuras.GetPlayerAuraBySpellID = function(id)
  if not SIM.buffApi then return nil end
  if SIM.blindInCombat and inCombat then return nil end
  if SIM.hiddenBuffID == id then return nil end   -- a Seal whose buff has another ID than its spell
  if SIM.buffUp then return { spellId = id } end
  return nil
end
math.atan2 = math.atan2 or math.atan

SOUNDS = {}
function PlaySound(id) SOUNDS[#SOUNDS + 1] = id end
