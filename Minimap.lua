--------------------------------------------------------------------------
-- Minimap button: left-click opens the options, right-click locks / unlocks the crescents,
-- drag it to slide it around the minimap. Hidden with the option in /pst or with /pst minimap.
-- Parented to UIParent (only the minimap's position is read), the same safe setup SealGlow uses.
--------------------------------------------------------------------------

local _, ns = ...

local button = CreateFrame("Button", "PalaSealTrackerMinimapButton", UIParent)
button:SetSize(31, 31)
button:SetFrameStrata("MEDIUM")
button:SetFrameLevel(8)
button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
button:RegisterForDrag("LeftButton")
button:Hide()

local background = button:CreateTexture(nil, "BACKGROUND")
background:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
background:SetSize(20, 20)
background:SetPoint("TOPLEFT", 7, -5)

local icon = button:CreateTexture(nil, "ARTWORK")
icon:SetTexture("Interface\\Icons\\Spell_Holy_RighteousnessAura")
icon:SetTexCoord(0.05, 0.95, 0.05, 0.95)
icon:SetSize(17, 17)
icon:SetPoint("TOPLEFT", 7, -6)

local border = button:CreateTexture(nil, "OVERLAY")
border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
border:SetSize(50, 50)
border:SetPoint("TOPLEFT")

button:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")

local function Place()
    local angle = math.rad(ns.db.minimapAngle or 200)
    local radius = (Minimap:GetWidth() / 2) + 5
    button:ClearAllPoints()
    button:SetPoint("CENTER", Minimap, "CENTER", math.cos(angle) * radius, math.sin(angle) * radius)
end

function ns.ApplyMinimapButton()
    if not ns.db or not Minimap then return end
    if ns.db.minimap and not ns.otherClass then
        Place()
        button:Show()
    else
        button:Hide()
    end
end

button:SetScript("OnDragStart", function(self)
    self:SetScript("OnUpdate", function()
        local mx, my = Minimap:GetCenter()
        local px, py = GetCursorPosition()
        local scale = Minimap:GetEffectiveScale()
        ns.db.minimapAngle = math.deg(math.atan2(py / scale - my, px / scale - mx))
        Place()
    end)
end)
button:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)

button:SetScript("OnClick", function(_, mouseButton)
    if mouseButton == "RightButton" then
        ns.db.locked = not ns.db.locked
        ns.ApplyVisual(false)
        if ns.RefreshOptions then ns.RefreshOptions() end
        print("|cfff5c542PalaSealTracker|r " .. (ns.db.locked and "locked." or "unlocked: drag the crescents, then right-click again to lock them."))
    else
        ns.ToggleOptions()
    end
end)

button:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_LEFT")
    GameTooltip:SetText("PalaSealTracker")
    GameTooltip:AddLine("Left-click: options", 1, 1, 1)
    GameTooltip:AddLine("Right-click: " .. (ns.db.locked and "unlock" or "lock") .. " the crescents", 1, 1, 1)
    GameTooltip:AddLine("Drag: move this button", 0.7, 0.7, 0.7)
    GameTooltip:Show()
end)
button:SetScript("OnLeave", function() GameTooltip:Hide() end)

-- the minimap can change size (some UI scaling addons): place the button again when it does
if Minimap and Minimap.HookScript then
    Minimap:HookScript("OnSizeChanged", function() if ns.db and ns.db.minimap then Place() end end)
end
