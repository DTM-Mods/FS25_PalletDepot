"""docs/specs/spawn.md: Spawn goods on the server (PalletDepotSpawn)."""
from harness import Game, eq, test

SETUP = """
    addFillType(5, "CARROTBAG", "Carrot bags", "/data/carrotPallet.xml")
    addFillType(6, "CHEESE", "Cheese", nil)
    addFillType(7, "FLOUR", nil, "/data/flourPallet.xml")
    addFillType(8, "APPLE", "Apples", "/data/applePallet.xml")
    function hubPoint(levels)
        return newProductionPoint({hub = true, name = "Hub", products = {{fillType = 5}, {fillType = 6}, {fillType = 7}, {fillType = 8}},
            levels = levels or {[5] = 30987, [6] = 400, [7] = 2000, [8] = 0.9}})
    end
    OWN = "/mods/FS25_PalletDepot/vehicles/depotPallet%d.xml"
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def pallets_offered():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        local p = PalletDepotSpawn.getPallets(hub, 5)
        local factory = newProductionPoint({products = {{fillType = 5, level = 9000}}})
        local noSpawner = newProductionPoint({hub = true, spawner = false, products = {{fillType = 5, level = 9000}}})
        return #p, p[1].size, p[1].capacity, p[2].size, p[3].size, p[3].capacity, #PalletDepotSpawn.getPallets(factory, 5),
            #PalletDepotSpawn.getPallets(noSpawner, 5)
    """)
    eq(r[:6], (3, 1000, 1000, 2500, 5000, 5000), "SPAWN-001 a hub offers the own 1,000 / 2,500 / 5,000 L pallets, in order")
    eq(r[6:], (0, 0), "SPAWN-001 productions that are not hubs, or have no spawner, offer none")


@test
def products_offered():
    g = game()
    r = g.run("""
        local p = PalletDepotSpawn.getProducts(hubPoint())
        local titles = {}
        for i, x in ipairs(p) do titles[i] = x.title end
        local noStorage = newProductionPoint({hub = true, storage = false, products = {{fillType = 5}}})
        return table.concat(titles, ","), p[1].liters, #p[1].pallets, #PalletDepotSpawn.getProducts(noStorage)
    """)
    eq(r[0], "?,Carrot bags,Cheese", "SPAWN-002 outputs with at least 1 L, sorted by name; no title is '?' (0.9 L apples left out)")
    eq(r[1:3], (2000, 3), "SPAWN-002 each with its stock and pallets")
    eq(r[3], 0, "SPAWN-002 nothing without a storage")


@test
def max_pallets():
    g = game()
    r = g.run("""
        local f = PalletDepotSpawn.getMaxPallets
        return f(30987, 5000), f(30987, 5000, true), f(4000, 5000, true), f(4000.9, 1000, false), f(1000000, 1000), f(500, 0), f(500, -1)
    """)
    eq(r[:2], (7, 6), "SPAWN-003 rounded up with the rest, down for full pallets only")
    eq(r[2], 0, "SPAWN-003 not enough for a full one")
    eq(r[3], 4, "SPAWN-003 whole liters only (4,000.9 L give 4 pallets)")
    eq(r[4], 100, "SPAWN-003 at most 100")
    eq(r[5:], (0, 0), "SPAWN-003 no pallets for a capacity of 0 or less")


@test
def request_server_and_client():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        PalletDepotSpawn.request(hub, 5, 5000, 2, 3)
        local queued = #hub.palletSpawner.queue
        becomeClient()
        PalletDepotSpawn.request(hub, 5, 1000, 1, 4, true)
        local e = SERVER_CONNECTION.sent[1]
        return queued, #hub.palletSpawner.queue, e.productionPoint == hub, e.fillTypeIndex, e.size, e.farmId, e.count, e.fullOnly
    """)
    eq(r[0], 3, "SPAWN-010 the server carries a request out at once")
    eq(r[1:], (3, True, 5, 1000, 1, 4, True), "SPAWN-010 a client sends it to the server")


@test
def checks():
    g = game()
    r = g.run("""
        local hub = hubPoint({[5] = 12500, [6] = 400, [7] = 2000, [8] = 0})
        local q = hub.palletSpawner.queue
        PalletDepotSpawn.request(hub, 9, 1000, 1, 1)          -- not an output
        PalletDepotSpawn.request(hub, 5, 1000, 7, 1)          -- unknown farm
        PalletDepotSpawn.request(hub, 5, 1000, 0, 1)          -- spectators
        PalletDepotSpawn.request(hub, 5, 3000, 1, 1)          -- size not offered
        PalletDepotSpawn.request(hub, 6, 1000, 1, 1, true)    -- 400 L: no full pallet
        PalletDepotSpawn.request(hub, 8, 1000, 1, 1)          -- empty
        local none = #q
        local factory = newProductionPoint({products = {{fillType = 5, level = 9000}}})
        PalletDepotSpawn.request(factory, 5, 1000, 1, 1)      -- no own sizes outside hubs
        local noStorage = newProductionPoint({hub = true, storage = false, products = {{fillType = 5}}})
        PalletDepotSpawn.request(noStorage, 5, 1000, 1, 1)
        local noSpawner = newProductionPoint({hub = true, spawner = false, products = {{fillType = 5, level = 9000}}})
        PalletDepotSpawn.request(noSpawner, 5, 1000, 1, 1)
        PalletDepotSpawn.request(hub, 5, 5000, 1, 9, true)    -- 12,500 L: two full pallets
        local fullOnly = #q
        PalletDepotSpawn.request(hub, 5, 5000, 1, 9)          -- with the rest: three
        return none, #factory.palletSpawner.queue, noStorage.palletSpawner and #noStorage.palletSpawner.queue, fullOnly, #q
    """)
    eq(r[:4], (0, 0, 0, 2), "SPAWN-011 nothing spawned for bad requests; full only cut to the full pallets")
    eq(r[4], 5, "SPAWN-011 with the rest the number is cut to three")


@test
def queued_with_the_chosen_pallet():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        local spawner = hub.palletSpawner
        local before = spawner.fillTypeIdToPallet[5]
        PalletDepotSpawn.request(hub, 5, 2500, 2, 2)
        local q = spawner.queue
        return q[1].pallet.filename, q[1].pallet.palletDepotCapacity, q[2].farmId, spawner.fillTypeIdToPallet[5] == before
    """)
    eq(r[:3], ("/mods/FS25_PalletDepot/vehicles/depotPallet2500.xml", 2500, 2),
       "SPAWN-012 the own pallet of the chosen size, for the chosen farm")
    eq(r[3], True, "SPAWN-012 the spawner's table is as before afterwards")


@test
def filling():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        PalletDepotSpawn.request(hub, 5, 5000, 2, 7)
        hub.palletSpawner:run()
        local s = hub.palletSpawner.spawned
        return #s, s[1].emptied, s[1].fill, s[1].fillType, s[6].fill, s[7].fill, hub.storage.fillLevels[5], s[7].deleted
    """)
    eq(r[:4], (7, 1, 5000, 5), "SPAWN-020 each pallet is emptied, then filled with the product up to its capacity")
    eq(r[4:6], (5000, 987), "SPAWN-020 the last takes what is left")
    eq(r[6:], (0, False), "SPAWN-020 exactly that much is taken from the stock")


@test
def no_empty_pallets_left():
    g = game()
    r = g.run("""
        local hub = hubPoint({[5] = 10000})
        PalletDepotSpawn.request(hub, 5, 5000, 1, 2, true)
        hub.storage.fillLevels[5] = 7000                       -- sold meanwhile
        hub.palletSpawner:run()
        local s = hub.palletSpawner.spawned
        local a = {s[1].fill, s[1].deleted, s[2].fill, s[2].deleted, hub.storage.fillLevels[5]}
        local other = hubPoint({[5] = 3000})
        PalletDepotSpawn.request(other, 5, 1000, 1, 3)
        other.storage.fillLevels[5] = 1000
        other.palletSpawner:run()
        local t = other.palletSpawner.spawned
        return a[1], a[2], a[3], a[4], a[5], t[1].fill, t[2].fill, t[2].deleted, t[3].deleted
    """)
    eq(r[:5], (5000, False, 0, True, 2000), "SPAWN-021 full only: a pallet the stock can no longer fill is removed")
    eq(r[5:], (1000, 0, True, True), "SPAWN-021 a pallet that got nothing is removed")


@test
def result_messages():
    g = game()
    r = g.run("""
        local hub = hubPoint({[5] = 1500})
        hub.palletSpawner.space = 1
        PalletDepotSpawn.request(hub, 5, 1000, 1, 50)
        hub.palletSpawner:run()
        local a = shallowCopy(NOTIFICATIONS)
        NOTIFICATIONS = {}
        local h2 = hubPoint({[5] = 5000})
        PalletDepotSpawn.request(h2, 5, 1000, 1, 2)
        h2.palletSpawner:run(PalletSpawner.PALLET_LIMITED_REACHED)
        local limit = shallowCopy(NOTIFICATIONS)
        NOTIFICATIONS = {}
        PalletDepotSpawn.request(h2, 5, 1000, 1, 2)
        h2.palletSpawner:run(PalletSpawner.RESULT_ERROR_LOADING_PALLET)
        return a[1].kind, a[1].text, a[2].kind, a[2].text, #limit, limit[1].kind, limit[1].text, NOTIFICATIONS[1].text, #NOTIFICATIONS
    """)
    eq(r[:2], ("OK", "1 pallet of Carrot bags (1,000 L) spawned at Hub"), "SPAWN-030 what came out: one pallet")
    eq(r[2:4], ("CRITICAL", "Hub: no free space at the pickup lanes for Carrot bags"), "SPAWN-030 no free space, critical")
    eq(r[4:7], (1, "CRITICAL", "Pallet limit reached: no more pallets can be spawned"), "SPAWN-030 the pallet limit, once")
    eq(r[7:], ("Carrot bags: the pallet could not be loaded", 1), "SPAWN-030 a pallet that could not be loaded")
    r = game().run("""
        local hub = hubPoint({[5] = 3000})
        PalletDepotSpawn.request(hub, 5, 1000, 1, 2)
        hub.palletSpawner:run()
        return NOTIFICATIONS[1].kind, NOTIFICATIONS[1].text, #NOTIFICATIONS
    """)
    eq(r, ("OK", "2 pallets of Carrot bags (2,000 L) spawned at Hub", 1), "SPAWN-030 what came out: pallets")


@test
def result_to_the_player_or_callback():
    g = game()
    r = g.run("""
        local hub = hubPoint({[5] = 3500})
        local player = newConnection(false)
        PalletDepotSpawn.spawn(hub, 5, 1000, 1, 4, false, player)
        hub.palletSpawner:run()
        local e = player.sent[1]
        local hostShown = #NOTIFICATIONS
        local _, kinds = roundTrip(e, SERVER_CONNECTION)
        local shown = NOTIFICATIONS[1]
        NOTIFICATIONS = {}
        local got
        local h2 = hubPoint({[5] = 3000})
        local queued = PalletDepotSpawn.spawn(h2, 5, 1000, 1, 3, true, nil, function(code, spawned) got = {code, spawned} end)
        h2.palletSpawner:run()
        -- big results on the wire
        local big = PalletDepotSpawnResultEvent.new(hub, 5, 0, 300, 1234.6)
        STREAM = {}
        big:writeStream("s", player)
        local spawnedWire, litersWire = STREAM[4].value, STREAM[5].value
        return e.code, e.spawned, e.liters, hostShown, kinds, shown.text, queued, got[1], got[2], #NOTIFICATIONS, spawnedWire, litersWire
    """)
    eq(r[:4], (0, 4, 3500, 0), "SPAWN-031 the player who asked gets a result event; nothing shown on the server")
    eq(r[4], "node UIntN UInt8 UInt8 Int32", "SPAWN-031 production point, fill type, code, pallets, liters")
    eq(r[5], "4 pallets of Carrot bags (3,500 L) spawned at Hub", "SPAWN-031 shown on the player's game")
    eq(r[6:10], (True, 0, 3, 0), "SPAWN-031 a callback gets code and pallets, and no message is shown")
    eq(r[10:], (255, 1235), "SPAWN-031 at most 255 pallets, liters rounded")


@test
def spawn_event():
    g = game()
    r = g.run("""
        local hub = hubPoint({[5] = 9000})
        hub.farm = 2
        local fromClient = newConnection(false)
        local e = PalletDepotSpawnEvent.new(hub, 5, 1000, 2, 300, true)
        STREAM = {}
        e:writeStream("s", fromClient)
        local kinds = streamKinds()
        local bits = {STREAM[2].bits, STREAM[4].bits}
        local count = STREAM[5].value
        PERMISSION = false
        roundTrip(PalletDepotSpawnEvent.new(hub, 5, 1000, 2, 3, true), fromClient)
        local denied = #hub.palletSpawner.queue
        PERMISSION = true
        roundTrip(PalletDepotSpawnEvent.new(hub, 5, 1000, 2, 3, true), SERVER_CONNECTION)   -- a client ignores it
        local ignored = #hub.palletSpawner.queue
        roundTrip(PalletDepotSpawnEvent.new(hub, 5, 1000, 2, 3, true), fromClient)
        hub.palletSpawner:run()
        return kinds, bits[1], bits[2], count, denied, PERMISSION_CALLS[1].farmId, ignored, #hub.palletSpawner.spawned,
            fromClient.sent[1].spawned
    """)
    eq(r[0], "node UIntN UInt16 UIntN UInt8 Bool", "SPAWN-040 production point, fill type, size, farm, number, full only")
    eq(r[1:4], (10, 4, 255), "SPAWN-040 the game's fill type and farm id bits; at most 255 pallets")
    eq(r[4:6], (0, 2), "SPAWN-040 not carried out without the right to manage the building's farm")
    eq(r[6], 0, "SPAWN-040 a client ignores it")
    eq(r[7:], (3, 3), "SPAWN-040 carried out with it, the result to that player")
