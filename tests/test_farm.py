"""docs/specs/farm.md: farm settings, auto-management, alerts, personal settings, ModMux (PalletDepotAutoManager)."""
from harness import Game, eq, test

SETUP = """
    addFillType(5, "FLOUR", "Flour", "/data/flour.xml")
    addFillType(6, "BREAD", "Bread", "/data/bread.xml")
    addFillType(7, "SUGAR", "Sugar", "/data/sugar.xml")
    S = ProductionPoint.PROD_STATUS
    function bakery(levels, farm)
        local pp = newProductionPoint({name = "Bakery", farm = farm or 1, capacity = 1000, products = {
            {fillType = 6, id = "bread", name = "Bread line", inputs = {{type = 5, amount = 10}, {type = 7, amount = 5}},
             outputs = {{type = 6, amount = 10}}}}, levels = levels or {[5] = 500, [6] = 100, [7] = 500}})
        return pp, pp.productionsIdToObj.bread
    end
    function settings(t)
        local s = PalletDepotAutoManager.defaultSettings()
        for k, v in pairs(t) do s[k] = v end
        PalletDepotAutoManager.settings[1] = s
        return s
    end
    function alerts()
        local out = {}
        for _, b in ipairs(SERVER.broadcasts) do
            if b.event.kind ~= nil then out[#out + 1] = b.event end
        end
        return out
    end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def defaults_and_choices():
    g = game()
    r = g.run("""
        local d = PalletDepotAutoManager.getSettings(5)
        return d.autoManage, d.notifyControl, d.notifyLowInputs, d.notifyHighOutputs, d.lowThreshold, d.highThreshold, d.autoSpawn,
            table.concat(PalletDepotAutoManager.LOW_CHOICES, " "), table.concat(PalletDepotAutoManager.HIGH_CHOICES, " ")
    """)
    eq(r[:7], (False, False, False, False, 20, 80, False), "FARM-001 the defaults")
    eq(r[7:], ("10 15 20 25 30", "70 75 80 85 90"), "FARM-001 the threshold choices")


@test
def checked_every_30_seconds_not_hubs():
    g = game()
    r = g.run("""
        local pp, line = bakery({[5] = 0, [6] = 100, [7] = 500})      -- no flour: stays paused once paused
        line.status = S.MISSING_INPUTS
        local hub = newProductionPoint({hub = true, products = {{fillType = 5, status = S.MISSING_INPUTS}}})
        settings({autoManage = true})
        PalletDepotAutoManager:update(29999)
        local early = #pp.stateCalls
        PalletDepotAutoManager:update(1)
        local other = bakery(nil, 2)
        other.productionsIdToObj.bread.status = S.MISSING_INPUTS
        PalletDepotAutoManager:update(30000)
        becomeClient()
        local p2, l2 = bakery()
        l2.status = S.MISSING_INPUTS
        PalletDepotAutoManager:update(30000)
        return early, #pp.stateCalls, #hub.stateCalls, #other.stateCalls, #p2.stateCalls
    """)
    eq(r[:2], (0, 1), "FARM-010 checked every 30 seconds on the server")
    eq(r[2], 0, "FARM-010 hubs are never checked")
    eq(r[3], 0, "FARM-010 a farm without settings switched on is not checked")
    eq(r[4], 0, "FARM-010 clients check nothing")


@test
def stuck_lines_paused():
    g = game()
    r = g.run("""
        local pp, line = bakery({[5] = 500, [6] = 900, [7] = 500})    -- bread at 90 %: stays paused once paused
        line.status = S.NO_OUTPUT_SPACE
        settings({autoManage = true, notifyControl = true})
        PalletDepotAutoManager.check()
        local e = STATE_EVENTS[1]
        local a = alerts()[1]
        local s2, l2 = bakery()
        l2.status = S.MISSING_INPUTS
        PalletDepotAutoManager.check()
        local a2 = alerts()[2]
        local off = bakery()
        off.productionsIdToObj.bread.status = S.MISSING_INPUTS
        settings({autoManage = false, notifyControl = true, notifyLowInputs = true})
        local before = #STATE_EVENTS
        PalletDepotAutoManager.check()
        return e.id, e.state, e.noEvent, line.status == S.INACTIVE, PalletDepotAutoManager.paused[pp].bread, a.kind, a.productionId,
            a2.kind, #STATE_EVENTS - before
    """)
    eq(r[:5], ("bread", False, False, True, True), "FARM-011 a stuck line is switched off for everyone and remembered")
    eq(r[5:8], (2, "bread", 1), "FARM-013 paused alerts: output full (2), missing inputs (1)")
    eq(r[8], 0, "FARM-011 without auto-management nothing is switched")


@test
def paused_lines_restarted():
    g = game()
    r = g.run("""
        local pp, line = bakery({[5] = 5, [6] = 100, [7] = 500})
        settings({autoManage = true, notifyControl = true})
        line.status = S.INACTIVE
        PalletDepotAutoManager.paused[pp] = {bread = true}
        PalletDepotAutoManager.check()                       -- 5 L flour, a cycle takes 10: stays off
        local missing = line.status
        pp.storage.fillLevels[5] = 10
        pp.storage.fillLevels[6] = 800                       -- 80 %: at the high threshold
        PalletDepotAutoManager.check()
        local full = line.status
        pp.storage.fillLevels[6] = 790
        PalletDepotSchedules.data[pp] = {bread = {enabled = true, months = {[5] = true}}}
        PalletDepotAutoManager.check()
        local schedule = line.status
        g_currentMission.environment.currentPeriod = 5
        PalletDepotAutoManager.check()
        local restarted = line.status
        local a = alerts()
        -- a line a player switched on is no longer the auto-management's
        local p2, l2 = bakery()
        PalletDepotAutoManager.paused[p2] = {bread = true}
        PalletDepotAutoManager.check()
        local forgotten = PalletDepotAutoManager.paused[p2].bread
        -- a line it never paused is not switched on
        local p3, l3 = bakery()
        l3.status = S.INACTIVE
        PalletDepotAutoManager.check()
        return missing, full, schedule, restarted, PalletDepotAutoManager.paused[pp].bread, a[#a].kind, forgotten, l3.status
    """)
    eq(r[:3], (0, 0, 0), "FARM-012 stays off while an input lacks a cycle, an output is at the high threshold, or the "
       "schedule forbids this month")
    eq(r[3:5], (1, None), "FARM-012 switched on again once all is right")
    eq(r[5], 3, "FARM-013 restarted alert")
    eq(r[6], None, "FARM-012 a line a player switched on is no longer the auto-management's")
    eq(r[7], 0, "FARM-012 only lines it paused itself")


@test
def low_and_high_alerts():
    g = game()
    r = g.run("""
        local pp, line = bakery({[5] = 150, [6] = 850, [7] = 500})     -- flour 15 %, bread 85 %
        settings({notifyLowInputs = true, notifyHighOutputs = true})
        g_currentMission.time = 0
        PalletDepotAutoManager.check()
        local a = alerts()
        local first = #a
        g_currentMission.time = 599999
        PalletDepotAutoManager.check()
        local within = #alerts()
        g_currentMission.time = 600000
        PalletDepotAutoManager.check()
        local after = #alerts()
        line.status = S.INACTIVE
        g_currentMission.time = 2000000
        PalletDepotAutoManager.check()
        local inactive = #alerts()
        settings({notifyLowInputs = false, notifyHighOutputs = true})
        line.status = S.RUNNING
        g_currentMission.time = 3000000
        PalletDepotAutoManager.check()
        local only = alerts()
        return first, a[1].kind, a[1].fillTypes[1], #a[1].fillTypes, a[2].kind, a[2].fillTypes[1], within, after, inactive,
            #only - inactive, only[#only].kind
    """)
    eq(r[:6], (2, 4, 5, 1, 5, 6), "FARM-014 low input (flour below 20 %) and nearly full output (bread at 85 %)")
    eq(r[6:8], (2, 4), "FARM-014 repeated at most every 10 minutes of game time")
    eq(r[8], 4, "FARM-014 only for a line that is on")
    eq(r[9:], (1, 5), "FARM-014 each alert only when switched on")


@test
def alerts_shown_to_the_farm():
    g = game()
    r = g.run("""
        local pp, line = bakery()
        local fromServer = SERVER_CONNECTION
        local texts = {}
        for kind = 1, 5 do
            NOTIFICATIONS = {}
            roundTrip(PalletDepotAlertEvent.new(pp, "bread", kind, {5, 7}), fromServer)
            texts[kind] = NOTIFICATIONS[1]
        end
        NOTIFICATIONS = {}
        local unnamed = newProductionPoint({name = "Mill", products = {{fillType = 5, id = "flourLine"}}})
        unnamed.productionsIdToObj.flourLine.name = nil
        roundTrip(PalletDepotAlertEvent.new(unnamed, "flourLine", 3, {}), fromServer)
        local byId = NOTIFICATIONS[1].text
        NOTIFICATIONS = {}
        local theirs = bakery(nil, 2)
        roundTrip(PalletDepotAlertEvent.new(theirs, "bread", 3, {}), fromServer)
        local other = #NOTIFICATIONS
        settings({autoManage = true, notifyControl = true})
        line.status = S.MISSING_INPUTS
        PalletDepotAutoManager.check()
        local sendLocal = SERVER.broadcasts[1].sendLocal
        return texts[1].kind, texts[1].text, texts[2].text, texts[3].kind, texts[3].text, texts[4].kind, texts[4].text,
            texts[5].kind, texts[5].text, byId, other, sendLocal
    """)
    eq(r[:2], ("INFO", "Bread line at Bakery paused: out of inputs."), "FARM-020 FARM-013 paused (inputs), info")
    eq(r[2], "Bread line at Bakery paused: output storage full.", "FARM-013 paused (output)")
    eq(r[3:5], ("OK", "Bread line at Bakery restarted."), "FARM-020 FARM-013 restarted, positive")
    eq(r[5:7], ("CRITICAL", "Bread line at Bakery: running low on Flour, Sugar."), "FARM-020 FARM-014 low inputs, critical")
    eq(r[7:9], ("CRITICAL", "Bread line at Bakery: Flour, Sugar nearly full."), "FARM-020 FARM-014 nearly full, critical")
    eq(r[9], "flourLine at Mill restarted.", "FARM-020 a line without a name is named by its id")
    eq(r[10], 0, "FARM-020 players of other farms see nothing")
    eq(r[11], True, "FARM-020 sent to every player, the server's own included")


@test
def alert_stream():
    g = game()
    r = g.run("""
        local pp = bakery()
        local many = {}
        for i = 1, 300 do many[i] = 5 end
        STREAM = {}
        PalletDepotAlertEvent.new(pp, "bread", 4, {5, 7}):writeStream("s", newConnection(false))
        local kinds, bits = streamKinds(), STREAM[5].bits
        STREAM = {}
        PalletDepotAlertEvent.new(pp, "bread", 4, many):writeStream("s", newConnection(false))
        return kinds, bits, STREAM[4].value, #STREAM - 4
    """)
    eq(r[:2], ("node String UInt8 UInt8 UIntN UIntN", 10), "FARM-021 production point, line id, kind, count, fill types")
    eq(r[2:], (255, 255), "FARM-021 at most 255 products")


@test
def settings_changes():
    g = game()
    r = g.run("""
        local s = settings({})
        s = PalletDepotAutoManager.defaultSettings()
        s.autoManage, s.lowThreshold, s.highThreshold, s.notifyHighOutputs = true, 25, 90, true
        PalletDepotAutoManager.requestSettings(2, s)
        local b = SERVER.broadcasts[1].event
        local serverSet = PalletDepotAutoManager.getSettings(2).lowThreshold
        STREAM = {}
        b:writeStream("s", newConnection(false))
        local kinds = streamKinds()
        local values = {}
        for i, e in ipairs(STREAM) do values[i] = tostring(e.value) end
        STREAM = {}
        local fromClient = newConnection(false)
        PERMISSION = false
        s.lowThreshold = 10
        roundTrip(PalletDepotSettingsEvent.new(2, s), fromClient)
        local denied = PalletDepotAutoManager.getSettings(2).lowThreshold
        PERMISSION = true
        roundTrip(PalletDepotSettingsEvent.new(2, s), fromClient)
        local accepted = PalletDepotAutoManager.getSettings(2).lowThreshold
        local relayed = SERVER.broadcasts[2].event.settings.lowThreshold
        PERMISSION = false
        s.lowThreshold = 30
        roundTrip(PalletDepotSettingsEvent.new(2, s), SERVER_CONNECTION)
        local fromServer = PalletDepotAutoManager.getSettings(2).lowThreshold
        becomeClient()
        s.lowThreshold = 15
        PalletDepotAutoManager.requestSettings(2, s)
        return serverSet, kinds, table.concat(values, " "), denied, PERMISSION_CALLS[1].farmId, accepted, relayed, fromServer,
            PalletDepotAutoManager.getSettings(2).lowThreshold, SERVER_CONNECTION.sent[1].settings.lowThreshold
    """)
    eq(r[0], 25, "FARM-030 the server applies at once")
    eq(r[1], "UInt8 Bool Bool Bool Bool UInt8 UInt8 Bool", "FARM-031 the order of the settings on the wire")
    eq(r[2], "2 true false false true 25 90 false", "FARM-031 farm, auto-management, alerts, thresholds, AUTO SPAWN")
    eq(r[3:5], (25, 2), "FARM-030 a player's change needs the right to manage that farm's productions")
    eq(r[5:7], (10, 10), "FARM-030 then the server applies it and sends it to every player")
    eq(r[7], 30, "FARM-030 a player's game applies what the server sends")
    eq(r[8:], (15, 15), "FARM-030 a client shows it at once and sends it to the server")


@test
def joining_players():
    g = game()
    r = g.run("""
        PalletDepotAutoManager.settings[1] = PalletDepotAutoManager.defaultSettings()
        PalletDepotAutoManager.settings[2] = PalletDepotAutoManager.defaultSettings()
        local c = newConnection(false)
        FSBaseMission.sendInitialClientState(g_currentMission, c, {}, {})
        local farms = {c.sent[1].farmId, c.sent[2].farmId}
        table.sort(farms)
        return #c.sent, farms[1], farms[2]
    """)
    eq(r, (2, 1, 2), "FARM-032 a joining player gets every farm's settings")


@test
def savegame_and_delete():
    g = game()
    r = g.run("""
        local pp = bakery()
        pp.owningPlaceable.uniqueId = "bakeryA"
        settings({autoManage = true, notifyHighOutputs = true, lowThreshold = 30, highThreshold = 70, autoSpawn = true})
        PalletDepotAutoManager.paused[pp] = {bread = true}
        FSBaseMission.saveSavegame(g_currentMission)
        local f = XML_FILES["/savegame1/palletDepotAutoManager.xml"]
        local saved = {f["palletDepotAutoManager.farm(0)#id"], f["palletDepotAutoManager.farm(0)#autoManage"],
            f["palletDepotAutoManager.farm(0)#notifyControl"], f["palletDepotAutoManager.farm(0)#autoSpawn"],
            f["palletDepotAutoManager.farm(0)#lowThreshold"], f["palletDepotAutoManager.farm(0)#highThreshold"],
            f["palletDepotAutoManager.paused(0)#placeable"], f["palletDepotAutoManager.paused(0)#production"]}
        PalletDepotAutoManager.settings, PalletDepotAutoManager.paused = {}, {}
        XML_FILES["/savegame1/palletDepotAutoManager.xml"] = {
            ["palletDepotAutoManager.farm(0)#id"] = 1, ["palletDepotAutoManager.farm(0)#notifyControl"] = true,
            ["palletDepotAutoManager.farm(1)#id"] = 2, ["palletDepotAutoManager.farm(1)#lowThreshold"] = 10,
            ["palletDepotAutoManager.paused(0)#placeable"] = "bakeryA", ["palletDepotAutoManager.paused(0)#production"] = "bread",
            ["palletDepotAutoManager.paused(1)#placeable"] = "sold", ["palletDepotAutoManager.paused(1)#production"] = "x"}
        Mission00.onStartMission(g_currentMission)
        local s1, s2 = PalletDepotAutoManager.settings[1], PalletDepotAutoManager.settings[2]
        local pausedBack = PalletDepotAutoManager.paused[pp].bread
        PalletDepotAutoManager.alerted[pp] = {x = 1}
        ProductionPoint.delete(pp)
        return saved[1], saved[2], saved[3], saved[4], saved[5], saved[6], saved[7], saved[8],
            s1.notifyControl, s1.autoManage, s1.lowThreshold, s2.lowThreshold, s2.highThreshold, pausedBack,
            PalletDepotAutoManager.paused[pp], PalletDepotAutoManager.alerted[pp]
    """)
    eq(r[:8], (1, True, False, True, 30, 70, "bakeryA", "bread"), "FARM-033 settings and paused lines saved")
    eq(r[8:14], (True, False, 20, 10, 80, True), "FARM-033 read back; missing values take their defaults")
    eq(r[14:], (None, None), "FARM-034 a removed production point forgets its paused lines and alert times")


@test
def personal_settings():
    g = game()
    r = g.run("""
        local p = PalletDepotAutoManager.personal
        local defaults = {p.hideInactiveSites, p.hideInactiveLines}
        p.hideInactiveSites, p.hideInactiveLines = true, true
        PalletDepotAutoManager.savePersonal()
        local f = XML_FILES["/profile/modSettings/PalletDepot/settings.xml"]
        local saved = {f["palletDepotSettings#hideInactiveSites"], f["palletDepotSettings#hideInactiveLines"]}
        p.hideInactiveSites, p.hideInactiveLines = false, false
        PalletDepotAutoManager:loadMap()
        local loaded = {p.hideInactiveSites, p.hideInactiveLines}
        XML_FILES["/profile/modSettings/PalletDepot/settings.xml"] = {["palletDepotSettings#hideInactiveLines"] = true}
        PalletDepotAutoManager:loadMap()
        local partial = {p.hideInactiveSites, p.hideInactiveLines}
        becomeDedicatedServer()
        XML_FILES["/profile/modSettings/PalletDepot/settings.xml"] = {["palletDepotSettings#hideInactiveSites"] = true}
        PalletDepotAutoManager:loadMap()
        return defaults[1], defaults[2], saved[1], saved[2], loaded[1], loaded[2], partial[1], partial[2], p.hideInactiveSites,
            FOLDERS["/profile/modSettings/PalletDepot/"]
    """)
    eq(r[:2], (False, False), "FARM-040 off by default")
    eq(r[2:4], (True, True), "FARM-040 saved in modSettings/PalletDepot/settings.xml")
    eq(r[4:6], (True, True), "FARM-040 read when the map loads")
    eq(r[6:8], (False, True), "FARM-040 a missing value is off")
    eq(r[8:], (False, True), "FARM-040 only games with a client read them; the folder is created")


@test
def modmux_registration():
    g = Game("""
        REGISTERED = {}
        g_modMux = {registerLiveSetting = function(def) table.insert(REGISTERED, def) end}
    """)
    r = g.run("""
        PalletDepotAutoManager:loadMap()
        local ids, kinds = {}, {}
        for i, d in ipairs(REGISTERED) do ids[i] = d.id kinds[i] = d.kind .. (d.remember == false and "" or "!") end
        local low = REGISTERED[5]
        return table.concat(ids, " "), table.concat(kinds, " "), table.concat(low.texts, ","), table.concat(low.choices, ","),
            REGISTERED[1].title, REGISTERED[1].description, REGISTERED[7].title, REGISTERED[1].modName
    """)
    eq(r[0], "logisticsHub.farm.autoManage logisticsHub.farm.notifyControl logisticsHub.farm.notifyLowInputs "
       "logisticsHub.farm.notifyHighOutputs logisticsHub.farm.lowThreshold logisticsHub.farm.highThreshold "
       "logisticsHub.personal.hideInactiveSites", "FARM-050 the six farm settings and the personal one")
    eq(r[1], "bool bool bool bool choice choice bool", "FARM-050 switches and choices; ModMux does not remember them")
    eq(r[2:4], ("10 %,15 %,20 %,25 %,30 %", "10,15,20,25,30"), "FARM-050 thresholds as '<n> %' choices")
    eq(r[4:8], ("Auto-management", "Pauses productions that are stuck (no inputs or output full) and restarts them when "
                "they can run", "Hide sites without active productions", "FS25_PalletDepot"), "FARM-050 the mod's texts")
    g = Game()
    eq(g.run("PalletDepotAutoManager:loadMap() return 'ok'"), "ok", "FARM-050 without ModMux nothing is registered")


@test
def modmux_changes():
    g = Game("""
        REGISTERED = {}
        g_modMux = {registerLiveSetting = function(def) table.insert(REGISTERED, def) end}
    """)
    r = g.run("""
        PalletDepotAutoManager:loadMap()
        PERMISSION = false
        REGISTERED[1].set(true)
        local denied = {PalletDepotAutoManager.getSettings(1).autoManage, NOTIFICATIONS[1].kind, NOTIFICATIONS[1].text, #SERVER.broadcasts}
        PERMISSION = true
        REGISTERED[6].set(75)
        local e = SERVER.broadcasts[1].event
        REGISTERED[7].set(true)
        local saved = XML_FILES["/profile/modSettings/PalletDepot/settings.xml"]["palletDepotSettings#hideInactiveSites"]
        return denied[1], denied[2], denied[3], denied[4], e.farmId, e.settings.highThreshold, REGISTERED[6].get(),
            PalletDepotAutoManager.personal.hideInactiveSites, saved, REGISTERED[7].get()
    """)
    eq(r[:4], (False, "CRITICAL", "You are not allowed to manage productions on this farm.", 0),
       "FARM-051 without the right: the message and no change")
    eq(r[4:7], (1, 75, 75), "FARM-051 with it: the same change as on the Settings tab")
    eq(r[7:], (True, True, True), "FARM-051 the personal setting changes and is saved at once")
