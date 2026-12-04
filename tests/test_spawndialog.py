"""docs/specs/spawndialog.md: the Spawn goods window (PalletDepotSpawnDialog)."""
from harness import Game, close, eq, test

SETUP = """
    addFillType(5, "CARROTBAG", "Carrot bags", "/data/carrotPallet.xml")
    addFillType(6, "CHEESE", "Cheese", nil)
    addFillType(7, "FLOUR", "Flour", "/data/flourPallet.xml")
    hub = newProductionPoint({hub = true, name = "North Hub", products = {{fillType = 5}, {fillType = 6}, {fillType = 7}},
        levels = {[5] = 12345, [6] = 400, [7] = 5000}})
    done = 0
    function open(ft, pp)
        PalletDepotSpawnDialog.show(pp or hub, ft, function() done = done + 1 end)
        return OPEN_DIALOG
    end
    function key(d, action, value) return d:inputEvent(InputAction[action], value or 1, false) end
    function select(d, row) d:onListSelectionChanged(d.rowList, 1, row) end
    function row(d, i) return d.rowList.rows[i] end
    function text(d, i, name) return row(d, i):getAttribute(name).text end
"""


def game(pre=None):
    g = Game(pre)
    g.run(SETUP)
    return g


@test
def five_lines():
    g = game()
    r = g.run("""
        local d = open()
        local empty = newProductionPoint({hub = true, name = "Empty Hub", products = {{fillType = 5}}, levels = {[5] = 0.5}})
        local e = open(nil, empty)
        key(e, "MENU_ACTIVATE")
        return #d.rowList.rows, d.titleText.text, d.subtitleText.text, d.titleIcon.image, #e.rowList.rows, e.subtitleText.text,
            e.summaryText.text, e.nextButton.visible, e.spawnButton.visible, e.allButton.visible, #empty.palletSpawner.queue,
            d.guiFile
    """)
    eq(r[:2], (5, "North Hub"), "DLG-001 five lines; the building's name as title")
    eq(r[2], "Up / down: choose a line. Left / right or Enter / Backspace: change it. X / C: 10 pallets less / more, E: all.",
       "DLG-001 the hint")
    eq(r[3], "/mods/FS25_PalletDepot/icon_palletDepot_clear.dds", "DLG-001 the mod icon")
    eq(r[4:7], (0, "Nothing in stock that can go on pallets", "Nothing in stock that can go on pallets"),
       "DLG-001 nothing to spawn: no lines and the message")
    eq(r[7:11], (False, False, False, 0), "DLG-001 DLG-030 no action buttons, Space does nothing")
    eq(r[11], "/mods/FS25_PalletDepot/gui/PalletDepotSpawn.xml", "DLG-001 the window's GUI file")


@test
def preselection():
    g = game()
    r = g.run("""
        local first = open()
        local chosen = open(7)
        g_currentMission.farmId = 2
        local own = open()
        local farms = {}
        for i, f in ipairs(own.farms) do farms[i] = f.farmId end
        return first:getProduct().title, chosen:getProduct().title, table.concat(farms, " "), own.farms[own.farmIndex].farmId
    """)
    eq(r[:2], ("Carrot bags", "Flour"), "DLG-002 the selected product, else the first")
    eq(r[2:], ("1 2", 2), "DLG-002 every farm but spectators, by id; the player's own")


@test
def remembered_choices():
    g = game()
    r = g.run("""
        local d = open(7)
        select(d, 2) key(d, "MENU_ACCEPT")            -- 2,500 L
        select(d, 4) key(d, "MENU_ACCEPT")            -- farm 2
        select(d, 3) key(d, "MENU_ACCEPT")            -- full pallets only
        select(d, 5) key(d, "MENU_ACCEPT")            -- 2 pallets
        key(d, "MENU_ACTIVATE")
        local again = open()
        local same = {again:getProduct().title, again:getPallet().size, again.count, again.farms[again.farmIndex].farmId, again.fullOnly}
        PalletDepotPallets.store(hub, 5000)
        local other = open(5)
        local otherHub = newProductionPoint({hub = true, name = "South", products = {{fillType = 7}}, levels = {[7] = 9000}})
        local fresh = open(nil, otherHub)
        return same[1], same[2], same[3], same[4], same[5], other:getPallet().size, other.count, other.farms[other.farmIndex].farmId,
            fresh:getPallet().size, fresh.fullOnly, fresh.farms[fresh.farmIndex].farmId
    """)
    eq(r[:5], ("Flour", 2500, 2, 2, True), "DLG-002 DLG-003 the last product, size, number, farm and full-only")
    eq(r[5:8], (5000, 1, 2), "DLG-003 another product: the building's pallet setting and 1 pallet, the last farm")
    eq(r[8:], (1000, True, 1), "DLG-003 another building: the first pallet; full-only kept while the game runs")


@test
def changing_lines():
    g = game()
    r = g.run("""
        local d = open(5)
        select(d, 2) key(d, "MENU_ACCEPT")                       -- 2,500 L
        select(d, 1) key(d, "MENU_ACCEPT")                       -- Cheese, keeps 2,500
        local p1 = {d:getProduct().title, d:getPallet().size}
        key(d, "MENU_CANCEL") key(d, "MENU_CANCEL")              -- back twice: Flour (wraps)
        local p2 = d:getProduct().title
        select(d, 2) key(d, "MENU_ACCEPT") key(d, "MENU_ACCEPT") -- 5000, then wraps to 1000
        local pallet = d:getPallet().size
        select(d, 3) key(d, "MENU_ACCEPT")
        local partial = {d.fullOnly, PalletDepotSpawnDialog.lastFullOnly, text(d, 3, "value")}
        key(d, "MENU_CANCEL")
        local partial2 = text(d, 3, "value")
        select(d, 4) key(d, "MENU_ACCEPT")
        local farm = d.farms[d.farmIndex].farmId
        key(d, "MENU_ACCEPT")
        local farmWrap = d.farms[d.farmIndex].farmId
        select(d, 5)
        local max = d:getMaxCount()
        key(d, "MENU_CANCEL")
        local wrapDown = d.count
        key(d, "MENU_ACCEPT")
        return p1[1], p1[2], p2, pallet, partial[1], partial[2], partial[3], partial2, farm, farmWrap, max, wrapDown, d.count
    """)
    eq(r[:2], ("Cheese", 2500), "DLG-010 the product goes round and keeps the pallet size")
    eq(r[2], "Flour", "DLG-010 backward wraps round")
    eq(r[3], 1000, "DLG-010 the pallet goes round the sizes")
    eq(r[4:8], (True, True, "No: full pallets only", "Yes: the last pallet takes the rest"),
       "DLG-010 partial pallet switches and is remembered")
    eq(r[8:10], (2, 1), "DLG-010 the farm goes round")
    eq(r[10:], (5, 5, 1), "DLG-010 the number wraps between 1 and the most possible")


@test
def tens_all_and_axis():
    g = game()
    r = g.run("""
        local d = open(5)                               -- 12,345 L on 1,000 L: 13 pallets
        key(d, "MENU_EXTRA_2")
        local plus = d.count
        key(d, "MENU_EXTRA_2")
        local capped = d.count
        key(d, "MENU_EXTRA_1") key(d, "MENU_EXTRA_1")
        local minus = d.count
        select(d, 1)
        key(d, "MENU_PAGE_NEXT")
        local all = {d.count, d.selected}
        select(d, 2)
        g_time = 1000
        key(d, "MENU_AXIS_LEFT_RIGHT", 1)
        local a1 = d:getPallet().size
        g_time = 1100
        key(d, "MENU_AXIS_LEFT_RIGHT", 1)
        local held = d:getPallet().size
        g_time = 1180
        key(d, "MENU_AXIS_LEFT_RIGHT", 1)
        local repeated = d:getPallet().size
        g_time = 2000
        key(d, "MENU_AXIS_LEFT_RIGHT", -1)
        return plus, capped, minus, all[1], all[2], a1, held, repeated, d:getPallet().size
    """)
    eq(r[:3], (11, 13, 1), "DLG-011 C adds 10, X takes 10 off, within 1 and the most possible")
    eq(r[3:5], (13, 5), "DLG-011 E chooses all and selects the number line")
    eq(r[5:], (2500, 2500, 5000, 2500), "DLG-011 left / right held down repeats every 180 ms")


@test
def number_kept_in_range():
    g = game()
    r = g.run("""
        local d = open(5)
        key(d, "MENU_PAGE_NEXT")                        -- 13
        select(d, 2) key(d, "MENU_ACCEPT")              -- 2,500 L: at most 5
        local afterPallet = d.count
        select(d, 3) key(d, "MENU_ACCEPT")              -- full only: 4
        local afterPartial = d.count
        select(d, 1) key(d, "MENU_ACCEPT")              -- cheese 400 L: no full pallet, still 1
        return afterPallet, afterPartial, d.count, d:getMaxCount()
    """)
    eq(r, (5, 4, 1, 0), "DLG-012 the number stays within 1 and the most possible")


@test
def what_it_shows():
    g = game()
    r = g.run("""
        local d = open(5)
        local a = {text(d, 1, "value"), text(d, 1, "detail"), text(d, 1, "caption"), text(d, 2, "value"), text(d, 2, "detail"),
            text(d, 3, "detail"), text(d, 4, "value"), text(d, 4, "detail"), text(d, 5, "value"), text(d, 5, "detail")}
        select(d, 3) key(d, "MENU_ACCEPT")
        local fullOnly = text(d, 3, "detail")
        select(d, 4) key(d, "MENU_ACCEPT")
        local otherFarm = text(d, 4, "detail")
        select(d, 1) key(d, "MENU_ACCEPT")
        local cheese = text(d, 5, "value")
        key(d, "MENU_ACCEPT")                           -- flour: 5,000 L divide evenly
        local even = text(d, 3, "detail")
        select(d, 2) key(d, "MENU_ACCEPT") key(d, "MENU_ACCEPT")    -- flour on 5,000 L pallets: one possible
        local onlyOne = text(d, 5, "value")
        return a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9], a[10], fullOnly, otherFarm, cheese, even, onlyOne,
            text(d, 2, "value")
    """)
    eq(r[:3], ("Carrot bags", "12,345 L in stock", "Product"), "DLG-020 the product line")
    eq(r[3:5], ("Pallet of 1,000 L", "1,000 L per pallet"), "DLG-020 the pallet line")
    eq(r[5], "Last pallet: 345 L", "DLG-020 the partial line with the rest")
    eq(r[6:8], ("Green Acres", "Your farm"), "DLG-020 the farm line")
    eq(r[8:10], ("1 of 13 pallets", "1,000 L"), "DLG-020 the number line")
    eq(r[10], "345 L stay in stock", "DLG-020 full only: the rest stays")
    eq(r[11], "", "DLG-020 another farm is not 'Your farm'")
    eq(r[12], "Not enough in stock for a full pallet", "DLG-020 no full pallet")
    eq(r[13], "", "DLG-020 no rest: no partial detail")
    eq(r[14:], ("1 of 1 pallet", "Pallet of 5,000 L"), "DLG-020 the number line when only one pallet is possible")


@test
def summary():
    g = game()
    r = g.run("""
        local d = open(5)
        local one = {d.summaryText.text, d.summaryInfo.text}
        key(d, "MENU_PAGE_NEXT")
        local all = {d.summaryText.text, d.summaryInfo.text}
        select(d, 3) key(d, "MENU_ACCEPT")
        select(d, 1) key(d, "MENU_ACCEPT")             -- cheese, full only
        return one[1], one[2], all[1], all[2], d.summaryText.text, d.summaryInfo.text
    """)
    eq(r[:2], ("1 pallet, 1,000 L of Carrot bags for Green Acres", "11,345 L stays in stock"), "DLG-021 one pallet")
    eq(r[2:4], ("13 pallets, 12,345 L of Carrot bags for Green Acres", "Everything in stock goes out"), "DLG-021 all")
    eq(r[4:], ("Not enough in stock for a full pallet", "400 L in stock"), "DLG-021 without a full pallet")


@test
def warnings():
    g = game()
    r = g.run("""
        SLOTS_FREE = 3
        local d = open(5)
        key(d, "MENU_EXTRA_2")                          -- 11 pallets
        local limit = {d.summaryWarning.text, d.summaryWarning.visible, d.summaryTextTop.visible, d.summaryText.visible,
            d.summaryTextTop.text}
        SLOTS_FREE = 1000
        hub.palletSpawner.spawnPlaces = {{startX = 0, startY = 0, startZ = 0, dirX = 1, dirY = 0, dirZ = 0, width = 6,
            rotX = 0, rotY = 0, rotZ = 0}}
        local pallet, truck = node(), node()
        g_currentMission.nodeToObject[pallet] = {isPallet = true}
        g_currentMission.nodeToObject[truck] = {isPallet = false}
        OVERLAP_HITS = {pallet, truck, pallet}
        local e = open(5)
        local lanes = e.summaryWarning.text
        local x = OVERLAPS[1].x
        OVERLAP_HITS = {pallet, truck, node()}
        g_currentMission.nodeToObject[OVERLAP_HITS[3]] = {isPallet = true}
        local twoOnLanes = open(5).summaryWarning.text
        OVERLAP_HITS = {}
        SLOTS_FREE = 1
        local g = open(5)
        key(g, "MENU_EXTRA_2")
        local limitOne = g.summaryWarning.text
        SLOTS_FREE = 1000
        local f = open(5)
        return limit[1], limit[2], limit[3], limit[4], limit[5], lanes, x, f.summaryWarning.visible, f.summaryText.visible,
            twoOnLanes, limitOne
    """)
    eq(r[:2], ("Pallet limit: only 3 more pallets can be spawned", True), "DLG-022 the pallet limit warning")
    eq(r[2:5], (True, False, "11 pallets, 11,000 L of Carrot bags for Green Acres"), "DLG-022 the summary moves up")
    eq(r[5:7], ("1 pallet is still standing at the pickup lanes", 3), "DLG-022 one pallet on the spawn places (trucks don't count)")
    eq(r[7:9], (False, True), "DLG-022 no warning: the summary in its place")
    eq(r[9], "2 pallets are still standing at the pickup lanes", "DLG-022 pallets on the spawn places")
    eq(r[10], "Pallet limit: only 1 more pallet can be spawned", "DLG-022 the pallet limit warning for one pallet")


@test
def segments():
    g = game()
    r = g.run("""
        local d = open(5)
        key(d, "MENU_PAGE_NEXT")                        -- all 13, the last part-filled
        local cnt = row(d, 5)
        local s1, s13, s14 = cnt:getAttribute("seg1"), cnt:getAttribute("seg13"), cnt:getAttribute("seg14")
        local bg = cnt:getAttribute("barBg")
        local gap = bg.size[1] * 0.008
        local width = (bg.size[1] - gap * 12) / 13
        local a = {s1.visible, s1.imageColor[1], s13.visible, s13.imageColor[1], s13.size[1] / width, s14.visible, bg.visible}
        select(d, 5) key(d, "MENU_CANCEL") key(d, "MENU_CANCEL")      -- 11 chosen
        local s12 = row(d, 5):getAttribute("seg12")
        local unchosen = s12.imageColor[1]
        hub.storage.fillLevels[6] = 30000
        local big = open(6)
        key(big, "MENU_EXTRA_2")                        -- 11 of 30
        local b = row(big, 5)
        local barBg, barFill = b:getAttribute("barBg"), b:getAttribute("barFill")
        -- the smallest share drawn
        hub.storage.fillLevels[7] = 5050
        local small = open(7)
        key(small, "MENU_PAGE_NEXT")
        local s6 = row(small, 5):getAttribute("seg6")
        local w6 = (s6 ~= nil) and s6.size[1] or nil
        local bg6 = row(small, 5):getAttribute("barBg")
        local width6 = (bg6.size[1] - bg6.size[1] * 0.008 * 5) / 6
        hub.storage.fillLevels[6] = 21000
        local just = row(open(6), 5)
        hub.storage.fillLevels[6] = 20000
        local twenty = row(open(6), 5)
        return a[1], a[2], a[3], a[4], a[5], a[6], a[7], unchosen, barBg.visible, barFill.visible, barFill.size[1] / barBg.size[1],
            b:getAttribute("seg1").visible, w6 / width6, just:getAttribute("barBg").visible, just:getAttribute("seg1").visible,
            twenty:getAttribute("barBg").visible, twenty:getAttribute("seg20").visible
    """)
    eq(r[:2], (True, 0.18), "DLG-023 chosen full pallets green")
    eq(r[2:4], (True, 0.42), "DLG-023 a chosen part-filled pallet light green")
    close(r[4], 0.345, "DLG-023 as wide as its share")
    eq(r[5:7], (False, False), "DLG-023 one block per possible pallet, no bar")
    eq(r[7], 0.25, "DLG-023 pallets not chosen are gray")
    eq(r[8:10], (True, True), "DLG-023 above 20 pallets a bar")
    close(r[10], 11 / 30, "DLG-023 the bar shows the chosen share")
    eq(r[11], False, "DLG-023 no blocks above 20")
    close(r[12], 0.12, "DLG-023 at least 12 %")
    eq(r[13:], (True, False, False, True), "DLG-023 21 pallets: the bar; 20 pallets: 20 blocks")


@test
def pallet_picture():
    g = game()
    r = g.run("""
        STORE_ITEMS = {{xmlFilename = "/data/carrotPallet.xml", imageFilename = "/store/store_carrotPallet.dds"},
            {xmlFilename = "/data/flourPallet.xml", imageFilename = "$data/store/store_empty.png"}}
        local d = open(5)
        local p = row(d, 2)
        local a = {p:getAttribute("icon").visible, p:getAttribute("icon").image, p:getAttribute("iconBase").visible, d.heroPalletImage.image}
        local f = open(7)
        local q = row(f, 2)
        local c = open(6)
        local r2 = row(c, 2)
        return a[1], a[2], a[3], a[4], q:getAttribute("icon").visible, q:getAttribute("iconBase").image, q:getAttribute("iconGoods").image,
            r2:getAttribute("iconGoods").image
    """)
    eq(r[:4], (True, "/store/store_carrotPallet.dds", False, "/store/store_carrotPallet.dds"),
       "DLG-024 the shop picture of the product's pallet")
    eq(r[4:7], (False, "/mods/FS25_PalletDepot/textures/ui_palletBase.dds", "/hud/FLOUR.dds"),
       "DLG-024 a blank store_empty picture: the product's icon on an empty pallet")
    eq(r[7], "/hud/CHEESE.dds", "DLG-024 a product without a pallet: its icon on an empty pallet")


@test
def farm_color():
    g = game()
    r = g.run("""
        local d = open(5)
        local f = row(d, 4)
        local single = {f:getAttribute("icon").imageColor[3], f:getAttribute("value").textColor[3], f:getAttribute("farmIcon").visible,
            f:getAttribute("icon").image}
        g_currentMission.missionDynamicInfo.isMultiplayer = true
        local m = open(5)
        local g2 = row(m, 4)
        return single[1], single[2], single[3], single[4], g2:getAttribute("farmIcon").visible, g2:getAttribute("farmIcon").slice,
            g2:getAttribute("value").textColor[1], g2:getAttribute("icon").visible
    """)
    eq(r[:4], (0.3, 0.3, False, "/mods/FS25_PalletDepot/textures/ui_farm.dds"), "DLG-025 single player color")
    eq(r[4:], (True, "gui.farmIcon_1", 0.9, False), "DLG-025 multiplayer: the farm's color and icon")


@test
def spawning():
    g = game()
    r = g.run("""
        local d = open(5)
        key(d, "MENU_EXTRA_2")
        key(d, "MENU_ACTIVATE")
        local m = PalletDepotSpawnDialog.memory[hub]
        local e = open(5)
        e:onClickBack()
        return #hub.palletSpawner.queue, d.closed, done, m.fillType, m.size, m.count, m.farmId, e.closed, d.nextButton.visible
    """)
    eq(r[:3], (11, True, 1), "DLG-030 Space sends the request, closes and refreshes the productions window")
    eq(r[3:7], (5, 1000, 11, 1), "DLG-030 product, size, number and farm remembered for the building")
    eq(r[7:], (True, True), "DLG-030 Esc closes; the buttons show while something can be spawned")


@test
def mouse_arrows():
    g = game()
    r = g.run("""
        local d = open(5)
        local list = d.rowList
        list.hitCell = row(d, 2)
        local used = list:mouseEvent(0.63, 0.52, true, false, Input.MOUSE_BUTTON_LEFT, false)
        local a = {used, d.selected, d:getPallet().size, list.listClicks}
        list.hitCell = row(d, 2)
        list:mouseEvent(0.10, 0.52, false, false, nil, false)            -- hover over <
        local hover = list.hitCell:getAttribute("arrowLeft").textColor
        local hoverColor = {hover[1], hover[2], hover[3]}
        list:mouseEvent(0.40, 0.52, false, false, nil, false)            -- away
        local back = list.hitCell:getAttribute("arrowLeft").textColor[2]
        list.hitCell = row(d, 2)
        list:mouseEvent(0.10, 0.52, true, false, Input.MOUSE_BUTTON_LEFT, false)
        local left = d:getPallet().size
        list:mouseEvent(0.40, 0.52, true, false, Input.MOUSE_BUTTON_LEFT, false)
        return a[1], a[2], a[3], a[4], hoverColor[1], hoverColor[2], back, left, list.listClicks
    """)
    eq(r[:4], (True, 2, 2500, None), "DLG-031 a click on > selects the line and changes it forward, before the list")
    eq(r[4:7], (0.42, 0.86, 1), "DLG-031 the arrow under the mouse lights up green, and goes back")
    eq(r[7], 1000, "DLG-031 a click on < changes it backward")
    eq(r[8], 3, "DLG-031 other mouse events go to the list")
