--------------------------------------------------------------------------
-- PalaSealTracker options panel (/pst)
--
-- A movable window you can resize from its bottom-right corner; the content scrolls when the
-- window is made small. Built the first time it is opened.
--------------------------------------------------------------------------

local _, ns = ...

local panel
local controls = {}   -- every control has a :Refresh() that reads the saved setting again
local sealRows = {}
local animButtons = {}
local effectButtons = {}

local GOLD = { 1, 0.82, 0 }

local function DB() return ns.db end

local function AfterChange(relayout)
    if relayout then ns.ApplyLayout() end
    ns.ApplyVisual(false)
end

local function Tooltip(widget, title, text)
    widget:HookScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText(title)
        if text then GameTooltip:AddLine(text, 1, 1, 1, true) end
        GameTooltip:Show()
    end)
    widget:HookScript("OnLeave", function() GameTooltip:Hide() end)
end

--------------------------------------------------------------------------
-- Small widget helpers
--------------------------------------------------------------------------

local function Heading(parent, text, y)
    local fs = parent:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    fs:SetPoint("TOPLEFT", parent, "TOPLEFT", 8, y)
    fs:SetText(text)
    local line = parent:CreateTexture(nil, "ARTWORK")
    line:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 0.35)
    line:SetHeight(1)
    line:SetPoint("TOPLEFT", fs, "BOTTOMLEFT", 0, -3)
    line:SetPoint("RIGHT", parent, "RIGHT", -8, 0)
    return fs
end

local function Check(parent, label, x, y, key, tip, onChange)
    local check = CreateFrame("CheckButton", nil, parent, "UICheckButtonTemplate")
    check:SetSize(24, 24)
    check:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
    local text = check:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    text:SetPoint("LEFT", check, "RIGHT", 2, 0)
    text:SetText(label)
    check:SetScript("OnClick", function(self)
        DB()[key] = self:GetChecked() and true or false
        if onChange then onChange() else AfterChange(false) end
    end)
    if tip then Tooltip(check, label, tip) end
    check.Refresh = function() check:SetChecked(DB()[key] and true or false) end
    controls[#controls + 1] = check
    return check
end

-- step can be fractional; fmt turns the value into the text shown next to the slider
local function Slider(parent, label, x, y, minV, maxV, step, get, set, fmt)
    local slider = CreateFrame("Slider", nil, parent, "OptionsSliderTemplate")
    slider:SetPoint("TOPLEFT", parent, "TOPLEFT", x + 4, y - 18)
    slider:SetWidth(190)
    slider:SetMinMaxValues(minV, maxV)
    slider:SetValueStep(step)
    if slider.SetObeyStepOnDrag then slider:SetObeyStepOnDrag(true) end
    if slider.Low then slider.Low:SetText("") end
    if slider.High then slider.High:SetText("") end
    if slider.Text then slider.Text:SetText("") end

    local title = parent:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    title:SetPoint("BOTTOMLEFT", slider, "TOPLEFT", -2, 3)
    title:SetText(label)
    local valueText = parent:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    valueText:SetPoint("BOTTOMRIGHT", slider, "TOPRIGHT", 0, 4)

    fmt = fmt or function(v) return tostring(v) end
    slider:SetScript("OnValueChanged", function(self, value)
        if self.updating then return end
        value = math.floor(value / step + 0.5) * step
        if value < minV then value = minV end
        if value > maxV then value = maxV end
        valueText:SetText(fmt(value))
        set(value)
    end)
    slider.Refresh = function()
        slider.updating = true
        slider:SetValue(get())
        slider.updating = false
        valueText:SetText(fmt(get()))
    end
    controls[#controls + 1] = slider
    return slider
end

local function Button(parent, text, width, onClick)
    local button = CreateFrame("Button", nil, parent, "UIPanelButtonTemplate")
    button:SetSize(width, 22)
    button:SetText(text)
    button:SetScript("OnClick", onClick)
    return button
end

-- onPick(r, g, b) runs on every change in the colour window
local function PickColor(r, g, b, onPick)
    local function apply() onPick(ColorPickerFrame:GetColorRGB()) end
    local info = {
        swatchFunc = apply,
        -- on this client the cancel callback can fire on any close, so it does nothing;
        -- use "Default" to go back to the original colour
        cancelFunc = function() end,
        hasOpacity = false,
        r = r, g = g, b = b,
    }
    if ColorPickerFrame.SetupColorPickerAndShow then
        ColorPickerFrame:SetupColorPickerAndShow(info)
    else
        ColorPickerFrame.func = apply
        ColorPickerFrame.cancelFunc = info.cancelFunc
        ColorPickerFrame.hasOpacity = false
        ColorPickerFrame:SetColorRGB(r, g, b)
        ColorPickerFrame.previousValues = { r = r, g = g, b = b }
        ShowUIPanel(ColorPickerFrame)
    end
end

local function OpenColorPicker(seal)
    local r, g, b = ns.Color(seal)
    PickColor(r, g, b, function(nr, ng, nb)
        DB().colors[seal] = { nr, ng, nb }
        ns.Refresh()
        ns.RefreshOptions()
    end)
end

local function Swatch(parent, size)
    local swatch = CreateFrame("Button", nil, parent, "BackdropTemplate")
    swatch:SetSize(size, size)
    swatch:SetBackdrop({ bgFile = "Interface/Buttons/WHITE8X8", edgeFile = "Interface/Buttons/WHITE8X8", edgeSize = 1 })
    swatch:SetBackdropBorderColor(1, 1, 1, 0.9)
    return swatch
end

-- A line "label [colour] [Default]". key: the saved colour table (empty = default); get: the colour in use
local function ColorLine(parent, label, x, y, key, tip, get, onChange)
    local text = parent:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    text:SetPoint("TOPLEFT", parent, "TOPLEFT", x + 4, y - 5)
    text:SetText(label)
    local swatch = Swatch(parent, 20)
    swatch:SetPoint("TOPLEFT", parent, "TOPLEFT", 224, y - 1)
    swatch.colorKey = key
    swatch:SetScript("OnClick", function()
        local r, g, b = get()
        PickColor(r, g, b, function(nr, ng, nb)
            DB()[key] = { nr, ng, nb }
            onChange()
            ns.RefreshOptions()
        end)
    end)
    Tooltip(swatch, label, tip)
    local reset = Button(parent, "Default", 64, function()
        DB()[key] = {}
        onChange()
        ns.RefreshOptions()
    end)
    reset:SetPoint("LEFT", swatch, "RIGHT", 8, 0)
    swatch.Refresh = function() swatch:SetBackdropColor(get()) end
    controls[#controls + 1] = swatch
end

--------------------------------------------------------------------------
-- One row per Seal (two lines):
--   picture | Seal name                            [Default]
--           | [style name  v]   [x] Flames   colour
--------------------------------------------------------------------------

local ROW_H = 62

local function AfterStyleChange(seal)
    ns.testMissing = nil
    ns.preview = seal          -- show the change on screen right away
    ns.Refresh()
    ns.RefreshOptions()
end

-- The list of styles: one shared window with every style drawn in the Seal's colour. Built when first used.
local styleList

local function BuildStyleList()
    local COLS, CELL_W, CELL_H = 2, 168, 44
    local lines = math.ceil(#ns.STYLES / COLS)
    local list = CreateFrame("Frame", "PalaSealTrackerStyleList", panel, "BackdropTemplate")
    list:SetFrameStrata("FULLSCREEN_DIALOG")
    list:SetClampedToScreen(true)
    list:EnableMouse(true)
    list:SetSize(COLS * CELL_W + 16, lines * CELL_H + 16)
    list:SetBackdrop({ bgFile = "Interface/Buttons/WHITE8X8", edgeFile = "Interface/Buttons/WHITE8X8", edgeSize = 1 })
    list:SetBackdropColor(0.05, 0.05, 0.08, 0.97)
    list:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 0.6)
    list:Hide()

    -- a click anywhere else closes the list
    local catcher = CreateFrame("Button", nil, list)
    catcher:SetFrameStrata("FULLSCREEN")
    catcher:SetAllPoints(UIParent)
    catcher:RegisterForClicks("AnyUp")
    catcher:SetScript("OnClick", function() list:Hide() end)

    list.entries = {}
    for i, style in ipairs(ns.STYLES) do
        -- filled column by column, so it reads from top to bottom
        local col, line = math.floor((i - 1) / lines), (i - 1) % lines
        local entry = CreateFrame("Button", nil, list)
        entry:SetSize(CELL_W, CELL_H)
        entry:SetPoint("TOPLEFT", list, "TOPLEFT", 8 + col * CELL_W, -8 - line * CELL_H)
        local chosen = entry:CreateTexture(nil, "BACKGROUND")
        chosen:SetAllPoints()
        chosen:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 0.22)
        local hover = entry:CreateTexture(nil, "HIGHLIGHT")
        hover:SetAllPoints()
        hover:SetColorTexture(1, 1, 1, 0.12)
        local pic = CreateFrame("Frame", nil, entry)
        pic:SetSize(52, 40)
        pic:SetPoint("LEFT", entry, "LEFT", 2, 0)
        entry.left, entry.right = ns.NewSide(pic, true), ns.NewSide(pic, false)
        ns.PlaceSide(entry.left, pic, 40, 2)
        ns.PlaceSide(entry.right, pic, 40, 2)
        local label = entry:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
        label:SetPoint("LEFT", pic, "RIGHT", 8, 0)
        label:SetText(style.label)
        entry.chosen, entry.key = chosen, style.key
        entry:SetScript("OnClick", function()
            DB().styles[list.seal] = style.key
            list:Hide()
            AfterStyleChange(list.seal)
        end)
        list.entries[i] = entry
    end
    return list
end

local function ToggleStyleList(button, seal)
    if not styleList then styleList = BuildStyleList() end
    if styleList:IsShown() and styleList.seal == seal then styleList:Hide() return end
    styleList.seal = seal
    local current = ns.Theme(seal)
    for _, entry in ipairs(styleList.entries) do
        ns.PaintSide(entry.left, seal, entry.key)
        ns.PaintSide(entry.right, seal, entry.key)
        entry.chosen:SetShown(entry.key == current)
    end
    styleList:ClearAllPoints()
    styleList:SetPoint("TOPLEFT", button, "BOTTOMLEFT", 0, -2)
    styleList:Show()
end

local function SealRow(parent, seal, y)
    local row = CreateFrame("Frame", nil, parent, "BackdropTemplate")
    row:SetHeight(ROW_H - 4)
    row:SetPoint("TOPLEFT", parent, "TOPLEFT", 8, y)
    row:SetPoint("RIGHT", parent, "RIGHT", -8, 0)
    row:SetBackdrop({ bgFile = "Interface/Buttons/WHITE8X8" })
    row:SetBackdropColor(1, 1, 1, 0.04)

    local pic = CreateFrame("Frame", nil, row)
    pic:SetSize(64, 52)
    pic:SetPoint("LEFT", row, "LEFT", 2, 0)
    local left, right = ns.NewSide(pic, true), ns.NewSide(pic, false)
    ns.PlaceSide(left, pic, 52, 2)
    ns.PlaceSide(right, pic, 52, 2)

    local name = row:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    name:SetPoint("TOPLEFT", pic, "TOPRIGHT", 8, -4)
    name:SetText(ns.SEAL_LABELS[seal])
    name:SetJustifyH("LEFT")

    local reset = Button(row, "Default", 64, function()
        DB().colors[seal] = nil
        DB().styles[seal] = nil
        DB().flames[seal] = nil
        AfterStyleChange(seal)
    end)
    reset:SetPoint("TOPRIGHT", row, "TOPRIGHT", -4, -4)
    Tooltip(reset, "Default", "Puts this Seal back to its own colour and thematic style.")

    -- style: opens the list of all styles
    local picker = Button(row, "", 146, function(self) ToggleStyleList(self, seal) end)
    picker:SetPoint("BOTTOMLEFT", pic, "BOTTOMRIGHT", 6, 2)
    local arrow = picker:CreateTexture(nil, "OVERLAY")
    arrow:SetTexture("Interface\\Buttons\\UI-ScrollBar-ScrollDownButton-Up")
    arrow:SetTexCoord(0.2, 0.8, 0.25, 0.75)
    arrow:SetSize(14, 12)
    arrow:SetPoint("RIGHT", picker, "RIGHT", -6, 0)
    Tooltip(picker, "Style", "Click to choose a style from the list.")

    local flames = CreateFrame("CheckButton", nil, row, "UICheckButtonTemplate")
    flames:SetSize(22, 22)
    flames:SetPoint("LEFT", picker, "RIGHT", 8, 0)
    local flamesText = flames:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    flamesText:SetPoint("LEFT", flames, "RIGHT", 0, 0)
    flamesText:SetText("Flames")
    flames:SetScript("OnClick", function(self)
        DB().flames[seal] = self:GetChecked() and true or false
        AfterStyleChange(seal)
    end)
    Tooltip(flames, "Flames", "Adds flames in the Seal's colour around any style. (Holy Flame and Bone Thorns always burn.)")

    local swatch = Swatch(row, 20)
    swatch:SetPoint("LEFT", flamesText, "RIGHT", 10, 0)
    swatch:SetScript("OnClick", function() OpenColorPicker(seal) end)
    Tooltip(swatch, "Colour", "Click to pick a colour for this Seal.")

    name:SetPoint("RIGHT", reset, "LEFT", -6, 0)
    name:SetWordWrap(false)

    -- clicking the picture previews this Seal on screen
    local preview = CreateFrame("Button", nil, row)
    preview:SetAllPoints(pic)
    preview:SetScript("OnClick", function()
        ns.preview = seal
        ns.ApplyVisual(true)
    end)
    Tooltip(preview, ns.SEAL_LABELS[seal], "Click to show it on screen (preview).")

    row.Refresh = function()
        ns.PaintSide(left, seal)
        ns.PaintSide(right, seal)
        local style = ns.STYLE_BY_KEY[ns.Theme(seal)]
        picker:SetText(style.label)
        flames:SetChecked(ns.Flames(seal) or style.builtInFlames)
        if style.builtInFlames then flames:Disable() else flames:Enable() end
        swatch:SetBackdropColor(ns.Color(seal))
    end
    sealRows[#sealRows + 1] = row
    return row
end

--------------------------------------------------------------------------
-- The window
--------------------------------------------------------------------------

local function SavePanelGeometry()
    local db = DB()
    db.optWidth, db.optHeight = math.floor(panel:GetWidth() + 0.5), math.floor(panel:GetHeight() + 0.5)
    local point, _, relPoint, x, y = panel:GetPoint()
    db.optPoint, db.optRelPoint, db.optX, db.optY = point, relPoint, x, y
end

local function Build()
    local db = DB()
    panel = CreateFrame("Frame", "PalaSealTrackerOptions", UIParent, "BackdropTemplate")
    panel:SetFrameStrata("DIALOG")
    panel:SetClampedToScreen(true)
    panel:SetMovable(true)
    panel:SetResizable(true)
    panel:EnableMouse(true)
    panel:RegisterForDrag("LeftButton")
    panel:SetBackdrop({
        bgFile = "Interface/DialogFrame/UI-DialogBox-Background",
        edgeFile = "Interface/DialogFrame/UI-DialogBox-Border",
        tile = true, tileSize = 32, edgeSize = 24,
        insets = { left = 6, right = 6, top = 6, bottom = 6 },
    })
    if panel.SetResizeBounds then
        panel:SetResizeBounds(400, 260, 1000, 1200)
    else
        if panel.SetMinResize then panel:SetMinResize(400, 260) end
        if panel.SetMaxResize then panel:SetMaxResize(1000, 1200) end
    end
    panel:SetSize(db.optWidth, db.optHeight)
    if db.optPoint then
        panel:SetPoint(db.optPoint, UIParent, db.optRelPoint or db.optPoint, db.optX or 0, db.optY or 0)
    else
        panel:SetPoint("CENTER")
    end
    panel:SetScript("OnDragStart", panel.StartMoving)
    panel:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        SavePanelGeometry()
    end)
    panel:Hide()
    table.insert(UISpecialFrames, "PalaSealTrackerOptions")   -- Escape closes it

    local title = panel:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    title:SetPoint("TOP", panel, "TOP", 0, -14)
    title:SetText("PalaSealTracker")

    local close = CreateFrame("Button", nil, panel, "UIPanelCloseButton")
    close:SetPoint("TOPRIGHT", panel, "TOPRIGHT", -4, -4)

    -- resize grip (bottom-right corner)
    local grip = CreateFrame("Button", nil, panel)
    grip:SetSize(16, 16)
    grip:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -6, 6)
    grip:SetNormalTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up")
    grip:SetHighlightTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Highlight")
    grip:SetPushedTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down")
    grip:SetScript("OnMouseDown", function() panel:StartSizing("BOTTOMRIGHT") end)
    grip:SetScript("OnMouseUp", function()
        panel:StopMovingOrSizing()
        SavePanelGeometry()
    end)
    Tooltip(grip, "Resize", "Drag to resize this window.")

    -- scrolling content
    local scroll = CreateFrame("ScrollFrame", "PalaSealTrackerOptionsScroll", panel, "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", panel, "TOPLEFT", 14, -40)
    scroll:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -34, 26)
    local content = CreateFrame("Frame", nil, scroll)
    content:SetSize(400, 10)
    scroll:SetScrollChild(content)
    scroll:SetScript("OnSizeChanged", function(self, width) content:SetWidth(math.max(300, width or self:GetWidth())) end)

    local y = -4
    local COL2 = 220

    ----------------------------------------------------------------------
    Heading(content, "Display", y); y = y - 30
    Check(content, "Show the seal crescents", 8, y, "enabled", "Turn the on-screen crescents off or on.")
    Check(content, "Lock position", COL2, y, "locked", "Untick to drag the crescents with the mouse. While unlocked and this window is open, they are always shown so you can place them around your character.")
    y = y - 26
    Check(content, "Show countdown", 8, y, "showTimer", "Seconds left on the Seal, between the crescents at the bottom.")
    Check(content, "Pulse before it ends", COL2, y, "warnPulse", "The crescents pulse during the last 5 seconds of the Seal.")
    y = y - 26
    Check(content, "Show last seal when none", 8, y, "showIdle", "Keeps the last Seal on screen, faded, when no Seal is active. Pick its colour below.")
    Check(content, "Minimap button", COL2, y, "minimap", "Left-click it for these options, right-click to lock or unlock the crescents, drag it around the minimap.", function()
        if ns.ApplyMinimapButton then ns.ApplyMinimapButton() end
    end)
    y = y - 28
    ColorLine(content, "Colour of the last seal", 8, y, "idleColor", "Colour of the faded crescents when no Seal is active (Show last seal when none). Default keeps the Seal's own colour.",
        function()
            if ns.IdleColor() then return ns.IdleColor() end
            return ns.Color(ns.state.lastSeal or "RIGHTEOUSNESS")
        end, function() AfterChange(false) end)
    y = y - 48

    Slider(content, "Crescent height", 8, y, 60, 600, 2, function() return DB().size end,
        function(v) DB().size = v; AfterChange(true) end, function(v) return v .. " px" end)
    Slider(content, "Gap (space for your character)", COL2, y, 0, 400, 1, function() return DB().gap end,
        function(v) DB().gap = v; AfterChange(true) end, function(v) return v .. " px" end)
    y = y - 52
    Slider(content, "Opacity", 8, y, 0.1, 1, 0.05, function() return DB().alpha end,
        function(v) DB().alpha = v; AfterChange(false) end, function(v) return math.floor(v * 100 + 0.5) .. "%" end)
    Slider(content, "Faded seal opacity", COL2, y, 0.1, 1, 0.05, function() return DB().idleAlpha end,
        function(v) DB().idleAlpha = v; AfterChange(false) end, function(v) return math.floor(v * 100 + 0.5) .. "%" end)
    y = y - 52

    local halfW = math.floor((GetScreenWidth and GetScreenWidth() or 1920) / 2)
    local halfH = math.floor((GetScreenHeight and GetScreenHeight() or 1080) / 2)
    Slider(content, "Horizontal position", 8, y, -halfW, halfW, 1, function() return DB().x end,
        function(v) DB().x = v; AfterChange(true) end)
    Slider(content, "Vertical position", COL2, y, -halfH, halfH, 1, function() return DB().y end,
        function(v) DB().y = v; AfterChange(true) end)
    y = y - 52

    local resetPos = Button(content, "Reset position", 120, function()
        DB().x, DB().y = ns.DEFAULTS.x, ns.DEFAULTS.y
        AfterChange(true)
        ns.RefreshOptions()
    end)
    resetPos:SetPoint("TOPLEFT", content, "TOPLEFT", 8, y)
    local resetSize = Button(content, "Reset size", 100, function()
        DB().size, DB().gap = ns.DEFAULTS.size, ns.DEFAULTS.gap
        AfterChange(true)
        ns.RefreshOptions()
    end)
    resetSize:SetPoint("LEFT", resetPos, "RIGHT", 8, 0)
    y = y - 40

    y = y - 6
    Heading(content, "Alerts", y); y = y - 30
    Check(content, "Warn when no Seal in combat", 8, y, "missingWarn", "Warns you when you are in combat without a Seal. Choose the colour and effects below.")
    local testMissing = Button(content, "Test", 60, function() ns.TestMissing() end)
    testMissing:SetPoint("TOPLEFT", content, "TOPLEFT", COL2 + 4, y - 1)
    Tooltip(testMissing, "Test", "Shows the warning for 3 seconds.")
    y = y - 28
    ColorLine(content, "Warning colour", 8, y, "warnColor", "Colour of the crescents and the screen edges while you have no Seal in combat. Default is red.",
        ns.WarnColor, function() ns.TestMissing() end)
    y = y - 30
    for i, effect in ipairs(ns.WARN_EFFECTS) do
        local button = Button(content, effect.label, 84, function()
            DB().warnEffect = effect.key
            ns.RefreshOptions()
            ns.TestMissing()
        end)
        button:SetPoint("TOPLEFT", content, "TOPLEFT", 8 + (i - 1) * 88, y)
        button.key = effect.key
        effectButtons[i] = button
    end
    y = y - 28
    Check(content, "Flash the screen edges", 8, y, "warnEdges", "The edges of the screen light up in the warning colour too.", function() ns.TestMissing() end)
    Check(content, "Warning sound", COL2, y, "warnSound", "Plays the raid warning sound once when the warning starts.", function()
        ns.testMissing = nil
        AfterChange(false)
        ns.TestMissing()
    end)
    y = y - 44
    Slider(content, "Screen edge strength", 8, y, 0.1, 1, 0.05, function() return DB().edgeAlpha end,
        function(v) DB().edgeAlpha = v; ns.TestMissing() end, function(v) return math.floor(v * 100 + 0.5) .. "%" end)
    y = y - 48
    Check(content, "Glow when Judgement is ready", 8, y, "judgementGlow", "The crescents flare up when Judgement can be used again, while a Seal is active.")
    local testFlare = Button(content, "Test", 60, function() ns.TestFlare() end)
    testFlare:SetPoint("TOPLEFT", content, "TOPLEFT", COL2 + 4, y - 1)
    Tooltip(testFlare, "Test", "Plays the glow once.")
    y = y - 40
    local judgementSlider = Slider(content, "Judgement cooldown", 8, y, 5, 15, 0.5, function() return DB().judgementCD end,
        function(v) DB().judgementCD = v end, function(v) return string.format("%.1f sec", v) end)
    Tooltip(judgementSlider, "Judgement cooldown", "The game hides real cooldowns from addons in combat, so a timer is used. Set it to the cooldown in your Judgement tooltip.")
    y = y - 50

    Heading(content, "Seal timer", y); y = y - 30
    Check(content, "Learn duration from buff", 8, y, "learnDuration", "Out of combat the addon reads your real Seal buff and uses its duration for the timer, so the timer matches your server without guessing.")
    Check(content, "Notice purges in combat", COL2, y, "combatCheck", "Removes the crescents when your Seal is purged or dispelled during combat. The combat log is blocked on this server, so it watches Judgement (which needs a Seal) and your Seal buff instead. Each check first learns whether it works on this client and is only used once it has proved itself.")
    y = y - 26
    local statusText = content:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    statusText:SetPoint("TOPLEFT", content, "TOPLEFT", 12, y - 4)
    statusText:SetPoint("RIGHT", content, "RIGHT", -96, 0)
    statusText:SetJustifyH("LEFT")
    local relearn = Button(content, "Relearn", 80, function()
        DB().judgementSignalOK, DB().buffSignalOK = nil, nil
        for key in pairs(ns.learn) do ns.learn[key] = false end
        ns.RefreshOptions()
    end)
    relearn:SetPoint("TOPRIGHT", content, "TOPRIGHT", -8, y)
    Tooltip(relearn, "Relearn", "Forget what the purge check learned and learn it again (after a game patch, for example).")
    controls[#controls + 1] = { Refresh = function() statusText:SetText("Purge check: " .. ns.CombatCheckStatus()) end }
    y = y - 34
    Slider(content, "Seal duration (timer)", 8, y, 10, 120, 1, function() return DB().duration end,
        function(v) DB().duration = v end, function(v) return v .. " sec" end)
    y = y - 50

    ----------------------------------------------------------------------
    Heading(content, "Seal change animation", y); y = y - 30
    for i, entry in ipairs(ns.ANIMATIONS) do
        local col, line = (i - 1) % 3, math.floor((i - 1) / 3)
        local button = Button(content, entry.label, 100, function()
            DB().animation = entry.key
            ns.RefreshOptions()
            ns.PreviewNext()
        end)
        button:SetPoint("TOPLEFT", content, "TOPLEFT", 8 + col * 108, y - line * 26)
        button.key = entry.key
        animButtons[#animButtons + 1] = button
    end
    y = y - 60
    Slider(content, "Animation length", 8, y, 0.1, 1.5, 0.05, function() return DB().animTime end,
        function(v) DB().animTime = v end, function(v) return string.format("%.2f sec", v) end)
    local previewButton = Button(content, "Preview next seal", 140, function() ns.PreviewNext() end)
    previewButton:SetPoint("TOPLEFT", content, "TOPLEFT", COL2 + 4, y - 14)
    Tooltip(previewButton, "Preview", "Shows the next Seal with the chosen animation. The preview ends when this window closes.")
    y = y - 50

    ----------------------------------------------------------------------
    Heading(content, "Seals", y); y = y - 30
    local allSimple = Button(content, "All simple", 96, function()
        for _, seal in ipairs(ns.SEAL_ORDER) do DB().styles[seal] = "simple"; DB().flames[seal] = false end
        ns.Refresh(); ns.RefreshOptions()
    end)
    allSimple:SetPoint("TOPLEFT", content, "TOPLEFT", 8, y)
    local allDetailed = Button(content, "Thematic", 96, function()
        wipe(DB().styles); wipe(DB().flames)
        ns.Refresh(); ns.RefreshOptions()
    end)
    allDetailed:SetPoint("LEFT", allSimple, "RIGHT", 6, 0)
    Tooltip(allDetailed, "Thematic styles", "Gives every Seal the style that fits what it does (radiant Righteousness, chains of Justice, a shield for Fury...).")
    local allColors = Button(content, "Default colours", 120, function()
        wipe(DB().colors)
        ns.Refresh(); ns.RefreshOptions()
    end)
    allColors:SetPoint("LEFT", allDetailed, "RIGHT", 6, 0)
    y = y - 30
    for _, seal in ipairs(ns.SEAL_ORDER) do
        SealRow(content, seal, y)
        y = y - ROW_H
    end

    local note = content:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
    note:SetPoint("TOPLEFT", content, "TOPLEFT", 8, y - 4)
    note:SetPoint("RIGHT", content, "RIGHT", -8, 0)
    note:SetJustifyH("LEFT")
    note:SetText("Click a Seal's picture to preview it. /pst opens this window (or the minimap button), /pst lock | unlock, /pst reset puts the crescents back in place, /pst status shows the current Seal and the purge check, /pst minimap shows or hides the minimap button.")
    y = y - 40

    content:SetHeight(-y)

    panel:SetScript("OnShow", function()
        ns.optionsOpen = true
        ns.RefreshOptions()
        ns.ApplyVisual(false)
    end)
    panel:SetScript("OnHide", function()
        ns.optionsOpen = false
        if styleList then styleList:Hide() end
        ns.preview, ns.testMissing = nil, nil
        ns.ApplyVisual(false)
    end)
end

function ns.RefreshOptions()
    if not panel then return end
    for _, control in ipairs(controls) do control.Refresh() end
    for _, row in ipairs(sealRows) do row.Refresh() end
    for _, button in ipairs(animButtons) do
        if button.key == DB().animation then button:LockHighlight() else button:UnlockHighlight() end
    end
    for _, button in ipairs(effectButtons) do
        if button.key == DB().warnEffect then button:LockHighlight() else button:UnlockHighlight() end
    end
end

function ns.ToggleOptions()
    if not ns.db then return end
    if not panel then
        local ok, err = pcall(Build)
        if not ok then
            if panel then panel:Hide() end
            panel = nil
            print("|cfff5c542PalaSealTracker|r could not build the options window: " .. tostring(err))
            return
        end
    end
    if panel:IsShown() then panel:Hide() else panel:Show() end
end
