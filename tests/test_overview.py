"""docs/specs/overview.md: the productions window (PalletDepotOverview)."""
from harness import Game, check, eq, test

SETUP = """
    addFillType(5, "FLOUR", "Flour", "/data/flour.xml")
    addFillType(6, "BREAD", "Bread", "/data/bread.xml")
    addFillType(7, "SUGAR", "Sugar", "/data/sugar.xml")
    addFillType(8, "CHEESE", "Cheese", "/data/cheese.xml")
    addFillType(9, "EGG", "Eggs", "/data/egg.xml")
    addFillType(10, "MILK", "Milk", nil)
    S = ProductionPoint.PROD_STATUS
    M = ProductionPoint.OUTPUT_MODE
    -- a bakery (no pickup lanes): bread from flour and sugar, and cake (off) from flour
    bakery = newProductionPoint({name = "bakery", spawner = false, capacity = 1000, products = {
        {fillType = 6, id = "bread", name = "Bread line", inputs = {{type = 5, amount = 10}, {type = 7, amount = 5}}, outputs = {{type = 6, amount = 10}}},
        {fillType = 9, id = "cake", name = "Cake line", status = S.INACTIVE, inputs = {{type = 5, amount = 20}}, outputs = {{type = 9, amount = 1}}}},
        levels = {[5] = 500, [6] = 950, [7] = 0, [9] = 0}})
    bakery.productionsIdToObj.bread.cyclesPerHour = 10
    bakery.productionsIdToObj.bread.costsPerActiveHour = 2
    bakery.productionsIdToObj.cake.costsPerActiveHour = 100
    bakery.owningPlaceable.getDailyUpkeep = function() return 30 end
    -- a hub with pickup lanes
    hub = newProductionPoint({hub = true, name = "North Hub", products = {{fillType = 8}, {fillType = 5}, {fillType = 9}},
        levels = {[8] = 100, [5] = 0.3, [9] = 950000}})
    theirs = newProductionPoint({name = "Theirs", farm = 2, products = {{fillType = 8}}})
    noStorage = newProductionPoint({name = "Field", storage = false, products = {{fillType = 8}}})
    PRICES[6], PRICES[9], PRICES[8] = 2, 0.5, 3
    g_currentMission.missionInfo.plannedDaysPerPeriod = 3
    function open()
        PalletDepotOverview.show()
        return OPEN_DIALOG
    end
    function cell(d, i, slot)
        local r = d.table.rows[i]
        local e = r:getAttribute("text" .. slot)
        return e.visible and e.text or nil, e.textColor
    end
    function name(d, i) return d.table.rows[i]:getAttribute("name").text end
    function key(d, action) return d:inputEvent(InputAction[action], 1, false) end
    function selectRow(d, i) d:onListSelectionChanged(d.table, 1, i) end
    function findRow(d, pred) for i, r in ipairs(d.rows) do if pred(r) then return i end end end
    function lineRow(d, id) return findRow(d, function(r) return r.production ~= nil and r.production.id == id end) end
    function settingRow(d, key) return findRow(d, function(r) return r.setting ~= nil and r.setting.key == key end) end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def opening():
    g = game()
    r = g.run("""
        PlayerInputComponent.registerGlobalPlayerActionEvents({}, true)
        local a = ACTION_EVENTS[1]
        a.callback(a.target)
        local first = OPEN_DIALOG
        a.callback(a.target)
        return a.action, a.target == PalletDepotOverview, a.triggerUp, a.triggerDown, a.startActive, a.priority, a.visible,
            first ~= nil, first.guiFile, #PROFILES, PROFILES[1]
    """)
    eq(r[:7], ("PALLET_DEPOT_OVERVIEW", True, False, True, True, "VERY_LOW", True),
       "OVW-001 registered with the player's global actions, help text visible at very low priority")
    eq(r[7:9], (True, "/mods/FS25_PalletDepot/gui/PalletDepotOverview.xml"), "OVW-001 the key opens the window")
    eq(r[9:], (1, "/mods/FS25_PalletDepot/gui/PalletDepotOverviewProfiles.xml"), "OVW-001 the styles load the first time only")


@test
def sites():
    g = game()
    r = g.run("""
        bakery.sharedThroughputCapacity = false
        hub.sharedThroughputCapacity = true
        local d = open()
        local names = {}
        for i, f in ipairs(d.facilities) do names[i] = f.name end
        local mill = newProductionPoint({name = "Mill", products = {{fillType = 5, status = S.INACTIVE}}})
        PalletDepotAutoManager.personal.hideInactiveSites = true
        local e = open()
        local hidden = {}
        for i, f in ipairs(e.facilities) do hidden[i] = f.title end
        g_currentMission.farmId = 3
        local none = open()
        return table.concat(names, ","), table.concat(hidden, ","), name(none, 1), #none.rows
    """)
    eq(r[0], "bakery (P),North Hub (S)", "OVW-002 the farm's buildings with storage, by name ignoring case; (S) / (P)")
    eq(r[1], "bakery,North Hub", "OVW-002 'Hide sites without active productions' leaves out buildings whose lines are all off")
    eq(r[2:], ("No productions", 1), "OVW-002 'No productions' without any")


@test
def top_and_strip():
    g = game()
    r = g.run("""
        local d = open()
        local a = {d.summaryText.text, d.titleText.text, d.page1.textColor[1], d.page2.textColor[1]}
        d:onClickPage4()
        local b = {d.titleText.text, d.page4.textColor[1], d.page1.textColor[1]}
        d:onClickPage2() local c2 = d.titleText.text
        d:onClickPage3() local c3 = d.titleText.text
        d:onClickPage5() local c5 = d.titleText.text
        d:onClickPage1() local c1 = d.titleText.text
        return a[1], a[2], a[3], a[4], b[1], b[2], b[3], c2, c3, c5, c1
    """)
    eq(r[:2], ("2 sites · 4 / 5 productions running", "Productions"), "OVW-003 the summary and the page title")
    eq(r[2:4], (0.92, 0.6), "OVW-003 the strip highlights the current page")
    eq(r[4:7], ("Logistics", 0.92, 0.6), "OVW-003 clicking a page in the strip opens it")
    eq(r[7:], ("Recipes", "Finances", "Settings", "Productions"), "OVW-003 every page from the strip")


@test
def productions_page():
    g = game()
    r = g.run("""
        local mixer = newProductionPoint({name = "Mixer", capacity = 1000, products = {
            {fillType = 10, inputs = {{type = 5, amount = 1}, {type = 6, amount = 1}, {type = 7, amount = 1}, {type = 8, amount = 1},
                {type = 9, amount = 1}, {type = 10, amount = 1}}, outputs = {{type = 10, amount = 1}}}},
            levels = {[5] = 1234, [6] = 1, [7] = 2, [8] = 3, [9] = 4, [10] = 5}})
        mixer.storage.capacities[5] = 1000000
        local d = open()
        local b = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "bakery" end)
        local m = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "Mixer" end)
        local h = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "North Hub" end)
        local bakeryInputs = {cell(d, b, 1), cell(d, b, 2), cell(d, b, 3)}
        local flour = d.table.rows[b]:getAttribute("icon1").image
        local mix = {cell(d, m, 4), cell(d, m, 5), name(d, m), cell(d, m + 1, 1), name(d, m + 1), cell(d, m, 1)}
        local hubCells = {cell(d, h, 1), cell(d, h, 2), cell(d, h, 3)}
        key(d, "MENU_EXTRA_1")                                     -- X: outputs
        local o = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "bakery" end)
        local outputs = {cell(d, o, 1), cell(d, o, 2), cell(d, o, 3)}
        local empty = newProductionPoint({hub = true, name = "Empty Hub", products = {{fillType = 8}}, levels = {[8] = 0}})
        local e = open()
        local er = findRow(e, function(r) return r.facility ~= nil and r.facility.title == "Empty Hub" end)
        return bakeryInputs[1], bakeryInputs[2], bakeryInputs[3], flour, mix[1], mix[2], mix[3], mix[4], mix[5], hubCells[1], hubCells[2],
            hubCells[3], outputs[1], outputs[2], outputs[3], cell(e, er, 1), mix[6]
    """)
    eq(r[:3], ("500 / 1,000 L", "0 / 1,000 L", None), "OVW-010 the inputs as stored / capacity, sorted by name")
    eq(r[3], "/hud/FLOUR.dds", "OVW-010 with the product's icon")
    eq(r[4:9], ("1,234 / 1,000,000 L", "5 / 1,000 L", "Mixer", "2 / 1,000 L", ""),
       "OVW-010 five per line (Bread, Cheese, Eggs, Flour, Milk, then Sugar), thousands with ',', the name on the first line only")
    eq(r[16], "1 / 1,000 L", "OVW-010 sorted by name: Bread first")
    eq(r[9:12], ("100 / 1,000,000 L", "950,000 / 1,000,000 L", None), "OVW-011 hubs list only products above 0.5 L")
    eq(r[12:15], ("950 / 1,000 L", "0 / 1,000 L", None), "OVW-010 X shows the outputs (bread, eggs)")
    eq(r[15], "Nothing in stock", "OVW-010 a building with nothing to show")


@test
def productions_page_colors():
    g = game()
    r = g.run("""
        bakery.productionsIdToObj.bread.status = S.MISSING_INPUTS
        bakery.storage.fillLevels[5] = 850               -- 85 %: not above 90 %
        local d = open()
        local b = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "bakery" end)
        local h = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "North Hub" end)
        local _, sugar = cell(d, b, 2)
        local _, flour = cell(d, b, 1)
        local _, eggs = cell(d, h, 2)
        local nameColor = d.table.rows[b]:getAttribute("name").textColor
        local hubName = d.table.rows[h]:getAttribute("name").textColor
        return sugar[1], flour[1], eggs[1], nameColor[1], nameColor[2], hubName[1]
    """)
    eq(r[:3], (0.6, 0.92, 1), "OVW-011 0.5 L or less dimmed, 85 % normal, above 90 % orange")
    eq(r[3:5], (1, 0.6), "OVW-012 a building with a stuck line has its name in orange")
    eq(r[5], 0.92, "OVW-012 others normal")


@test
def recipes_page():
    g = game()
    r = g.run("""
        hub.productionsIdToObj.flour.status = S.INACTIVE     -- off and only 0.3 L in stock
        hub.productionsIdToObj.egg.status = S.INACTIVE       -- off, but in stock
        local d = open()
        key(d, "MENU_EXTRA_2")                          -- C: recipes
        local title = d.titleText.text
        local bread = lineRow(d, "bread")
        local rows = {}
        for i, row in ipairs(d.rows) do rows[i] = row.production and row.production.id or (row.facility and "facility" or "spacer") end
        local a = {cell(d, bread, 1), cell(d, bread, 2), cell(d, bread, 3), d.table.rows[bread]:getAttribute("icon1").image,
            d.table.rows[bread]:getAttribute("status").text}
        local quiet = newProductionPoint({hub = true, name = "Quiet Hub", products = {{fillType = 8, status = S.INACTIVE}}, levels = {[8] = 0}})
        local e = open()
        key(e, "MENU_EXTRA_2")
        local q = findRow(e, function(r) return r.facility ~= nil and r.facility.title == "Quiet Hub" end)
        local many = newProductionPoint({name = "Many", products = {{fillType = 10, inputs = {{type = 5, amount = 1}, {type = 6, amount = 1},
            {type = 7, amount = 1}, {type = 8, amount = 1}, {type = 9, amount = 1}}, outputs = {{type = 10, amount = 1}}}}})
        local f = open()
        key(f, "MENU_EXTRA_2")
        local mr = findRow(f, function(r) return r.facility ~= nil and r.facility.title == "Many" end)
        return title, table.concat(rows, " "), a[1], a[2], a[3], a[4], a[5], cell(e, q, 1), cell(f, mr, 5), #f.rows[mr].slots
    """)
    eq(r[0], "Recipes", "OVW-020 the page")
    eq(r[1], "bread cake spacer cheese egg spacer", "OVW-020 one row per line, an empty row between buildings; a hub "
       "lists only running or stocked lines")
    eq(r[2:5], ("Bread line", "Flour: 10 L", "Sugar: 5 L"), "OVW-020 name and ingredients")
    eq(r[5:7], ("/hud/BREAD.dds", "Active"), "OVW-020 the product's icon and the status")
    eq(r[7], "No productions with stock", "OVW-020 a hub without such lines")
    eq(r[8:], ("Cheese: 1 L", 5), "OVW-020 up to four ingredients (the fifth, eggs, is left out)")


@test
def status_cells():
    g = game()
    r = g.run("""
        local line = bakery.productionsIdToObj.bread
        local function status(st)
            line.status = st
            local d = open()
            key(d, "MENU_EXTRA_2")
            local s = d.table.rows[lineRow(d, "bread")]:getAttribute("status")
            return s.text, s.textColor[1], s.textColor[2]
        end
        local a = {status(S.RUNNING)}
        local b = {status(S.MISSING_INPUTS)}
        local c = {status(S.NO_OUTPUT_SPACE)}
        local i = {status(S.INACTIVE)}
        line.status = S.RUNNING
        PalletDepotSchedules.data[bakery] = {bread = {enabled = true, months = {[1] = true}}}
        local d = open()
        d:onClickPage4()
        local s = d.table.rows[lineRow(d, "bread")]:getAttribute("status").text
        d:onClickPage2()
        local onRecipes = d.table.rows[lineRow(d, "bread")]:getAttribute("status").text
        return a[1], a[3], b[1], b[2], b[3], c[1], c[2], i[1], i[2], s, onRecipes
    """)
    eq(r[:2], ("Active", 0.82), "OVW-021 Active in green")
    eq(r[2:5], ("Active (!)", 1, 0.6), "OVW-021 missing inputs in orange")
    eq(r[5:7], ("Full", 1), "OVW-021 no output space in orange")
    eq(r[7:9], ("Inactive", 0.95), "OVW-021 Inactive in red")
    eq(r[9:], ("Active [S]", "Active"), "OVW-021 [S] on the Logistics page for an active schedule")


@test
def finances_page():
    g = game()
    r = g.run("""
        local d = open()
        key(d, "MENU_PAGE_PREV")                        -- Q
        local title = d.titleText.text
        local b = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "bakery" end)
        local h = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "North Hub" end)
        local v, c, n = cell(d, b, 1), cell(d, b, 2), cell(d, b, 3)
        local _, costColor = cell(d, b, 2)
        local _, netColor = cell(d, b, 3)
        local hv, _, hn = cell(d, h, 1), nil, cell(d, h, 3)
        local _, hubNetColor = cell(d, h, 3)
        return title, v, c, n, costColor[1], netColor[1], hv, hn, hubNetColor[2]
    """)
    eq(r[0], "Finances", "OVW-025 the page")
    # bakery: outputs bread 950 L x 2 + eggs 0; costs 30 x 3 days + bread 2/h x 24 (cake is off; the game's costs
    # per hour are for one day per month, so a month costs 24 hours' worth whatever the days per month)
    eq(r[1:4], ("$1,900", "$138 / month", "$1,762"), "OVW-025 value, running costs per month and net")
    eq(r[4:6], (0.95, 0.35), "OVW-025 costs red, a positive net green")
    eq(r[6:8], ("$475,300", "$475,300"), "OVW-025 a hub's stock value (cheese 100 x 3 + eggs 950,000 x 0.5)")
    eq(r[8], 0.82, "OVW-025 net green at or above zero")
    g = game()
    r = g.run("""
        bakery.storage.fillLevels[6] = 10
        local d = open()
        key(d, "MENU_PAGE_PREV")
        local b = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "bakery" end)
        local n, color = cell(d, b, 3)
        return n, color[1]
    """)
    eq(r, ("$-118", 0.95), "OVW-025 a net below zero in red")
    g = game()
    r = g.run("""
        local function costs()
            local d = open()
            key(d, "MENU_PAGE_PREV")
            local b = findRow(d, function(r) return r.facility ~= nil and r.facility.title == "bakery" end)
            local c = cell(d, b, 2)
            d:close()
            return c
        end
        bakery.owningPlaceable.getDailyUpkeep = function() return 0 end
        g_currentMission.missionInfo.plannedDaysPerPeriod = 1
        local one = costs()
        g_currentMission.missionInfo.plannedDaysPerPeriod = 12
        local twelve = costs()
        local bread = bakery.productionsIdToObj.bread
        bread.costsPerActiveHour = nil
        bread.costsPerActiveMinute = 0.5
        local perMinute = costs()
        bread.costsPerActiveMinute = nil
        bread.costsPerActiveMonth = 720
        local perMonth = costs()
        bakery.owningPlaceable.getDailyUpkeep = function() return 30 end
        local upkeep = costs()
        return one, twelve, perMinute, perMonth, upkeep
    """)
    eq(r[:2], ("$48 / month", "$48 / month"), "OVW-025 a line's running costs per month do not grow with the days per month")
    eq(r[2:4], ("$720 / month", "$720 / month"), "OVW-025 costs per active minute x 60 x 24, or per active month")
    eq(r[4], "$1,080 / month", "OVW-025 daily upkeep times the days per month (30 x 12) plus the line's costs")


@test
def logistics_page():
    g = game()
    r = g.run("""
        local d = open()
        key(d, "MENU_PAGE_NEXT")                        -- E
        local bread, cake = lineRow(d, "bread"), lineRow(d, "cake")
        local a = {d.titleText.text, cell(d, bread, 1), cell(d, bread, 2), cell(d, cake, 1)}
        key(d, "MENU_EXTRA_2")                          -- C: hide inactive
        local hidden = lineRow(d, "cake")
        local saved = XML_FILES["/profile/modSettings/PalletDepot/settings.xml"]["palletDepotSettings#hideInactiveLines"]
        -- a building whose lines are all off is left out, one without lines says so
        bakery.productionsIdToObj.bread.status = S.INACTIVE
        local bare = newProductionPoint({name = "Bare", products = {}})
        bare.storage = newStorage({})
        local e = open()
        e:onClickPage4()
        local bakeryShown = findRow(e, function(r) return r.facility ~= nil and r.facility.title == "bakery" end)
        local b = findRow(e, function(r) return r.facility ~= nil and r.facility.title == "Bare" end)
        local nothing = newProductionPoint({name = "Lineless", products = {{fillType = 10}}})
        nothing.productions[1].outputs = {}
        nothing.productions[1].status = S.RUNNING
        PalletDepotAutoManager.personal.hideInactiveLines = false
        local f = open()
        f:onClickPage4()
        local l = lineRow(f, "milk")
        return a[1], a[2], a[3], a[4], hidden, saved, bakeryShown, cell(e, b, 1), cell(f, l, 2)
    """)
    eq(r[:4], ("Logistics", "Bread line", "950 / 1,000 L", "Cake line"), "OVW-030 one row per line with its stock")
    eq(r[4:6], (None, True), "OVW-030 C hides lines that are off and is saved for the player")
    eq(r[6:8], (None, "No active productions"), "OVW-030 a building with every line hidden is left out; one without lines says so")
    eq(r[8], "-", "OVW-030 a line without a product shows '-' for the stock")


@test
def supply():
    g = game()
    r = g.run("""
        local pp = newProductionPoint({name = "Supply", capacity = 100000, products = {
            {fillType = 6, id = "a", inputs = {{type = 5, amount = 10}}, outputs = {{type = 6, amount = 1}}},
            {fillType = 9, id = "b", inputs = {{type = 5, amount = 10}, {type = 7, amount = 1}}, outputs = {{type = 9, amount = 1}}},
            {fillType = 8, id = "c", inputs = {}, outputs = {{type = 8, amount = 1}}},
            {fillType = 10, id = "d", status = S.INACTIVE, inputs = {{type = 5, amount = 10}}, outputs = {{type = 10, amount = 1}}}},
            levels = {[5] = 100, [7] = 100000}})
        for _, p in ipairs(pp.productions) do p.cyclesPerHour = 1 end
        local function supply(flour, sugar, perMinute, perMonth)
            pp.storage.fillLevels[5] = flour
            pp.storage.fillLevels[7] = sugar or 100000
            local d = open()
            d:onClickPage4()
            local i = findRow(d, function(r) return r.production ~= nil and r.production.id == "b" end)
            local t, c = cell(d, i, 3)
            local n = cell(d, findRow(d, function(r) return r.production ~= nil and r.production.id == "c" end), 3)
            local off = cell(d, findRow(d, function(r) return r.production ~= nil and r.production.id == "d" end), 3)
            return t, c[1], c[2], n, off
        end
        -- 3 days per month: two lines of 10 L at 1 cycle per hour use 20 L per hour at one day per month, 20 / 3 per in-game hour
        local a = {supply(20)}            -- 3 h
        local b = {supply(120)}           -- 18 h
        local c = {supply(1600)}          -- 240 h = 10.0 d
        local m = {supply(16000)}         -- 2400 h = 100 d = 33.3 months of 3 days
        g_currentMission.missionInfo.plannedDaysPerPeriod = 1
        local one = {supply(20)}          -- one day per month: 20 L per hour, 1 h
        g_currentMission.missionInfo.plannedDaysPerPeriod = 3
        pp.productions[2].cyclesPerHour = nil
        pp.productions[2].cyclesPerMinute = 1 / 60
        local pm = {supply(20)}
        pp.productions[2].cyclesPerMinute = nil
        pp.productions[2].cyclesPerMonth = 24
        local pmo = {supply(20)}
        return a[1], a[2], a[3], a[4], a[5], b[1], b[3], c[1], m[1], pm[1], one[1], pmo[1]
    """)
    eq(r[:3], ("3.0 h", 0.95, 0.32), "OVW-031 hours under 12 in red, counted at the use of all running lines per in-game hour")
    eq(r[3:5], ("N/A", "-"), "OVW-031 'N/A' for a line that uses nothing, '-' for one that is not running")
    eq(r[5:7], ("18.0 h", 0.6), "OVW-031 under 24 hours orange")
    eq(r[7], "10.0 d", "OVW-031 days under 30 days")
    eq(r[8], "33.3 mo", "OVW-031 months of the game's days per month")
    eq(r[9], "3.0 h", "OVW-031 cycles per minute count too, divided by the days per month")
    eq(r[10], "1.0 h", "OVW-031 at one day per month the game's cycles per hour are per in-game hour")
    eq(r[11], "3.0 h", "OVW-031 cycles per month count too: per month / 24, divided by the days per month")


@test
def output_cells_and_cycle():
    g = game()
    r = g.run("""
        local d = open()
        d:onClickPage4()
        local function out() return cell(d, lineRow(d, "cheese"), 4) end
        local seq = {}
        local colors = {}
        for i = 1, 5 do
            local t, c = out()
            seq[i] = t
            colors[i] = c[3]
            selectRow(d, lineRow(d, "cheese"))
            key(d, "MENU_ACCEPT")
        end
        local events = #MODE_EVENTS
        -- the bakery has no pickup lanes: Storing -> Distributing
        selectRow(d, lineRow(d, "bread"))
        local before = cell(d, lineRow(d, "bread"), 4)
        key(d, "MENU_ACCEPT")
        local after = cell(d, lineRow(d, "bread"), 4)
        ProductionPoint.OUTPUT_MODE.STORE = 7
        hub.modes[9] = 7
        local e = open()
        e:onClickPage4()
        local psc = cell(e, lineRow(e, "egg"), 4)
        return seq[1], seq[2], seq[3], seq[4], seq[5], colors[2], colors[3], colors[4], events, MODE_EVENTS[1].noEvent,
            before, after, psc
    """)
    eq(r[:5], ("Storing", "Spawning", "Distributing", "Selling", "Storing"),
       "OVW-033 OVW-032 Enter: Storing, Spawning, Distributing, Selling, back to Storing")
    eq(r[5:8], (0.15, 1, 0.4), "OVW-032 Spawning orange, Distributing blue, Selling green")
    eq(r[8:10], (3, False), "OVW-033 the game's mode changed through its event only when it differs")
    eq(r[10:12], ("Storing", "Distributing"), "OVW-032 OVW-033 without pickup lanes: Storing, then straight to Distributing")
    eq(r[12], "Storing", "OVW-032 Production Storage Control's own Storing")


@test
def no_output_line():
    g = game()
    r = g.run("""
        local pp = newProductionPoint({name = "Odd", products = {{fillType = 10}}})
        pp.productions[1].outputs = {}
        local d = open()
        d:onClickPage4()
        d.rowIndex = lineRow(d, "milk")
        d:onClickChangeOutput()
        return INFO_DIALOGS[1]
    """)
    eq(r, "This production has no output.", "OVW-033 a line without a product says so")


@test
def destination():
    g = game()
    r = g.run("""
        local bakery2 = newProductionPoint({name = "Cakes", products = {{fillType = 9, id = "cakes", inputs = {{type = 8, amount = 1}}, outputs = {{type = 9, amount = 1}}}}})
        bakery2.activeProductions = {bakery2.productions[1]}
        g_currentMission.productionChainManager.farmIds[1] = {inputTypeToProductionPoints = {[8] = {hub, bakery2}}}
        hub.modes[8] = M.AUTO_DELIVER
        hub.modes[5] = M.AUTO_DELIVER
        local d = open()
        d:onClickPage4()
        local dest, destColor = cell(d, lineRow(d, "cheese"), 5)
        local notSet, notSetColor = cell(d, findRow(d, function(r) return r.production ~= nil and r.production.id == "flour" end) or 1, 5)
        local full, fullColor = cell(d, lineRow(d, "bread"), 5)
        local plain = cell(d, lineRow(d, "cake"), 5)
        bakery.storage.fillLevels[6] = 850               -- 85 %
        local e = open()
        e:onClickPage4()
        local below = cell(e, lineRow(e, "bread"), 5)
        return dest, notSet, notSetColor[2], full, fullColor[1], plain, below
    """)
    eq(r[0], "Cakes", "OVW-034 a distributed product: the first other building with an active line using it")
    eq(r[1:3], ("Not set", 0.6), "OVW-034 else 'Not set' in orange")
    eq(r[3:5], ("Full", 0.95), "OVW-034 above 90 % of the capacity 'Full' in red")
    eq(r[5:], ("-", "-"), "OVW-034 otherwise '-' (also at 85 %)")


@test
def activate_and_schedule():
    g = game()
    r = g.run("""
        local d = open()
        d:onClickPage2()
        selectRow(d, lineRow(d, "cake"))
        local text = d.activateButton.text
        key(d, "MENU_CANCEL")                            -- Backspace: on
        local e = STATE_EVENTS[1]
        local on = bakery.productionsIdToObj.cake.status
        d:onClickPage4()
        selectRow(d, lineRow(d, "bread"))
        key(d, "MENU_EXTRA_1")                           -- X: schedule
        local sched = OPEN_DIALOG
        sched:onClickAllMonths()
        sched:onClickSave()
        return text, e.id, e.state, on, sched.titleText.text, sched.subtitleText.text, PalletDepotSchedules.get(bakery, "bread") ~= nil,
            d.table.rows[lineRow(d, "bread")]:getAttribute("status").text
    """)
    eq(r[:4], ("Activate", "cake", True, 1), "OVW-035 Backspace switches the selected line on through the game's event")
    eq(r[4:7], ("Bread line", "bakery", True), "OVW-036 X opens the schedule window for the selected line")
    eq(r[7], "Active [S]", "OVW-064 the window reads everything again after the schedule is saved")


@test
def settings_page():
    g = game()
    r = g.run("""
        local d = open()
        selectRow(d, findRow(d, function(r) return r.facility ~= nil and r.facility.productionPoint == hub end))
        key(d, "MENU_ACCEPT")                           -- Enter: settings for the hub
        local rows = {}
        for i, row in ipairs(d.rows) do rows[i] = row.setting and row.setting.key or ("[" .. row.name .. "]") end
        local values = {}
        for i = 1, #d.rows do values[i] = cell(d, i, 1) or "" end
        local first = d.rowIndex
        local _, onColor = cell(d, settingRow(d, "hideInactiveSites"), 1)
        local desc = cell(d, settingRow(d, "autoManage"), 2)
        key(d, "MENU_CANCEL")                           -- back
        local backRow = d.rows[d.rowIndex].facility.productionPoint == hub
        -- a building without pickup lanes: no production or hub rows
        selectRow(d, findRow(d, function(r) return r.facility ~= nil and r.facility.productionPoint == bakery end))
        key(d, "MENU_ACCEPT")
        local plain = {}
        for i, row in ipairs(d.rows) do plain[i] = row.setting and row.setting.key or "[]" end
        return table.concat(rows, "|"), table.concat(values, "|"), first, d.titleText.text, backRow, table.concat(plain, " "), onColor[1], desc
    """)
    eq(r[0], "[Your farm (saved with the savegame, for all players of the farm)]|autoManage|notifyControl|notifyLowInputs|"
       "notifyHighOutputs|lowThreshold|highThreshold|[This production: North Hub (saved with the savegame)]|pallet|"
       "[This hub: North Hub (saved with the savegame)]|capacity|[Only for you]|hideInactiveSites", "OVW-040 the rows")
    eq(r[1], "|Off|Off|Off|Off|20 %|80 %||Game / mod pallets||1,000,000 L||Off", "OVW-041 the values")
    eq(r[2], 2, "OVW-040 opens on the first setting")
    eq(r[3], "Settings", "OVW-040 the Settings page")
    eq(r[4], True, "OVW-042 Backspace goes back onto the building")
    eq(r[5], "[] autoManage notifyControl notifyLowInputs notifyHighOutputs lowThreshold highThreshold [] hideInactiveSites",
       "OVW-040 pallets only with pickup lanes, capacity only for a hub")
    eq(r[6], 0.6, "OVW-041 'Off' dimmed")
    eq(r[7], "Pauses productions that are stuck (no inputs or output full) and restarts them when they can run",
       "OVW-040 what it does")


@test
def settings_changes():
    g = game()
    r = g.run("""
        local d = open()
        selectRow(d, findRow(d, function(r) return r.facility ~= nil and r.facility.productionPoint == hub end))
        key(d, "MENU_ACCEPT")
        local function change(k, times)
            for _ = 1, times or 1 do
                selectRow(d, settingRow(d, k))
                key(d, "MENU_ACCEPT")
            end
            return cell(d, settingRow(d, k), 1)
        end
        local auto = change("autoManage")
        local _, autoColor = cell(d, settingRow(d, "autoManage"), 1)
        local low = change("lowThreshold", 3)            -- 20 -> 25 -> 30 -> 10
        local pallet = change("pallet")
        local pallet2 = change("pallet", 3)              -- 1,000 -> 2,500 -> 5,000 -> game
        local cap = change("capacity")                   -- 1,000,000 -> 100,000
        local personal = change("hideInactiveSites")
        return auto, autoColor[2], PalletDepotAutoManager.getSettings(1).autoManage, low, PalletDepotAutoManager.getSettings(1).lowThreshold,
            pallet, pallet2, PalletDepotPallets.get(hub), cap, PalletDepotOptions.get(hub).capacity, personal,
            XML_FILES["/profile/modSettings/PalletDepot/settings.xml"]["palletDepotSettings#hideInactiveSites"], #SERVER.broadcasts
    """)
    eq(r[:3], ("On", 0.82, True), "OVW-041 Enter flips a switch, 'On' in green, through the farm settings change")
    eq(r[3:5], ("10 %", 10), "OVW-041 choices go round")
    eq(r[5:8], ("Own pallets 1,000 L", "Game / mod pallets", 0), "OVW-041 the pallet setting goes round")
    eq(r[8:10], ("100,000 L", 100000), "OVW-041 the capacity")
    eq(r[10:12], ("On", True), "OVW-041 the personal setting is saved at once")
    eq(r[12], 9, "OVW-041 the farm, pallet and capacity changes go through their own changes (sent to every player)")


@test
def auto_spawn_column():
    g = game()
    r = g.run("""
        local d = open()
        local mainTick = d.table.rows[1]:getAttribute("tick").visible
        local mainButton = d.autoSpawnButton.visible
        d:onClickPage4()
        local cheese, bread = lineRow(d, "cheese"), lineRow(d, "bread")
        local t = d.table.rows[cheese]:getAttribute("tick")
        local button = d.table.rows[cheese]:getAttribute("tickButton")
        local a = {t.visible, t.image, d.table.rows[bread]:getAttribute("tick").visible, d.autoSpawnButton.visible, d.autoSpawnIcon.image}
        d:onClickTick(button)
        local ticked = {PalletDepotAutoSpawn.isTicked(hub, 8), d.table.rows[cheese]:getAttribute("tick").image}
        d:onClickAutoSpawn()
        local on = {PalletDepotAutoSpawn.isOn(1), d.autoSpawnIcon.image}
        d:onClickPage1()
        d:onClickAutoSpawn()
        return mainTick, mainButton, a[1], a[2], a[3], a[4], a[5], ticked[1], ticked[2], on[1], on[2], PalletDepotAutoSpawn.isOn(1),
            d.autoSpawnButton.visible
    """)
    eq(r[:2], (False, False), "OVW-050 neither shows on other pages")
    eq(r[2:5], (True, "/mods/FS25_PalletDepot/textures/ui_tickOff.dds", False), "OVW-050 a tick box on hub lines only")
    eq(r[5:7], (True, "/mods/FS25_PalletDepot/textures/ui_powerOff.dds"), "OVW-050 the AUTO SPAWN button with its power icon")
    eq(r[7:9], (True, "/mods/FS25_PalletDepot/textures/ui_tickOn.dds"), "OVW-050 the mouse ticks a product")
    eq(r[9:11], (True, "/mods/FS25_PalletDepot/textures/ui_powerOn.dds"), "OVW-050 the button switches the farm's AUTO SPAWN")
    eq(r[11:], (True, False), "OVW-050 the button does nothing on other pages")


@test
def keys_per_page():
    g = game()
    r = g.run("""
        local d = open()
        local log = {}
        for _, h in ipairs({"onClickToggleInputs", "onClickSchedule", "onClickRecipes", "onClickHideInactive", "onClickFinances",
            "onClickSpawnGoods", "onClickLogistics", "onClickSettings", "onClickChangeOutput", "onClickChangeSetting",
            "onClickActivate", "onClickSettingsBack", "onClickExport"}) do
            d[h] = function() table.insert(log, h) end
        end
        local function press(page, action, row)
            log = {}
            d:openPage(page)
            if row == "hub" then row = findRow(d, function(r) return r.facility ~= nil and r.facility.productionPoint == hub end) end
            if row then selectRow(d, row) end
            d:updateButtons()
            key(d, action)
            return log[1] or "-"
        end
        local P = PalletDepotOverview.PAGE
        local hubRow = findRow(d, function(r) return r.facility ~= nil and r.facility.productionPoint == hub end)
        local out = {}
        for _, case in ipairs({
            {P.MAIN, "MENU_EXTRA_1"}, {P.MAIN, "MENU_EXTRA_2"}, {P.MAIN, "MENU_PAGE_PREV"}, {P.MAIN, "MENU_PAGE_NEXT"},
            {P.MAIN, "MENU_ACCEPT"}, {P.MAIN, "MENU_CANCEL", hubRow}, {P.MAIN, "MENU_ACTIVATE"},
            {P.RECIPES, "MENU_EXTRA_1"}, {P.RECIPES, "MENU_EXTRA_2"}, {P.RECIPES, "MENU_PAGE_PREV"}, {P.RECIPES, "MENU_CANCEL", 1},
            {P.FINANCES, "MENU_PAGE_PREV"}, {P.FINANCES, "MENU_PAGE_NEXT"}, {P.FINANCES, "MENU_CANCEL", hubRow}, {P.FINANCES, "MENU_EXTRA_2"},
            {P.LOGISTICS, "MENU_EXTRA_1", 1}, {P.LOGISTICS, "MENU_EXTRA_2"}, {P.LOGISTICS, "MENU_PAGE_PREV", "hub"}, {P.LOGISTICS, "MENU_PAGE_NEXT"},
            {P.LOGISTICS, "MENU_ACCEPT", 1}, {P.LOGISTICS, "MENU_CANCEL", 1}, {P.LOGISTICS, "MENU_ACTIVATE"}}) do
            out[#out + 1] = press(case[1], case[2], case[3])
        end
        local e = open()
        e:openPage(P.SETTINGS)
        selectRow(e, 2)
        for _, h in ipairs({"onClickChangeSetting", "onClickSettingsBack", "onClickExport", "onClickLogistics", "onClickRecipes",
            "onClickToggleInputs", "onClickFinances"}) do
            e[h] = function() table.insert(log, h) end
        end
        log = {}
        for _, action in ipairs({"MENU_ACCEPT", "MENU_ACTIVATE", "MENU_PAGE_NEXT", "MENU_PAGE_PREV", "MENU_EXTRA_1", "MENU_EXTRA_2", "MENU_CANCEL"}) do
            key(e, action)
        end
        out[#out + 1] = table.concat(log, ",")
        return table.concat(out, " "), d:onClickOk(), d.closed
    """)
    eq(r[0], "onClickToggleInputs onClickRecipes onClickFinances onClickLogistics onClickSettings onClickSpawnGoods "
       "onClickExport - onClickRecipes onClickFinances onClickActivate onClickFinances onClickLogistics onClickSpawnGoods - "
       "onClickSchedule onClickHideInactive onClickSpawnGoods onClickLogistics onClickChangeOutput onClickActivate onClickExport "
       "onClickChangeSetting,onClickSettingsBack", "OVW-060 the keys per page; Settings: Enter change, Backspace back, no export")
    eq(r[1], False, "OVW-060 Enter never closes the window")
    g = game()
    eq(g.run("local d = open() d:onClickBack() return d.closed"), True, "OVW-060 Esc closes")


@test
def key_needs_visible_button():
    g = game()
    r = g.run("""
        local d = open()
        local called = 0
        d.onClickSpawnGoods = function() called = called + 1 end
        selectRow(d, findRow(d, function(r) return r.facility ~= nil and r.facility.productionPoint == bakery end))
        local visible = d.spawnButton.visible
        key(d, "MENU_CANCEL")                           -- the bakery has no pickup lanes
        return visible, called
    """)
    eq(r, (False, 0), "OVW-060 a key only works while its button shows")


@test
def button_texts():
    g = game()
    r = g.run("""
        local d = open()
        local a = {d.toggleButton.text, d.recipeButton.text, d.financesButton.text, d.logisticsButton.text}
        key(d, "MENU_EXTRA_1")
        key(d, "MENU_EXTRA_2")
        local b = {d.recipeButton.text}
        key(d, "MENU_EXTRA_2")
        local toggled = d.toggleButton.text
        key(d, "MENU_PAGE_PREV")
        local c = d.financesButton.text
        key(d, "MENU_PAGE_NEXT")
        local logistics = {d.logisticsButton.text, d.inactiveButton.text}
        key(d, "MENU_EXTRA_2")
        local shown = d.inactiveButton.text
        selectRow(d, lineRow(d, "bread"))
        local deactivate = d.activateButton.text
        return a[1], a[2], a[3], a[4], b[1], toggled, c, logistics[1], logistics[2], shown, deactivate
    """)
    eq(r[:4], ("Show outputs", "Show recipes", "Show finances", "Show logistics"), "OVW-061 the buttons on the Productions page")
    eq(r[4:7], ("Show fill types", "Show inputs", "Hide finances"), "OVW-061 they read what they do next")
    eq(r[7:10], ("Hide logistics", "Hide inactive", "Show inactive"), "OVW-061 on the Logistics page")
    eq(r[10], "Deactivate", "OVW-061 Deactivate for a line that is on")


@test
def spawn_goods_offer():
    g = game()
    r = g.run("""
        local d = open()
        d:onClickPage4()
        selectRow(d, lineRow(d, "egg"))
        local visible = d.spawnButton.visible
        key(d, "MENU_PAGE_PREV")                        -- Q on the Logistics page
        local dialog = OPEN_DIALOG
        local chosen = dialog:getProduct().title
        dialog:onClickSpawn()
        local back = OPEN_DIALOG
        local e = open()
        -- a selected building of another farm (with lanes and storage), a hub without storage
        e.rows = {{facility = {productionPoint = theirs}}, {facility = {productionPoint = noStorage}}, {facility = {productionPoint = hub}}}
        local offers = {}
        for i = 1, 3 do e.rowIndex = i offers[i] = e:getSpawnProductionPoint() ~= nil end
        return visible, dialog.guiFile, chosen, #hub.palletSpawner.queue, offers[1], offers[2], offers[3]
    """)
    eq(r[:3], (True, "/mods/FS25_PalletDepot/gui/PalletDepotSpawn.xml", "Eggs"),
       "OVW-062 Spawn goods opens the window with the selected line's product")
    eq(r[3], 1, "OVW-062 spawning from it")
    eq(r[4:], (False, False, True), "OVW-062 only for the player's farm, with pickup lanes and a storage")


@test
def permission_needed():
    g = game()
    r = g.run("""
        PERMISSION = false
        local d = open()
        d:onClickPage4()
        selectRow(d, lineRow(d, "cheese"))
        key(d, "MENU_ACCEPT")                       -- change output
        key(d, "MENU_CANCEL")                       -- on / off
        key(d, "MENU_EXTRA_1")                      -- schedule
        local schedule = OPEN_DIALOG == d
        d:onClickTick(d.table.rows[lineRow(d, "cheese")]:getAttribute("tickButton"))
        d:onClickAutoSpawn()
        d:onClickPage1()
        selectRow(d, findRow(d, function(r) return r.facility ~= nil and r.facility.productionPoint == hub end))
        key(d, "MENU_ACCEPT")
        for _, k in ipairs({"autoManage", "pallet", "capacity"}) do
            selectRow(d, settingRow(d, k))
            key(d, "MENU_ACCEPT")
        end
        selectRow(d, settingRow(d, "hideInactiveSites"))
        key(d, "MENU_ACCEPT")
        return #INFO_DIALOGS, INFO_DIALOGS[1], #MODE_EVENTS, #STATE_EVENTS, schedule, PalletDepotAutoSpawn.isTicked(hub, 8),
            PalletDepotAutoSpawn.isOn(1), #SERVER.broadcasts, PalletDepotAutoManager.personal.hideInactiveSites
    """)
    eq(r[:2], (8, "You are not allowed to manage productions on this farm."), "OVW-063 every change says so")
    eq(r[2:8], (0, 0, True, False, False, 0), "OVW-063 and changes nothing")
    eq(r[8], True, "OVW-063 the personal setting needs no right")


@test
def selection_kept():
    g = game()
    r = g.run("""
        local d = open()
        d:onClickPage4()
        selectRow(d, lineRow(d, "egg"))
        newProductionPoint({name = "Aardvark Mill", products = {{fillType = 10}}})
        key(d, "MENU_ACCEPT")                           -- change output: rebuilt with a new building on top
        local row = d.rows[d.rowIndex]
        return row.production.id, d.table.selectedIndex == d.rowIndex
    """)
    eq(r, ("egg", True), "OVW-064 after a change the selection stays on the same line")


@test
def csv_export():
    g = game()
    r = g.run("""
        bakery.name = 'The "Best" Bakery'
        g_currentMission.environment.currentYear, g_currentMission.environment.currentPeriod, g_currentMission.environment.currentDayInPeriod = 3, 11, 2
        local d = open()
        key(d, "MENU_ACTIVATE")
        local name = "/profile/modSettings/PalletDepot/productions_Y03_P11_D02.csv"
        return WRITTEN[name], INFO_DIALOGS[1], FOLDERS["/profile/modSettings/PalletDepot/"]
    """)
    text, info, folder = r
    check(text is not None, "OVW-070 the file is written under modSettings/PalletDepot with year, period and day")
    lines = text.split(chr(10))
    eq(ord(lines[0][0]), 0xFEFF, "OVW-070 UTF-8 with a byte order mark")
    eq(lines[-1], "", "OVW-070 the file ends with a line break")
    header = lines[0][1:]
    eq(header, '"Production","Lines running","Type","Fill type","Amount (L)","Capacity (L)","Fill %","Stock value ($)",'
       '"Costs per month ($)","Net ($)"', "OVW-070 the header row")
    check('"The ""Best"" Bakery","1/2","Input","Flour","500","1000","50.00","","",""' in lines,
          "OVW-070 an input row, quotes doubled: %s" % lines[1:4])
    check('"North Hub","3/3","Output","Cheese","100","1000000","0.01","","",""' in lines, "OVW-070 a hub's stocked output")
    check(not any('"North Hub","3/3","Output","Flour"' in l for l in lines), "OVW-070 a hub's empty products left out")
    check('"The ""Best"" Bakery","1/2","Finances","","","","","1900","138","1762"' in lines, "OVW-070 the Finances row")
    eq(info, "Exported to:\n/profile/modSettings/PalletDepot/productions_Y03_P11_D02.csv", "OVW-070 the window says where")
    eq(folder, True, "OVW-070 the folder is created")


@test
def csv_nothing_or_failed():
    g = game()
    r = g.run("""
        g_currentMission.farmId = 3
        local d = open()
        d:onClickExport()
        g_currentMission.farmId = 1
        IO_FAIL = true
        local e = open()
        e:onClickExport()
        return INFO_DIALOGS[1], INFO_DIALOGS[2]
    """)
    eq(r, ("No production data to export.", "Export failed."), "OVW-071 nothing to export / the file cannot be written")
