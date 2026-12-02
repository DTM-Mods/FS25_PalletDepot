"""docs/specs/schedules.md: production schedules and their window (PalletDepotSchedules, PalletDepotScheduleDialog)."""
from harness import Game, close, eq, test

SETUP = """
    addFillType(5, "FLOUR", "Flour", "/data/flour.xml")
    addFillType(6, "BREAD", "Bread", "/data/bread.xml")
    S = ProductionPoint.PROD_STATUS
    function bakery()
        local pp = newProductionPoint({name = "Bakery", products = {{fillType = 6, id = "bread", name = "Bread line",
            inputs = {{type = 5, amount = 1}}, outputs = {{type = 6, amount = 1}}}}})
        return pp, pp.productionsIdToObj.bread
    end
    function months(list) local m = {} for _, p in ipairs(list) do m[p] = true end return m end
    function period(p) g_currentMission.environment.currentPeriod = p end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def schedule_basics():
    g = game()
    r = g.run("""
        local pp, line = bakery()
        local f = PalletDepotSchedules.isActive
        local a, b, c = f({enabled = true, months = months({3})}), f({enabled = false, months = months({3})}), f({enabled = true, months = {}})
        PalletDepotSchedules.request(pp, "bread", true, {})
        period(1)
        PalletDepotSchedules.applyAll()
        local nothing = #pp.stateCalls
        local kept = PalletDepotSchedules.get(pp, "bread") ~= nil
        PalletDepotSchedules.request(pp, "bread", false, {})
        return a, b, c, nothing, kept, PalletDepotSchedules.get(pp, "bread")
    """)
    eq(r[:3], (True, False, False), "SCHED-001 active only when on with at least one month")
    eq(r[3:5], (0, True), "SCHED-001 a schedule without months does nothing")
    eq(r[5], None, "SCHED-001 saving one that is off and has no months removes it")


@test
def server_switches_lines():
    g = game()
    r = g.run("""
        local pp, line = bakery()
        PalletDepotSchedules:loadMap()
        period(1)
        PalletDepotSchedules.request(pp, "bread", true, months({3, 4}))   -- right after the change: off
        local afterEdit = {line.status, STATE_EVENTS[1].state, STATE_EVENTS[1].noEvent}
        period(3)
        publish(MessageType.PERIOD_CHANGED)
        local month3 = line.status
        local calls = #pp.stateCalls
        PalletDepotSchedules.applyAll()                                   -- already on: nothing
        local again = #pp.stateCalls
        period(5)
        Mission00.onStartMission(g_currentMission)
        local start = line.status
        becomeClient()
        period(3)
        publish(MessageType.PERIOD_CHANGED)
        return afterEdit[1], afterEdit[2], afterEdit[3], month3, calls, again, start, line.status
    """)
    eq(r[:3], (0, False, False), "SCHED-002 switched off for everyone right after the change")
    eq(r[3], 1, "SCHED-002 switched on when the month changes to one of its months")
    eq(r[4:6], (2, 2), "SCHED-002 only switched when not already so")
    eq(r[6], 0, "SCHED-002 applied when the mission starts")
    eq(r[7], 0, "SCHED-002 clients switch nothing")


@test
def allows_now():
    g = game()
    r = g.run("""
        local pp = bakery()
        period(2)
        local none = PalletDepotSchedules.allowsNow(pp, "bread")
        PalletDepotSchedules.data[pp] = {bread = {enabled = true, months = months({3})}}
        local no = PalletDepotSchedules.allowsNow(pp, "bread")
        period(3)
        local yes = PalletDepotSchedules.allowsNow(pp, "bread")
        PalletDepotSchedules.data[pp].bread.enabled = false
        period(2)
        return none, no, yes, PalletDepotSchedules.allowsNow(pp, "bread")
    """)
    eq(r, (True, False, True, True), "SCHED-003 any month without an active schedule; else only its months")


@test
def describe():
    g = game()
    r = g.run("""
        local d = PalletDepotSchedules.describe
        local ours = d({enabled = true, months = months({1, 2, 3, 4, 7})})
        local paused = d({enabled = false, months = months({1})})
        local none, empty = d(nil), d({enabled = true, months = {}})
        local wrap = d({enabled = true, months = months({11, 12, 1})})
        local long = PalletDepotSchedules.getMonthName(1, false)
        g_i18n.formatPeriod = function(_, p, short) return (short and "p" or "Period ") .. p end
        local game = d({enabled = true, months = months({5, 6})})
        return ours, paused, none, empty, wrap, long, game
    """)
    eq(r[0], "Mar-Jun, Sep", "SCHED-004 month ranges with the mod's names cut to three letters")
    eq(r[1:4], ("Paused", "-", "-"), "SCHED-004 'Paused' when off, '-' without months")
    eq(r[4], "Mar, Jan-Feb", "SCHED-004 ranges within March to February")
    eq(r[5], "March", "SCHED-004 period 1 is March")
    eq(r[6], "p5-p6", "SCHED-004 the game's own month names when it has them")


@test
def changes_and_stream():
    g = game()
    r = g.run("""
        local pp = bakery()
        pp.farm = 2
        PalletDepotSchedules.request(pp, "bread", true, months({1, 3}))
        local b = SERVER.broadcasts[1].event
        local fromClient = newConnection(false)
        STREAM = {}
        b:writeStream("s", fromClient)
        local kinds, mask, bits = streamKinds(), STREAM[4].value, STREAM[4].bits
        STREAM = {}
        PERMISSION = false
        roundTrip(PalletDepotScheduleEvent.new(pp, "bread", true, months({7})), fromClient)
        local denied = PalletDepotSchedules.describe(PalletDepotSchedules.get(pp, "bread"))
        PERMISSION = true
        roundTrip(PalletDepotScheduleEvent.new(pp, "bread", true, months({7})), fromClient)
        local accepted = PalletDepotSchedules.describe(PalletDepotSchedules.get(pp, "bread"))
        local relayed = #SERVER.broadcasts
        PERMISSION = false
        roundTrip(PalletDepotScheduleEvent.new(pp, "bread", false, months({8})), SERVER_CONNECTION)
        local fromServer = PalletDepotSchedules.describe(PalletDepotSchedules.get(pp, "bread"))
        becomeClient()
        PalletDepotSchedules.request(pp, "bread", true, months({12}))
        return b.productionId, kinds, mask, bits, denied, PERMISSION_CALLS[1].farmId, accepted, relayed, fromServer,
            PalletDepotSchedules.describe(PalletDepotSchedules.get(pp, "bread")), SERVER_CONNECTION.sent[1].months[12]
    """)
    eq(r[0], "bread", "SCHED-010 the server stores and sends it to every player")
    eq(r[1:4], ("node String Bool UIntN", 5, 12), "SCHED-011 production point, line id, switch, 12-bit mask (bit 0 = period 1)")
    eq(r[4:6], ("Mar, May", 2), "SCHED-010 a player's change needs the right to manage the building's farm")
    eq(r[6:8], ("Sep", 2), "SCHED-010 then the server applies it and sends it to every player")
    eq(r[8], "Paused", "SCHED-010 a player's game stores what the server sends")
    eq(r[9:], ("Feb", True), "SCHED-010 a client stores at once and sends to the server")


@test
def join_stream():
    g = game()
    r = g.run("""
        local pp = bakery()
        PalletDepotSchedules.request(pp, "bread", false, months({2, 12}))
        STREAM = {}
        PalletDepotSchedules.writeStream(pp, "s", newConnection(false))
        local kinds, mask = streamKinds(), STREAM[4].value
        PalletDepotSchedules.data = {}
        PalletDepotSchedules.readStream(pp, "s", SERVER_CONNECTION)
        local s = PalletDepotSchedules.get(pp, "bread")
        STREAM = {}
        PalletDepotSchedules.writeStream(pp, "s", SERVER_CONNECTION)
        return kinds, mask, s.enabled, s.months[2], s.months[12], s.months[1], #STREAM
    """)
    eq(r[:2], ("UInt16 String Bool UIntN", 2 + 2048), "SCHED-012 count, then line id, switch and mask")
    eq(r[2:6], (False, True, True, None), "SCHED-012 the joining player has the schedules")
    eq(r[6], 0, "SCHED-012 only the server writes them")


@test
def savegame_delete_leave():
    g = game()
    r = g.run("""
        local pp, line = bakery()
        pp.owningPlaceable.uniqueId = "bakeryA"
        PalletDepotSchedules:loadMap()
        PalletDepotSchedules.request(pp, "bread", true, months({1, 2}))
        FSBaseMission.saveSavegame(g_currentMission)
        local f = XML_FILES["/savegame1/palletDepotSchedules.xml"]
        local saved = {f["palletDepotSchedules.schedule(0)#placeable"], f["palletDepotSchedules.schedule(0)#production"],
            f["palletDepotSchedules.schedule(0)#enabled"], f["palletDepotSchedules.schedule(0)#months"]}
        PalletDepotSchedules.data = {}
        XML_FILES["/savegame1/palletDepotSchedules.xml"] = {
            ["palletDepotSchedules.schedule(0)#placeable"] = "bakeryA", ["palletDepotSchedules.schedule(0)#production"] = "bread",
            ["palletDepotSchedules.schedule(1)#placeable"] = "bakeryA", ["palletDepotSchedules.schedule(1)#production"] = "gone",
            ["palletDepotSchedules.schedule(2)#placeable"] = "sold", ["palletDepotSchedules.schedule(2)#production"] = "bread"}
        Mission00.onStartMission(g_currentMission)
        local s = PalletDepotSchedules.get(pp, "bread")
        local loaded = {s.enabled, next(s.months), PalletDepotSchedules.get(pp, "gone")}
        ProductionPoint.delete(pp)
        local forgotten = PalletDepotSchedules.data[pp]
        local other = bakery()
        PalletDepotSchedules.request(other, "bread", true, months({1}))
        PalletDepotSchedules:deleteMap()
        local subs = 0
        for _, sub in ipairs(SUBSCRIPTIONS) do if sub.target == PalletDepotSchedules then subs = subs + 1 end end
        return saved[1], saved[2], saved[3], saved[4], loaded[1], loaded[2], loaded[3], logCount("Schedules: 1 loaded"),
            forgotten, next(PalletDepotSchedules.data), subs
    """)
    eq(r[:4], ("bakeryA", "bread", True, 3), "SCHED-013 saved by unique id, line id, switch and mask")
    eq(r[4:8], (True, None, None, 1), "SCHED-013 read back for existing lines; missing switch on, missing months none; logged")
    eq(r[8:], (None, None, 0), "SCHED-014 a removed production point forgets its schedules; leaving forgets them all")


DIALOG = SETUP + """
    function openDialog(pp, line, onSaved)
        PalletDepotScheduleDialog.show(pp, line, "Bakery", onSaved)
        return OPEN_DIALOG
    end
    function row(d, i) return d.monthList.rows[i] end
"""


@test
def dialog_opens():
    g = Game()
    g.run(DIALOG)
    r = g.run("""
        local pp, line = bakery()
        period(4)
        local d = openDialog(pp, line)
        local fresh = {d.titleText.text, d.subtitleText.text, d.monthList.selectedIndex, #d.monthList.rows, d.enabled, next(d.months),
            d.guiFile}
        PalletDepotSchedules.data[pp] = {bread = {enabled = false, months = months({6})}}
        local e = openDialog(pp, line)
        return fresh[1], fresh[2], fresh[3], fresh[4], fresh[5], fresh[6], fresh[7], e.enabled, e.months[6]
    """)
    eq(r[:7], ("Bread line", "Bakery", 4, 12, True, None, "/mods/FS25_PalletDepot/gui/PalletDepotSchedule.xml"),
       "SCHED-020 twelve months, line name and building, the current month, no schedule: all off and on")
    eq(r[7:], (False, True), "SCHED-020 the line's schedule is shown")


@test
def dialog_keys():
    g = Game()
    g.run(DIALOG)
    r = g.run("""
        local pp, line = bakery()
        local saved = 0
        local d = openDialog(pp, line, function() saved = saved + 1 end)
        d:onListSelectionChanged(d.monthList, 1, 3)
        d:inputEvent(InputAction.MENU_ACCEPT, 1, false)        -- Enter: month 3 on
        local one = d.months[3]
        d:inputEvent(InputAction.MENU_EXTRA_1, 1, false)       -- X: all on
        local all = 0
        for p = 1, 12 do if d.months[p] then all = all + 1 end end
        d:inputEvent(InputAction.MENU_EXTRA_1, 1, false)       -- X again: all off
        local none = next(d.months)
        d:inputEvent(InputAction.MENU_ACCEPT, 1, false)
        d:inputEvent(InputAction.MENU_EXTRA_2, 1, false)       -- C: paused
        local paused = d.enabled
        d:inputEvent(InputAction.MENU_EXTRA_2, 1, false)
        local unchanged = PalletDepotSchedules.get(pp, "bread")
        d:inputEvent(InputAction.MENU_ACTIVATE, 1, false)      -- Space: save
        local s = PalletDepotSchedules.get(pp, "bread")
        local e = openDialog(pp, line)
        e:onListSelectionChanged(e.monthList, 1, 9)
        e:inputEvent(InputAction.MENU_ACCEPT, 1, false)
        e:onClickBack()
        return one, all, none, paused, unchanged, s.enabled, s.months[3], d.closed, saved, e.closed,
            PalletDepotSchedules.get(pp, "bread").months[9]
    """)
    eq(r[:3], (True, 12, None), "SCHED-021 Enter switches the month, X all on, then all off")
    eq(r[3:5], (False, None), "SCHED-021 C pauses; nothing is saved before Space")
    eq(r[5:9], (True, True, True, 1), "SCHED-021 Space saves, closes and refreshes the productions window")
    eq(r[9:], (True, None), "SCHED-021 Esc closes without saving")


@test
def dialog_shows():
    g = Game()
    g.run(DIALOG)
    r = g.run("""
        local pp, line = bakery()
        period(2)
        local d = openDialog(pp, line)
        local empty = {d.stateText.text, d.allMonthsButton.text, d.stateButton.text}
        d:onListSelectionChanged(d.monthList, 1, 2)
        d:onClickToggleMonth()
        local on, off = row(d, 2), row(d, 3)
        local active = {d.stateText.text, d.stateText.textColor[2], d.allMonthsButton.text}
        d:onClickAllMonths()
        local allOn = d.allMonthsButton.text
        d:onClickScheduleState()
        local bg = on:getAttribute("switchBg")
        return empty[1], empty[2], empty[3], on:getAttribute("month").text, on:getAttribute("state").text,
            on:getAttribute("state").textColor[2], off:getAttribute("state").text, off:getAttribute("state").textColor[2],
            on:getAttribute("now").text, off:getAttribute("now").text,
            on:getAttribute("switchKnob").position[1], bg.position[1] + bg.size[1] - on:getAttribute("switchKnob").size[1],
            off:getAttribute("switchKnob").position[1], on:getAttribute("switchKnob").imageColor[2], off:getAttribute("switchKnob").imageColor[2],
            active[1], active[2], active[3], allOn, d.stateText.text, d.stateText.textColor[2], d.stateButton.text
    """)
    eq(r[:3], ("No months selected", "All months on", "Pause schedule"), "SCHED-022 a schedule without months")
    eq(r[3:6], ("April", "Runs", 0.82), "SCHED-022 a month that is on: 'Runs' in green")
    eq(r[6:8], ("Off", 0.64), "SCHED-022 a month that is off: 'Off' dimmed")
    eq(r[8:10], ("now", ""), "SCHED-022 'now' at the current month")
    close(r[10], r[11], "SCHED-022 the knob sits right when on")
    close(r[12], 0.47, "SCHED-022 the knob sits left when off")
    eq(r[13:15], (0.55, 0.43), "SCHED-022 the knob turns green when on")
    eq(r[15:18], ("Active", 0.82, "All months on"), "SCHED-022 'Active' in green with months")
    eq(r[18], "All months off", "SCHED-022 all on: the button offers all off")
    eq(r[19:], ("Paused", 0.64, "Activate schedule"), "SCHED-022 'Paused' dimmed; the button offers to activate")
