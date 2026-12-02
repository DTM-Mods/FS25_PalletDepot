"""docs/specs/racks.md and docs/specs/report.md: rack pallets that grow with the stock, the daily report."""
from harness import Game, check, eq, test

RACK_SETUP = """
    addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
    addFillType(6, "FLOUR", "Flour", "/data/flour.xml")
    function rackHub(levels, withStock)
        local pp = newProductionPoint({hub = true, products = {{fillType = 5}, {fillType = 6}}, levels = levels})
        local root = node({name = "palletDepot"})
        local building = node({name = "building", parent = root})
        UNITS = {}
        if withStock ~= false then
            local stock = node({name = "stock", parent = building})
            for i = 1, 84 do UNITS[i] = node({name = string.format("stock%02d", i), parent = stock}) end
        end
        pp.owningPlaceable.rootNode = root
        return pp
    end
    function shown()
        local n, contiguous = 0, true
        for i, unit in ipairs(UNITS) do
            if NODES[unit].visible then
                n = n + 1
                if i ~= n then contiguous = false end
            end
        end
        return n, contiguous
    end
"""


@test
def units_follow_the_stock():
    game = Game(RACK_SETUP)
    r = game.run("""
        local pp = rackHub({[5] = 3000, [6] = 1001})
        PalletDepotStock:loadMap()
        PalletDepotStock:update(16)               -- the first update reads at once
        local a, contiguous = shown()
        pp.storage.fillLevels[5] = 0
        pp.storage.fillLevels[6] = 0
        PalletDepotStock:update(4000)
        local stillA = shown()                    -- not yet 5 s
        PalletDepotStock:update(1000)
        local b = shown()
        pp.storage.fillLevels[5] = 1000000
        PalletDepotStock:update(5000)
        local c = shown()
        pp.storage.fillLevels[5] = 2000
        PalletDepotStock:update(5000)
        local d = shown()
        return a, contiguous, stillA, b, c, d
    """)
    eq(r[0], 3, "RACK-001 4,001 L show ceil(4001 / 2000) = 3 units")
    eq(r[1], True, "RACK-001 first units first")
    eq(r[2], 3, "RACK-002 nothing changes before 5 seconds")
    eq(r[3], 0, "RACK-001 empty hub shows no unit")
    eq(r[4], 84, "RACK-001 at most all 84 units")
    eq(r[5], 1, "RACK-001 2,000 L show exactly one unit")


@test
def visibility_only_set_on_change_and_not_on_server():
    game = Game(RACK_SETUP)
    r = game.run("""
        local pp = rackHub({[5] = 5000})
        local calls = 0
        local set = setVisibility
        setVisibility = function(...) calls = calls + 1 return set(...) end
        PalletDepotStock:loadMap()
        PalletDepotStock:update(16)
        local first = calls
        pp.storage.fillLevels[5] = 5500               -- still 3 units
        PalletDepotStock:update(5000)
        local same = calls
        becomeDedicatedServer()
        pp.storage.fillLevels[5] = 0
        PalletDepotStock:update(5000)
        local server = shown()
        return first, same, server
    """)
    eq(r[0], 84, "RACK-002 the first refresh sets every unit")
    eq(r[1], 84, "RACK-002 the same number of units sets nothing again")
    eq(r[2], 3, "RACK-002 a dedicated server (no client) does not update the racks")


@test
def hub_without_stock_node():
    game = Game(RACK_SETUP)
    r = game.run("""
        local pp = rackHub({[5] = 5000}, false)
        PalletDepotStock:loadMap()
        PalletDepotStock:update(16)
        PalletDepotStock:update(5000)
        local logged = logCount("Stock: no 'stock' node in /mods/FS25_PalletDepot/placeables/depot_food.xml")
        local known = PalletDepotStock.racks[pp] ~= nil
        -- sold: no longer on the map
        g_currentMission.productionChainManager.productionPoints = {}
        PalletDepotStock:update(5000)
        return logged, known, PalletDepotStock.racks[pp] == nil
    """)
    eq(r[0], 1, "RACK-003 logged once with the building's file")
    eq(r[1], True, "RACK-003 the hub is known")
    eq(r[2], True, "RACK-003 a sold hub is forgotten")


REPORT_SETUP = """
    addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
    addFillType(6, "FLOUR", "Flour", "/data/flour.xml")
    addFillType(7, "SUGAR", "Sugar", "/data/sugar.xml")
    addFillType(8, "EGG", "Eggs", "/data/egg.xml")
    hub = newProductionPoint({hub = true, name = "North Hub", products = {{fillType = 5}, {fillType = 6}, {fillType = 7}, {fillType = 8}},
        levels = {[5] = 1000, [6] = 1000, [7] = 1000, [8] = 1000}})
    hub.outputFillTypeIdsDirectSell[6] = true
    hub.outputFillTypeIdsAutoDeliver[7] = true
    otherFarm = newProductionPoint({hub = true, farm = 2, name = "Their Hub", products = {{fillType = 5}}, levels = {[5] = 0}})
    PalletDepotReport:loadMap()
    function poll() PalletDepotReport:update(5000) end
"""


@test
def counting_in_and_out():
    game = Game()
    game.run(REPORT_SETUP)
    r = game.run("""
        PalletDepotReport:update(4999)
        local early = PalletDepotReport.lastLevels[hub] == nil
        PalletDepotReport:update(1)                  -- first reading: levels only
        local baseline = PalletDepotReport.totals[hub] == nil
        hub.storage.fillLevels[5] = 1500             -- +500 in
        hub.storage.fillLevels[6] = 800              -- -200 sold
        hub.storage.fillLevels[7] = 900              -- -100 distributed
        hub.storage.fillLevels[8] = 700              -- -300 out as pallets
        otherFarm.storage.fillLevels[5] = 9000
        poll()
        hub.storage.fillLevels[5] = 1500.4           -- noise
        hub.storage.fillLevels[8] = 699.6
        poll()
        hub.storage.fillLevels[8] = 2700             -- +2000 eggs in
        poll()
        local t = PalletDepotReport.totals[hub]
        return early, baseline, t.inLiters, t.soldLiters, t.distributedLiters, t.outLiters, t.perFillTypeIn[5], t.perFillTypeIn[8],
            PalletDepotReport.totals[otherFarm] == nil
    """)
    eq(r[0], True, "RPT-001 nothing read before 5 seconds")
    eq(r[1], True, "RPT-001 the first reading only records the levels")
    check(abs(r[2] - 2500.4) < 1e-6, "RPT-002 in: 500 + 2,000.4 (got %r)" % r[2])
    eq(r[3], 200, "RPT-002 a decrease of a product set to selling counts as sold")
    eq(r[4], 100, "RPT-002 a decrease of a product set to distributing counts as distributed")
    eq(r[5], 300, "RPT-002 other decreases count as out as pallets; 0.4 L changes are ignored")
    eq(r[6], 500, "RPT-002 in per product")
    check(abs(r[7] - 2000.4) < 1e-6, "RPT-002 in per product (eggs)")
    eq(r[8], True, "RPT-001 only hubs of the player's farm")


@test
def morning_report():
    game = Game()
    game.run(REPORT_SETUP)
    r = game.run("""
        poll()
        hub.storage.fillLevels[5] = 1500
        hub.storage.fillLevels[8] = 3000
        poll()
        hub.storage.fillLevels[6] = 0            -- sold in the last seconds before 06:00
        g_currentMission.environment.currentHour = 7
        publish(MessageType.HOUR_CHANGED)
        local at7 = #NOTIFICATIONS
        g_currentMission.environment.currentHour = 6
        publish(MessageType.HOUR_CHANGED)
        local n = NOTIFICATIONS[1]
        local reset = next(PalletDepotReport.totals) == nil
        publish(MessageType.HOUR_CHANGED)        -- again: nothing new
        return at7, n.kind, n.text, reset, #NOTIFICATIONS, logCount("Report: North Hub:"),
            logCount("no depot activity since the last report")
    """)
    eq(r[0], 0, "RPT-011 nothing at another hour")
    eq(r[1], "INFO", "RPT-010 an info notification")
    eq(r[2], "North Hub: 2,500 L in, 0 L out as pallets, 0 L distributed, 1,000 L sold. Most delivered: Eggs (2,000 L).",
       "RPT-010 the report text, with the last seconds read and the product that came in most")
    eq(r[3], True, "RPT-011 the totals start again from zero")
    eq(r[4], 1, "RPT-011 no second report without activity")
    eq(r[5], 1, "RPT-010 the report goes to the log")
    eq(r[6], 1, "RPT-011 the log says when there was no activity")


@test
def no_report_without_client_or_activity():
    game = Game()
    game.run(REPORT_SETUP)
    r = game.run("""
        poll()
        hub.storage.fillLevels[5] = 1000.3       -- below 0.5 L
        poll()
        g_currentMission.environment.currentHour = 6
        publish(MessageType.HOUR_CHANGED)
        local quiet = #NOTIFICATIONS
        hub.storage.fillLevels[5] = 5000
        poll()
        becomeDedicatedServer()
        PalletDepotReport:update(5000)
        publish(MessageType.HOUR_CHANGED)
        return quiet, #NOTIFICATIONS
    """)
    eq(r, (0, 0), "RPT-010 no report without more than 0.5 L of activity, and none without a client")
