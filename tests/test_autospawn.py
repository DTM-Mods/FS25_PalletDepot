"""docs/specs/autospawn.md: Auto spawn (PalletDepotAutoSpawn)."""
from harness import Game, eq, test

SETUP = """
    addFillType(5, "CARROTBAG", "Carrot bags", "/data/carrotPallet.xml")
    addFillType(6, "CHEESE", "Cheese", nil)
    addFillType(7, "FLOUR", "Flour", "/data/flourPallet.xml")
    function hubPoint(levels, farm)
        return newProductionPoint({hub = true, farm = farm or 1, products = {{fillType = 5}, {fillType = 6}, {fillType = 7}},
            levels = levels or {[5] = 3000, [6] = 12000, [7] = 6000}})
    end
    function on(farm) PalletDepotAutoSpawn.requestOn(farm or 1, true) end
    function tick(pp, ft) PalletDepotAutoSpawn.request(pp, ft, true) end
    function check(t) if t then g_currentMission.time = t end PalletDepotAutoSpawn.check() end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def only_hubs_and_output_unchanged():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        local factory = newProductionPoint({products = {{fillType = 5}}})
        local noSpawner = newProductionPoint({hub = true, spawner = false, products = {{fillType = 5}}})
        local noStorage = newProductionPoint({hub = true, storage = false, products = {{fillType = 5}}})
        local mode = hub:getOutputDistributionMode(6)
        hub:setOutputDistributionMode(7, ProductionPoint.OUTPUT_MODE.DIRECT_SELL)
        tick(hub, 6)
        tick(hub, 7)
        return PalletDepotAutoSpawn.canTick(hub), PalletDepotAutoSpawn.canTick(factory), PalletDepotAutoSpawn.canTick(noSpawner),
            PalletDepotAutoSpawn.canTick(noStorage), PalletDepotAutoSpawn.canTick(nil),
            hub:getOutputDistributionMode(6) == mode, hub:getOutputDistributionMode(7), PalletDepotStoring.data[hub],
            PalletDepotAutoSpawn.isTicked(hub, 6)
    """)
    eq(r[:5], (True, False, False, False, False), "AUTO-001 only hubs with spawner and storage can be ticked")
    eq(r[5:8], (True, 1, None), "AUTO-001 a tick does not change the product's output")
    eq(r[8], True, "AUTO-001 the tick is set")


@test
def the_switch():
    g = game()
    r = g.run("""
        local default = PalletDepotAutoSpawn.isOn(1)
        local s = PalletDepotAutoManager.defaultSettings()
        s.lowThreshold = 25
        PalletDepotAutoManager.requestSettings(1, s)
        on(1)
        local e = SERVER.broadcasts[2].event
        PalletDepotAutoSpawn.requestOn(1, false)
        return default, e.settings.autoSpawn, e.settings.lowThreshold, PalletDepotAutoSpawn.isOn(1),
            PalletDepotAutoManager.getSettings(1).lowThreshold
    """)
    eq(r[0], False, "AUTO-002 off by default")
    eq(r[1:3], (True, 25), "AUTO-002 switching it keeps the farm's other settings and goes as a farm setting")
    eq(r[3:], (False, 25), "AUTO-002 switched off again")


@test
def spawning_rounds():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        tick(hub, 6)
        tick(hub, 7)
        check()
        local off = #hub.palletSpawner.queue
        on(1)
        PalletDepotAutoSpawn:update(999)
        local early = #hub.palletSpawner.queue
        PalletDepotAutoSpawn:update(1)
        local q = hub.palletSpawner.queue
        local first = {#q, q[1].fillType, q[1].farmId, q[1].pallet.palletDepotCapacity}
        check()
        local busy = #q
        local big = hubPoint({[5] = 0, [6] = 200000, [7] = 0})
        tick(big, 6)
        check()
        return off, early, first[1], first[2], first[3], first[4], busy, #big.palletSpawner.queue
    """)
    eq(r[0], 0, "AUTO-010 nothing while AUTO SPAWN is off")
    eq(r[1], 0, "AUTO-010 checked every second")
    eq(r[2:6], (2, 6, 1, 5000), "AUTO-010 the first ticked product in line order with 5,000 L: full 5,000 L pallets "
       "for the hub's farm (carrot bags are not ticked)")
    eq(r[6], 2, "AUTO-010 nothing else at that hub until the round is over")
    eq(r[7], 20, "AUTO-010 at most 20 pallets per round")


@test
def not_for_spectators_or_clients():
    g = game()
    r = g.run("""
        local hub = hubPoint(nil, 0)
        tick(hub, 6)
        on(0)
        check()
        local spectator = #hub.palletSpawner.queue
        local h2 = hubPoint()
        tick(h2, 6)
        on(1)
        becomeClient()
        PalletDepotAutoSpawn:update(5000)
        return spectator, #h2.palletSpawner.queue
    """)
    eq(r, (0, 0), "AUTO-010 only for a real farm, only on the server")


@test
def after_a_round():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        tick(hub, 6)
        on(1)
        check(1000)
        hub.palletSpawner:run()
        local started = PalletDepotAutoSpawn.started[hub][6]
        local free = PalletDepotAutoSpawn.busy[hub]
        -- lanes full: nothing comes out, wait 8 s
        hub.storage.fillLevels[6] = 12000
        check(2000)
        hub.palletSpawner.space = 0
        hub.palletSpawner:run()
        local waitUntil = PalletDepotAutoSpawn.waitUntil[hub]
        check(9999)
        local waiting = #hub.palletSpawner.queue
        check(10000)
        local again = #hub.palletSpawner.queue
        -- a request that cannot be queued (the farm no longer exists): wait too
        local lost = hubPoint(nil, 3)
        tick(lost, 6)
        PalletDepotAutoSpawn.requestOn(3, true)
        check(20000)
        return started, free, waitUntil, waiting, again, PalletDepotAutoSpawn.waitUntil[lost], PalletDepotAutoSpawn.busy[lost]
    """)
    eq(r[:2], (True, None), "AUTO-011 a round that put out pallets marks the product as started")
    eq(r[2:5], (10000, 0, 2), "AUTO-011 a round that put out none waits 8 seconds")
    eq(r[5:], (28000, None), "AUTO-011 a request that could not be queued waits 8 seconds")


@test
def done_products_lose_their_tick():
    g = game()
    r = g.run("""
        local hub = hubPoint({[5] = 3000, [6] = 7000, [7] = 6000})
        tick(hub, 5)                    -- never had a full pallet
        tick(hub, 6)
        tick(hub, 7)
        on(1)
        check(1000)
        hub.palletSpawner:run()         -- one cheese pallet, 2,000 L left
        SERVER.broadcasts = {}
        check(2000)
        local untick = SERVER.broadcasts[1].event
        local q = hub.palletSpawner.queue
        return PalletDepotAutoSpawn.isTicked(hub, 6), untick.fillTypeIndex, untick.ticked, q[1].fillType,
            PalletDepotAutoSpawn.isTicked(hub, 5), hub.storage.fillLevels[6]
    """)
    eq(r[:3], (False, 6, False), "AUTO-012 a started product below 5,000 L loses its tick, sent like a player's change")
    eq(r[3], 7, "AUTO-012 the next ticked product follows")
    eq(r[4], True, "AUTO-012 a product that never had a full pallet keeps its tick")


@test
def changes_events_and_join():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        hub.farm = 2
        tick(hub, 6)
        local b = SERVER.broadcasts[1].event
        local fromClient = newConnection(false)
        PERMISSION = false
        local _, kinds = roundTrip(PalletDepotAutoSpawnEvent.new(hub, 7, true), fromClient)
        local denied = PalletDepotAutoSpawn.isTicked(hub, 7)
        PERMISSION = true
        roundTrip(PalletDepotAutoSpawnEvent.new(hub, 7, true), fromClient)
        local relay = SERVER.broadcasts[#SERVER.broadcasts]
        roundTrip(PalletDepotAutoSpawnEvent.new(hub, 9, true), fromClient)            -- not an output
        local factory = newProductionPoint({products = {{fillType = 5}}})
        roundTrip(PalletDepotAutoSpawnEvent.new(factory, 5, true), SERVER_CONNECTION) -- not a hub
        STREAM = {}
        PalletDepotAutoSpawn.writeStream(hub, "s", newConnection(false))
        local joinKinds, count = streamKinds(), STREAM[1].value
        PalletDepotAutoSpawn.data = {}
        PalletDepotAutoSpawn.readStream(hub, "s", SERVER_CONNECTION)
        becomeClient()
        PalletDepotAutoSpawn.request(hub, 5, true)
        local sent = SERVER_CONNECTION.sent[1]
        return b.fillTypeIndex, b.ticked, kinds, denied, PERMISSION_CALLS[1].farmId, PalletDepotAutoSpawn.isTicked(hub, 7),
            relay.ignore == fromClient, PalletDepotAutoSpawn.isTicked(hub, 9), PalletDepotAutoSpawn.data[factory], joinKinds, count,
            PalletDepotAutoSpawn.isTicked(hub, 6), sent.fillTypeIndex, PalletDepotAutoSpawn.isTicked(hub, 5)
    """)
    eq(r[:2], (6, True), "AUTO-020 the server applies a tick and sends it to every player")
    eq(r[2], "node UIntN Bool", "AUTO-020 production point, fill type and flag")
    eq(r[3:5], (False, 2), "AUTO-020 not applied without the right to manage the building's farm")
    eq(r[5:7], (True, True), "AUTO-020 applied and sent to every other player")
    eq(r[7:9], (False, None), "AUTO-020 products that are not outputs and buildings that are not hubs are ignored")
    eq(r[9:12], ("UInt16 UIntN UIntN", 2, True), "AUTO-021 a joining player gets the count and the fill types")
    eq(r[12:], (5, True), "AUTO-020 a client applies at once and sends to the server")


@test
def savegame_and_delete():
    g = game()
    r = g.run("""
        local hub = hubPoint()
        hub.owningPlaceable.uniqueId = "hubA"
        local quiet = hubPoint()
        quiet.owningPlaceable.uniqueId = "hubB"
        tick(hub, 6)
        tick(hub, 7)
        tick(quiet, 6)
        PalletDepotAutoSpawn.request(quiet, 6, false)
        FSBaseMission.saveSavegame(g_currentMission)
        local file = XML_FILES["/savegame1/palletDepotAutoSpawn.xml"]
        local names = {file["palletDepotAutoSpawn.production(0).product(0)#fillType"], file["palletDepotAutoSpawn.production(0).product(1)#fillType"]}
        table.sort(names)
        local placeable, second = file["palletDepotAutoSpawn.production(0)#placeable"], file["palletDepotAutoSpawn.production(1)#placeable"]
        PalletDepotAutoSpawn.data = {}
        file["palletDepotAutoSpawn.production(0).product(2)#fillType"] = "GONE"
        file["palletDepotAutoSpawn.production(1)#placeable"] = "sold"
        file["palletDepotAutoSpawn.production(1).product(0)#fillType"] = "CHEESE"
        local factory = newProductionPoint({uniqueId = "factoryC", products = {{fillType = 6}}})
        file["palletDepotAutoSpawn.production(2)#placeable"] = "factoryC"
        file["palletDepotAutoSpawn.production(2).product(0)#fillType"] = "CHEESE"
        Mission00.onStartMission(g_currentMission)
        local loaded = PalletDepotAutoSpawn.isTicked(hub, 6) and PalletDepotAutoSpawn.isTicked(hub, 7)
        PalletDepotAutoSpawn.busy[hub], PalletDepotAutoSpawn.waitUntil[hub], PalletDepotAutoSpawn.started[hub] = true, 5, {}
        ProductionPoint.delete(hub)
        return placeable, names[1], names[2], second, loaded, PalletDepotAutoSpawn.data[factory],
            PalletDepotAutoSpawn.data[hub], PalletDepotAutoSpawn.busy[hub], PalletDepotAutoSpawn.waitUntil[hub], PalletDepotAutoSpawn.started[hub]
    """)
    eq(r[:4], ("hubA", "CHEESE", "FLOUR", None), "AUTO-022 saved by unique id and fill type name; only buildings with ticks")
    eq(r[4:6], (True, None), "AUTO-022 read back for hubs only")
    eq(r[6:], (None, None, None, None), "AUTO-023 a removed production point forgets its ticks and spawning state")
