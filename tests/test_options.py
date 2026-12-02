"""docs/specs/options.md: the capacity option per hub (PalletDepotOptions)."""
from harness import Game, eq, test

SETUP = """
    addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
    addFillType(6, "FLOUR", "Flour", "/data/flour.xml")
    function hubPoint() return newProductionPoint({hub = true, products = {{fillType = 5, level = 700000}, {fillType = 6, level = 10}}}) end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def capacity_values_and_apply():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local default = PalletDepotOptions.get(pp).capacity
        PalletDepotOptions.request(pp, 500000)
        return table.concat(PalletDepotOptions.CAPACITIES, " "), default, pp.storage.capacities[5], pp.storage.capacities[6],
            pp.storage.fillLevels[5]
    """)
    eq(r[:2], ("100000 500000 1000000", 1000000), "OPT-001 100,000 / 500,000 / 1,000,000 L, default 1,000,000")
    eq(r[2:4], (500000, 500000), "OPT-002 every product's capacity is set")
    eq(r[4], 700000, "OPT-002 stock above a lowered capacity stays")


@test
def changes_and_join():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        pp.farm = 2
        PalletDepotOptions.request(pp, 100000)
        local b = SERVER.broadcasts[1].event
        local fromClient = newConnection(false)
        PERMISSION = false
        local _, kinds = roundTrip(PalletDepotOptionsEvent.new(pp, 500000), fromClient)
        local denied = PalletDepotOptions.get(pp).capacity
        PERMISSION = true
        roundTrip(PalletDepotOptionsEvent.new(pp, 500000), fromClient)
        local accepted, relayed = PalletDepotOptions.get(pp).capacity, SERVER.broadcasts[2].event.capacity
        PERMISSION = false
        roundTrip(PalletDepotOptionsEvent.new(pp, 1000000), SERVER_CONNECTION)
        local fromServer = pp.storage.capacities[5]
        STREAM = {}
        PalletDepotOptions.writeStream(pp, "s", newConnection(false))
        local joinKinds = streamKinds()
        PalletDepotOptions.data = {}
        PalletDepotOptions.readStream(pp, "s", SERVER_CONNECTION)
        local joined = PalletDepotOptions.data[pp].capacity
        local plain = hubPoint()
        STREAM = {}
        PalletDepotOptions.writeStream(plain, "s", newConnection(false))
        local plainKinds = streamKinds()
        PalletDepotOptions.readStream(plain, "s", SERVER_CONNECTION)
        STREAM = {}
        PalletDepotOptions.writeStream(pp, "s", SERVER_CONNECTION)
        local serverSide = #STREAM
        becomeClient()
        PalletDepotOptions.request(pp, 100000)
        return b.capacity, kinds, denied, PERMISSION_CALLS[1].farmId, accepted, relayed, fromServer, joinKinds, joined, plainKinds,
            PalletDepotOptions.data[plain], serverSide, pp.storage.capacities[5], SERVER_CONNECTION.sent[1].capacity
    """)
    eq(r[0], 100000, "OPT-010 the server applies and sends to every player")
    eq(r[1], "node Int32", "OPT-010 production point and capacity (Int32)")
    eq(r[2:4], (100000, 2), "OPT-010 a player's change needs the right to manage the building's farm")
    eq(r[4:6], (500000, 500000), "OPT-010 then applied and sent to every player")
    eq(r[6], 1000000, "OPT-010 a player's game applies what the server sends")
    eq(r[7:9], ("Bool Int32", 1000000), "OPT-011 a flag and the capacity with the join data")
    eq(r[9:12], ("Bool", None, 0), "OPT-011 a hub without an option sends the flag only; only the server writes")
    eq(r[12:], (100000, 100000), "OPT-010 a client applies at once and sends to the server")


@test
def savegame_legacy_and_delete():
    g = game()
    r = g.run("""
        local a, b, c = hubPoint(), hubPoint(), hubPoint()
        a.owningPlaceable.uniqueId, b.owningPlaceable.uniqueId, c.owningPlaceable.uniqueId = "hubA", "hubB", "hubC"
        PalletDepotOptions.request(a, 500000)
        FSBaseMission.saveSavegame(g_currentMission)
        local f = XML_FILES["/savegame1/palletDepotOptions.xml"]
        local saved = {f["palletDepotOptions.depot(0)#placeable"], f["palletDepotOptions.depot(0)#capacity"]}
        PalletDepotOptions.data = {}
        PalletDepotPallets.store(c, 1000)
        XML_FILES["/savegame1/palletDepotOptions.xml"] = {
            ["palletDepotOptions.depot(0)#placeable"] = "hubA", ["palletDepotOptions.depot(0)#capacity"] = 100000,
            ["palletDepotOptions.depot(1)#placeable"] = "hubB", ["palletDepotOptions.depot(1)#pallet"] = 5000,
            ["palletDepotOptions.depot(2)#placeable"] = "hubC", ["palletDepotOptions.depot(2)#pallet"] = 2500,
            ["palletDepotOptions.depot(3)#placeable"] = "sold", ["palletDepotOptions.depot(3)#capacity"] = 100000}
        Mission00.onStartMission(g_currentMission)
        local loaded = {PalletDepotOptions.get(a).capacity, a.storage.capacities[5], PalletDepotOptions.get(b).capacity,
            PalletDepotPallets.get(b), PalletDepotPallets.get(c)}
        ProductionPoint.delete(a)
        return saved[1], saved[2], loaded[1], loaded[2], loaded[3], loaded[4], loaded[5], PalletDepotOptions.data[a]
    """)
    eq(r[:2], ("hubA", 500000), "OPT-012 saved by unique id")
    eq(r[2:5], (100000, 100000, 1000000), "OPT-012 read back and applied; a missing capacity is 1,000,000 L")
    eq(r[5:7], (5000, 1000), "OPT-013 an old pallet size becomes the pallet setting when there is none")
    eq(r[7], None, "OPT-014 a removed production point forgets its option")
