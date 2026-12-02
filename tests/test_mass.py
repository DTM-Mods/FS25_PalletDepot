"""docs/specs/mass.md: the 400 kg weight cap and the pallet capacity."""
from harness import Game, check, eq, test

SETUP = """
    addFillType(5, "BUTTER", "Butter", "/data/butterPallet.xml")
    hub = newProductionPoint({hub = true, products = {{fillType = 5, level = 20000}}})
    factory = newProductionPoint({products = {{fillType = 5, level = 20000}}})
    function vehicle(file, capacity)
        return {configFileName = file or "/data/butterPallet.xml", maxComponentMass = 99,
            spec_pallet = {fillUnitIndex = 1},
            spec_fillUnit = {fillUnits = {{capacity = capacity or 1000, fillLevel = 0, supportedFillTypes = {}}}}}
    end
    function finish(spawner, entry, v)
        spawner.currentObjectToSpawn = {pallet = entry}
        PalletSpawner.onFinishLoadingPallet(spawner, {v}, 1)
        return v
    end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def everything_a_hub_spawns_is_capped():
    g = game()
    r = g.run("""
        local v = finish(hub.palletSpawner, {filename = "/data/butterPallet.xml"}, vehicle())
        local u = v.spec_fillUnit.fillUnits[1]
        return v.maxComponentMass, v.palletDepotMaxMass, u.ignoreFillLimit, hub.palletSpawner.capWhenFilled, u.capacity,
            hub.palletSpawner.gameFinished
    """)
    eq(r[:3], (0.4, 400, True), "MASS-001 a hub's pallet: 400 kg cap (0.4 t), fill limit ignored")
    eq(r[3], 0.4, "MASS-001 capped before the spawner fills it")
    eq(r[4], 1000, "MASS-002 an unsized pallet keeps its capacity")
    eq(r[5], 1, "MASS-001 the game's own handling still runs")


@test
def sized_pallets_anywhere_and_nothing_else():
    g = game()
    r = g.run("""
        local sized = finish(factory.palletSpawner, {filename = "/x.xml", palletDepotCapacity = 2500}, vehicle(nil, 1000))
        local plain = finish(factory.palletSpawner, {filename = "/data/butterPallet.xml"}, vehicle())
        local sent = #SERVER.broadcasts
        becomeClient()
        local client = finish(hub.palletSpawner, {filename = "/x.xml", palletDepotCapacity = 2500}, vehicle())
        return sized.maxComponentMass, sized.spec_fillUnit.fillUnits[1].capacity, sized.palletDepotCapacity,
            sized.palletDepotVisualCapacity, plain.maxComponentMass, plain.palletDepotMaxMass, sent,
            client.maxComponentMass, client.spec_fillUnit.fillUnits[1].capacity
    """)
    eq(r[0], 0.4, "MASS-001 a sized pallet at any production is capped")
    eq(r[1:4], (2500, 2500, 1000), "MASS-002 it gets the size as capacity; its own capacity is its look capacity")
    eq(r[4:7], (99, None, 1), "MASS-001 other spawns are not changed (one event only)")
    eq(r[7:], (99, 1000), "MASS-001 clients change nothing")


@test
def players_are_told():
    g = game()
    r = g.run("""
        local v = finish(factory.palletSpawner, {filename = "/x.xml", palletDepotCapacity = 5000}, vehicle(nil, 1000))
        local b = SERVER.broadcasts[1]
        local copy = vehicle(nil, 1000)
        STREAM = {}
        b.event:writeStream("s", SERVER_CONNECTION)
        local kinds = streamKinds()
        STREAM[1].value = copy        -- the node id resolves to the client's copy
        PalletDepotPalletMassEvent.emptyNew():readStream("s", SERVER_CONNECTION)
        return b.event.vehicle == v, b.event.kg, b.event.liters, kinds, copy.maxComponentMass,
            copy.spec_fillUnit.fillUnits[1].capacity, copy.spec_fillUnit.fillUnits[1].ignoreFillLimit,
            logCount("pallet /data/butterPallet.xml capped at 400 kg, 5000 L")
    """)
    eq(r[:3], (True, 400, 5000), "MASS-003 the event carries the vehicle, the cap and the capacity")
    eq(r[3], "node UInt16 Int32", "MASS-003 cap as UInt16, capacity as Int32")
    eq(r[4:7], (0.4, 5000, True), "MASS-003 a player's game applies the capacity and the cap")
    eq(r[7], 1, "MASS-003 the log names the pallet, the cap and the capacity")


@test
def every_weight_update_keeps_the_cap():
    g = game()
    r = g.run("""
        local v = vehicle()
        PalletDepotPalletMass.apply(v, 400)
        v.maxComponentMass = 5                 -- something reset it
        Vehicle.updateMass(v)
        local other = vehicle()
        Vehicle.updateMass(other)
        return v.massSeenMax, other.massSeenMax
    """)
    eq(r, (0.4, 99), "MASS-010 the cap is put back before the weight is worked out; uncapped vehicles unchanged")


@test
def nothing_for_zero_or_no_vehicle():
    g = game()
    r = g.run("""
        local v = vehicle()
        PalletDepotPalletMass.apply(v, 0)
        PalletDepotPalletMass.apply(v, -1)
        PalletDepotPalletMass.apply(nil, 400)
        PalletDepotPalletMass.applyCapacity(v, 0)
        PalletDepotPalletMass.applyCapacity(nil, 1000)
        return v.maxComponentMass, v.palletDepotMaxMass, v.spec_fillUnit.fillUnits[1].capacity, v.palletDepotCapacity
    """)
    eq(r, (99, None, 1000, None), "MASS-011 a cap or capacity of 0 or less, or no vehicle, changes nothing")


@test
def join_data():
    g = game()
    r = g.run("""
        local capped, plain = vehicle(), vehicle()
        PalletDepotPalletMass.apply(capped, 400)
        STREAM = {}
        Vehicle.writeStream(capped, "s", newConnection(false))
        local k1 = streamKinds()
        local copy = vehicle()
        Vehicle.readStream(copy, "s", SERVER_CONNECTION)
        STREAM = {}
        Vehicle.writeStream(plain, "s", newConnection(false))
        local k2 = streamKinds()
        local plainCopy = vehicle()
        Vehicle.readStream(plainCopy, "s", SERVER_CONNECTION)
        return k1, copy.maxComponentMass, k2, plainCopy.maxComponentMass, #STREAM
    """)
    eq(r[:2], ("Bool UInt16", 0.4), "MASS-020 a capped vehicle: flag and cap; the joining player applies it")
    eq(r[2:], ("Bool", 99, 0), "MASS-020 an uncapped vehicle: the flag only")


@test
def capacity_before_fill_levels():
    g = game()
    r = g.run("""
        local v = vehicle(nil, 1000)
        PalletDepotPalletMass.applyCapacity(v, 5000)
        STREAM = {}
        FillUnit.onWriteStream(v, "s", newConnection(false))      -- the server writes for a client
        local kinds = streamKinds()
        local copy = vehicle(nil, 1000)
        FillUnit.onReadStream(copy, "s", SERVER_CONNECTION)
        local plain = vehicle()
        STREAM = {}
        FillUnit.onWriteStream(plain, "s", newConnection(false))
        local plainKinds = streamKinds()
        STREAM = {}
        FillUnit.onWriteStream(v, "s", SERVER_CONNECTION)          -- a client's side: only the game's data
        local clientKinds = streamKinds()
        return kinds, copy.capacityWhenLevelsRead, copy.spec_fillUnit.fillUnits[1].capacity, plainKinds, clientKinds
    """)
    eq(r[0], "Bool Int32 UInt16", "MASS-021 flag and capacity before the game's fill levels")
    eq(r[1:3], (5000, 5000), "MASS-021 the joining player has the capacity before the liters are read")
    eq(r[3], "Bool UInt16", "MASS-021 without an own capacity only the flag")
    eq(r[4], "UInt16", "MASS-021 only the server writes it")


@test
def savegame():
    g = game()
    r = g.run("""
        local v = vehicle(nil, 1000)
        PalletDepotPalletMass.applyCapacity(v, 2500)
        PalletDepotPalletMass.apply(v, 400)
        local xml = newSaveXML()
        Vehicle.saveToXMLFile(v, xml, "vehicles.vehicle(3)")
        local values = xmlValues(xml.handle)
        Vehicle.saveToXMLFile(v, {}, "vehicles.vehicle(4)")      -- no handle: nothing
        local function load(values)
            local h = newSaveXML()
            for k, val in pairs(values) do xmlValues(h.handle)[k] = val end
            local w = vehicle(nil, 1000)
            FillUnit.onLoad(w, {xmlFile = h, key = "v"})
            return w
        end
        local both = load({["v#palletDepotCapacity"] = 2500, ["v#palletDepotMaxMass"] = 200})
        local capOnly = load({["v#palletDepotMaxMass"] = 200})
        local capacityOnly = load({["v#palletDepotCapacity"] = 5000})
        local neither = load({})
        local noSave = vehicle()
        FillUnit.onLoad(noSave, nil)
        return values["vehicles.vehicle(3)#palletDepotMaxMass"], values["vehicles.vehicle(3)#palletDepotCapacity"],
            both.spec_fillUnit.fillUnits[1].capacity, both.maxComponentMass, capOnly.maxComponentMass,
            capOnly.spec_fillUnit.fillUnits[1].capacity, capacityOnly.maxComponentMass, capacityOnly.spec_fillUnit.fillUnits[1].capacity,
            neither.maxComponentMass, noSave.maxComponentMass
    """)
    eq(r[:2], (400, 2500), "MASS-030 cap and capacity saved on the vehicle's entry")
    eq(r[2:4], (2500, 0.4), "MASS-031 a saved capacity is applied on load, with today's 400 kg cap (not the saved 200)")
    eq(r[4:6], (0.4, 1000), "MASS-031 a saved cap alone gives today's cap")
    eq(r[6:8], (0.4, 5000), "MASS-031 a saved capacity alone (old uncapped save) gets the cap too")
    eq(r[8:], (99, 99), "MASS-031 nothing saved, or no savegame: nothing changes")


@test
def goods_counted_against_look_capacity():
    g = game()
    r = g.run("""
        local legacy = vehicle("/data/butterPallet.xml", 1000)
        PalletDepotPalletMass.applyCapacity(legacy, 5000)
        PALLET_LEVEL_CHANGED = {}
        Pallet.onFillUnitFillLevelChanged(legacy, 1)
        local during, after = PALLET_LEVEL_CHANGED[1], legacy.spec_fillUnit.fillUnits[1].capacity
        local own = vehicle("/mods/FS25_PalletDepot/vehicles/depotPallet1000.xml", 1000)
        PalletDepotPalletMass.applyCapacity(own, 5000)
        own.spec_pallet.contents = nil
        Pallet.onFillUnitFillLevelChanged(own, 1)
        local ownDuring = PALLET_LEVEL_CHANGED[2]
        local plain = vehicle("/data/butterPallet.xml", 800)
        Pallet.onFillUnitFillLevelChanged(plain, 1)
        local plainDuring = PALLET_LEVEL_CHANGED[3]
        PALLET_COUNT_FAILS = true
        local ok = pcall(Pallet.onFillUnitFillLevelChanged, legacy, 1)
        local stuck = legacy.spec_fillUnit.fillUnits[1].capacity
        PALLET_COUNT_FAILS = false
        Pallet.onFillUnitFillLevelChanged(legacy, 1)
        return during, after, ownDuring, plainDuring, ok, stuck, legacy.spec_fillUnit.fillUnits[1].capacity, PALLET_LEVEL_CHANGED[5]
    """)
    eq(r[:2], (1000, 5000), "MASS-040 a resized product pallet counts its goods against its look capacity, then has its real one")
    eq(r[2:4], (5000, 800), "MASS-040 own pallets and pallets without a changed capacity count the game's way")
    eq(r[4:6], (False, 1000), "MASS-040 an error in the count leaves the look capacity")
    eq(r[6:], (5000, 1000), "MASS-040 the next count puts the real capacity back first")
