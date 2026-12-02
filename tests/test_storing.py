"""docs/specs/storing.md: the Storing output (PalletDepotStoring)."""
from harness import Game, eq, test

SETUP = """
    addFillType(5, "CARROTBAG", "Carrot bags", "/data/carrotPallet.xml")
    addFillType(7, "FLOUR", "Flour", "/data/flourPallet.xml")
    addFillType(8, "SUGAR", "Sugar", "/data/sugarPallet.xml")
    function hubPoint() return newProductionPoint({hub = true, products = {{fillType = 5, level = 3000}, {fillType = 7, level = 2000}}}) end
    function factoryPoint() return newProductionPoint({products = {{fillType = 5, level = 3000}, {fillType = 7, level = 2000}}}) end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def stored_products_stay_out_of_automatic_spawning():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local game5 = pp.palletSpawner.fillTypeIdToPallet[5]
        PalletDepotStoring.onUpdateProduction(pp)
        local auto = pp.outputFillTypeIdsToPallets[5]
        local spawnerKeeps = pp.palletSpawner.fillTypeIdToPallet[5] == game5
        PalletDepotSpawn.request(pp, 5, 1000, 1, 2)
        pp.palletSpawner:run()
        return auto, spawnerKeeps, #pp.palletSpawner.spawned, pp.storage.fillLevels[5]
    """)
    eq(r[0], None, "STORE-001 a stored product is left out of the automatic table")
    eq(r[1], True, "STORE-001 it stays in the spawner's table")
    eq(r[2:], (2, 1000), "STORE-001 Spawn goods still puts it on pallets")


@test
def defaults():
    g = game()
    r = g.run("""
        local hub, factory = hubPoint(), factoryPoint()
        local a, b = PalletDepotStoring.isStored(hub, 5), PalletDepotStoring.isStored(factory, 5)
        PalletDepotStoring.onUpdateProduction(factory)
        local factoryAuto = factory.outputFillTypeIdsToPallets[5] ~= nil
        ProductionPoint.OUTPUT_MODE.STORE = 3
        local withPSC = PalletDepotStoring.isStored(hub, 5)
        return a, b, factoryAuto, withPSC
    """)
    eq(r[:2], (True, False), "STORE-002 hubs store by default, other productions do not")
    eq(r[2], True, "STORE-002 other productions keep spawning by themselves")
    eq(r[3], False, "STORE-002 with Production Storage Control's own STORE mode there is no default")


@test
def choices_override_the_default():
    g = game()
    r = g.run("""
        local hub, factory = hubPoint(), factoryPoint()
        PalletDepotStoring.store(hub, 5, false)
        PalletDepotStoring.store(factory, 7, true)
        return PalletDepotStoring.isStored(hub, 5), PalletDepotStoring.isStored(hub, 7), hub.outputFillTypeIdsToPallets[5] ~= nil,
            PalletDepotStoring.isStored(factory, 7), factory.outputFillTypeIdsToPallets[7], factory.outputFillTypeIdsToPallets[5] ~= nil
    """)
    eq(r[:3], (False, True, True), "STORE-003 a hub product set to Spawning comes out by itself; the others stay stored")
    eq(r[3:], (True, None, True), "STORE-003 a factory product set to Storing stays in; the others spawn")


@test
def applied_once_on_first_update():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local before = pp.outputFillTypeIdsToPallets[5] ~= nil
        ProductionPoint.updateProduction(pp)
        local after = pp.outputFillTypeIdsToPallets[5]
        local marker = {filename = "/other.xml"}
        pp.outputFillTypeIdsToPallets[5] = marker
        ProductionPoint.updateProduction(pp)
        local noSpawner = newProductionPoint({hub = true, spawner = false, products = {{fillType = 5}}})
        ProductionPoint.updateProduction(noSpawner)
        return before, after, pp.outputFillTypeIdsToPallets[5] == marker, UPDATE_PRODUCTION_CALLS, noSpawner.palletDepotStoringApplied
    """)
    eq(r[:2], (True, None), "STORE-004 the default is applied when the production first updates")
    eq(r[2], True, "STORE-004 only once")
    eq(r[3], 3, "STORE-004 the game's own update still runs")
    eq(r[4], None, "STORE-004 a production point without spawner is left alone")


@test
def changes():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        PalletDepotStoring.request(pp, 5, false)
        local b = SERVER.broadcasts[1].event
        local server = PalletDepotStoring.isStored(pp, 5)
        becomeClient()
        PalletDepotStoring.request(pp, 7, false)
        local sent = SERVER_CONNECTION.sent[1]
        -- an event for a product that is not an output: ignored
        roundTrip(PalletDepotStoringEvent.new(pp, 8, false), SERVER_CONNECTION)
        return server, b.fillTypeIndex, b.stored, PalletDepotStoring.isStored(pp, 7), sent.fillTypeIndex, sent.stored,
            PalletDepotStoring.data[pp][8]
    """)
    eq(r[:3], (False, 5, False), "STORE-010 the server applies and sends to every player")
    eq(r[3:6], (False, 7, False), "STORE-010 a client applies at once and sends to the server")
    eq(r[6], None, "STORE-010 a choice for a product that is not an output is ignored")


@test
def event_permission_and_stream():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        pp.farm = 2
        local fromClient = newConnection(false)
        PERMISSION = false
        local _, kinds = roundTrip(PalletDepotStoringEvent.new(pp, 5, false), fromClient)
        local denied = PalletDepotStoring.data[pp]
        local bits = nil
        STREAM = {}
        PalletDepotStoringEvent.new(pp, 5, false):writeStream("s", fromClient)
        bits = STREAM[2].bits
        STREAM = {}
        PERMISSION = true
        roundTrip(PalletDepotStoringEvent.new(pp, 5, false), fromClient)
        local b = SERVER.broadcasts[1]
        PERMISSION = false
        roundTrip(PalletDepotStoringEvent.new(pp, 7, false), SERVER_CONNECTION)
        return kinds, bits, denied, PERMISSION_CALLS[1].farmId, PalletDepotStoring.isStored(pp, 5), b.ignore == fromClient,
            b.event.stored, PalletDepotStoring.isStored(pp, 7)
    """)
    eq(r[:2], ("node UIntN Bool", 10), "STORE-011 production point, fill type (fill type bits) and flag")
    eq(r[2:4], (None, 2), "STORE-011 not applied without the right to manage the building's farm")
    eq(r[4:7], (False, True, False), "STORE-011 applied and sent to every other player (not back to the sender)")
    eq(r[7], False, "STORE-011 a player's game applies what the server sends")


@test
def join_stream():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        PalletDepotStoring.store(pp, 5, false)
        PalletDepotStoring.store(pp, 7, true)
        STREAM = {}
        PalletDepotStoring.writeStream(pp, "s", newConnection(false))
        local kinds, count = streamKinds(), STREAM[1].value
        PalletDepotStoring.data = {}
        PalletDepotStoring.readStream(pp, "s", SERVER_CONNECTION)
        STREAM = {}
        PalletDepotStoring.writeStream(pp, "s", SERVER_CONNECTION)
        return kinds, count, PalletDepotStoring.data[pp][5], PalletDepotStoring.data[pp][7], #STREAM
    """)
    eq(r[:2], ("UInt16 UIntN Bool UIntN Bool", 2), "STORE-012 a count, then fill type and flag per choice")
    eq(r[2:4], (False, True), "STORE-012 the joining player has the choices")
    eq(r[4], 0, "STORE-012 only the server writes them")


@test
def savegame_and_delete():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        pp.owningPlaceable.uniqueId = "hubA"
        PalletDepotStoring.store(pp, 5, false)
        PalletDepotStoring.store(pp, 7, true)
        FSBaseMission.saveSavegame(g_currentMission)
        local file = XML_FILES["/savegame1/palletDepotStoring.xml"]
        local saved = {}
        for j = 0, 1 do
            local k = string.format("palletDepotStoring.production(0).product(%d)", j)
            saved[file[k .. "#fillType"]] = file[k .. "#store"]
        end
        local placeable = file["palletDepotStoring.production(0)#placeable"]
        PalletDepotStoring.data = {}
        XML_FILES["/savegame1/palletDepotStoring.xml"] = {
            ["palletDepotStoring.production(0)#placeable"] = "hubA",
            ["palletDepotStoring.production(0).product(0)#fillType"] = "CARROTBAG",
            ["palletDepotStoring.production(0).product(0)#store"] = false,
            ["palletDepotStoring.production(0).product(1)#fillType"] = "FLOUR",
            ["palletDepotStoring.production(0).product(2)#fillType"] = "SUGAR",
            ["palletDepotStoring.production(0).product(2)#store"] = false,
            ["palletDepotStoring.production(0).product(3)#fillType"] = "GONE",
            ["palletDepotStoring.production(1)#placeable"] = "sold",
            ["palletDepotStoring.production(1).product(0)#fillType"] = "FLOUR",
        }
        Mission00.onStartMission(g_currentMission)
        local loaded = PalletDepotStoring.data[pp]
        local l5, l7, l8 = loaded[5], loaded[7], loaded[8]
        ProductionPoint.delete(pp)
        return placeable, saved.CARROTBAG, saved.FLOUR, l5, l7, l8, PalletDepotStoring.data[pp]
    """)
    eq(r[:3], ("hubA", False, True), "STORE-013 saved by unique id and fill type name")
    eq(r[3:6], (False, True, None), "STORE-013 read back; a missing #store is Storing; products that are not outputs ignored")
    eq(r[6], None, "STORE-014 a removed production point forgets its choices")
