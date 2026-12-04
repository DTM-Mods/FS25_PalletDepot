"""docs/specs/pallets.md: the own pallets (XML) and the per-production pallet setting (PalletDepotPallets)."""
import xml.etree.ElementTree as ET

from harness import ROOT, Game, check, close, eq, test
from test_hubs import check_mappings

SIZES = {1000: (0.364, 1, 600), 2500: (0.804, 3, 1000), 5000: (1.464, 6, 1500)}


def pallet(size):
    return ET.parse(ROOT / ("vehicles/depotPallet%d.xml" % size)).getroot()


def unit_of(root):
    return root.find("fillUnit/fillUnitConfigurations/fillUnitConfiguration/fillUnits/fillUnit")


@test
def pallet_models():
    texts = {t.get("name"): t.findtext("en") for t in ET.parse(ROOT / "modDesc.xml").getroot().findall("l10n/text")}
    for size, (height, layers, price) in SIZES.items():
        root = pallet(size)
        eq(root.get("type"), "pallet", "PAL-001 vehicle type pallet")
        eq(int(unit_of(root).get("capacity")), size, "PAL-001 capacity %d" % size)
        s = root.find("base/size")
        eq((float(s.get("width")), float(s.get("length"))), (1.2, 0.8), "PAL-001 1.20 x 0.80 m base")
        close(float(s.get("height")), height, "PAL-001 full height of the %d L pallet" % size)
        eq(len(root.findall("pallet/content/object")), layers, "PAL-001 goods layers of the %d L pallet" % size)
        sd = root.find("storeData")
        eq(texts[sd.findtext("name").replace("$l10n_", "")], "Own pallet (%s L)" % format(size, ","), "PAL-002 name")
        eq(int(sd.findtext("price")), price, "PAL-002 price")
        eq((sd.findtext("category"), sd.findtext("brand")), ("pallets", "NONE"), "PAL-002 category and brand")
        eq((sd.findtext("showInStore"), sd.findtext("canBeSold")), ("false", "false"), "PAL-002 not in the shop, not sellable")
        check((ROOT / sd.findtext("image")).is_file(), "PAL-002 the shop picture exists")


@test
def pallet_mass_and_fill():
    hub_products = set()
    for rel in ("placeables/depot_food.xml", "placeables/depot_goods.xml"):
        hub_products |= {o.get("fillType") for o in ET.parse(ROOT / rel).getroot().findall(
            "productionPoint/productions/production/outputs/output")}
    for size in SIZES:
        root = pallet(size)
        components = root.find("base/components")
        eq(components.get("maxMass"), "400", "PAL-003 at most 400 kg")
        eq(components.find("component").get("mass"), "60", "PAL-003 60 kg empty")
        unit = unit_of(root)
        eq((unit.get("ignoreFillLimit"), unit.get("startFillLevel"), unit.get("unitTextOverride")),
           ("true", "0", "$l10n_unit_literShort"), "PAL-003 ignores the fill limit, starts empty, liters")
        eq(root.find("fillUnit/fillUnitConfigurations/fillUnitConfiguration/fillUnits").get("removeVehicleIfEmpty"),
           "true", "PAL-003 removed when empty")
        missing = hub_products - set(unit.get("fillTypes").split())
        eq(sorted(missing), [], "PAL-003 every product of both hubs is supported")


@test
def pallet_collision_animation():
    for size in SIZES:
        root = pallet(size)
        anim = root.find("animations/animation")
        eq(anim.get("name"), "fillAnimation", "PAL-004 the fill animation")
        part = anim.find("part")
        eq((part.get("node"), part.get("startScale"), part.get("endScale")),
           ("contentCollision", "1 0.001 1", "1 1 1"), "PAL-004 the collision scales in height from 0.001 to 1")
        level = unit_of(root).find("fillLevelAnimation")
        eq((level.get("name"), level.get("resetOnEmpty")), ("fillAnimation", "true"), "PAL-004 driven by the fill level")
        eq(root.find("tensionBeltObject/meshNodes/meshNode").get("node"), "contentCollision", "PAL-004 tension belt mesh")
        eq(root.find("dynamicMount").get("triggerNode"), "dynamicMountTrigger", "PAL-004 dynamic mount trigger")


@test
def pallet_mappings():
    for size in SIZES:
        mappings = check_mappings("vehicles/depotPallet%d.xml" % size, "vehicles/depotPallet%d.i3d" % size, "PAL-005")
        eq(len(mappings), 3 + SIZES[size][1], "PAL-005 every mapping of the %d L pallet checked" % size)


@test
def pallet_base_flags():
    for size in SIZES:
        base = pallet(size).find("base")
        eq((base.findtext("canBeReset"), base.findtext("showInVehicleMenu"), base.find("mapHotspot").get("available"),
            base.find("input").get("allowed"), base.findtext("typeDesc")),
           ("false", "false", "false", "false", "$l10n_typeDesc_pallet"), "PAL-006 base flags")


SETUP = """
    addFillType(5, "CARROTBAG", "Carrot bags", "/data/carrotPallet.xml")
    addFillType(6, "CHEESE", "Cheese", nil)
    addFillType(7, "FLOUR", "Flour", "/data/flourPallet.xml")
    OWN = "/mods/FS25_PalletDepot/vehicles/depotPallet%d.xml"
    function hubPoint() return newProductionPoint({hub = true, products = {{fillType = 5, level = 9000}, {fillType = 6, level = 400}, {fillType = 7, level = 0}}}) end
    function factoryPoint() return newProductionPoint({products = {{fillType = 5, level = 9000}, {fillType = 7, level = 0}}}) end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def own_pallet_recognized():
    g = game()
    r = g.run("""
        local f = PalletDepotPallets.isOwnPallet
        return f(OWN:format(1000)), f(OWN:format(2500)), f(OWN:format(5000)), f("/mods/FS25_Other/vehicles/depotPallet2500.xml"),
            f("/mods/FS25_PalletDepot/vehicles/plankCargoMaterial.i3d"), f(nil)
    """)
    eq(r, (True, True, True, False, False, False), "PAL-010 own pallets by mod name and pallet file")


@test
def own_pallet_takes_any_product():
    g = game()
    r = g.run("""
        local function vehicle(file)
            return {configFileName = file, spec_fillUnit = {fillUnits = {{supportedFillTypes = {}}, {supportedFillTypes = {}}}}}
        end
        local own, other = vehicle(OWN:format(2500)), vehicle("/data/carrotPallet.xml")
        FillUnit.onLoad(own, nil)
        FillUnit.onLoad(other, nil)
        local u = own.spec_fillUnit.fillUnits[2]
        return u.supportedFillTypes[5], u.supportedFillTypes[6], u.supportedFillTypes[7], u.supportedFillTypes[0], u.ignoreFillLimit,
            next(other.spec_fillUnit.fillUnits[1].supportedFillTypes), other.spec_fillUnit.fillUnits[1].ignoreFillLimit
    """)
    eq(r[:5], (True, True, True, None, True), "PAL-011 every known fill type but UNKNOWN, fill limit ignored")
    eq(r[5:], (None, None), "PAL-011 other vehicles are not changed")


@test
def setting_values():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local default = PalletDepotPallets.get(pp)
        local out = {}
        for _, size in ipairs({1000, 2500, 5000, 3000, -5}) do
            PalletDepotPallets.store(pp, size)
            out[#out + 1] = PalletDepotPallets.get(pp)
        end
        return default, unpack(out)
    """)
    eq(r, (0, 1000, 2500, 5000, 0, 0), "PAL-020 default 0; 1,000 / 2,500 / 5,000; anything else is 0")
    desc = [t for t in ET.parse(ROOT / "modDesc.xml").getroot().findall("l10n/text") if t.get("name") == "pdo_setPalletDesc"][0]
    for size in SIZES:
        check("{:,}".format(size) in desc.findtext("en"), "PAL-020 the setting's description names %d L" % size)
        check("{:,}".format(size).replace(",", ".") in desc.findtext("de"), "PAL-020 the German description names %d L" % size)


@test
def hub_spawns_on_own_pallets():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local spawner = pp.palletSpawner
        PalletDepotPallets.store(pp, 5000)
        local s5, s6 = spawner.fillTypeIdToPallet[5], spawner.fillTypeIdToPallet[6]
        local storedAll = next(pp.outputFillTypeIdsToPallets) == nil
        PalletDepotStoring.store(pp, 5, false)            -- carrot bags set to Spawning
        local o5 = pp.outputFillTypeIdsToPallets[5]
        return s5.filename, s5.capacity, s6.filename, storedAll, o5 == spawner.fillTypeIdToPallet[5], o5.palletDepotCapacity,
            pp.outputFillTypeIdsToPallets[6] == nil
    """)
    eq(r[:3], ("/mods/FS25_PalletDepot/vehicles/depotPallet5000.xml", 5000, "/mods/FS25_PalletDepot/vehicles/depotPallet5000.xml"),
       "PAL-021 every product of the hub (also one without a pallet of its own) on the own 5,000 L pallet")
    eq(r[3], True, "PAL-021 products set to Storing stay out of the automatic table")
    eq(r[4:6], (True, 5000), "PAL-021 a product that spawns by itself uses the same own pallet")
    eq(r[6], True, "PAL-021 the stored product stays out")


@test
def other_productions_keep_game_pallets():
    g = game()
    r = g.run("""
        local pp = factoryPoint()
        local game5 = pp.palletSpawner.fillTypeIdToPallet[5]
        PalletDepotPallets.store(pp, 5000)
        return pp.palletSpawner.fillTypeIdToPallet[5] == game5, pp.outputFillTypeIdsToPallets[5] == game5, game5.palletDepotCapacity
    """)
    eq(r, (True, True, None), "PAL-022 a production that is not a hub keeps the game's pallets")


@test
def originals_kept_and_restored():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local spawner = pp.palletSpawner
        local game5 = spawner.fillTypeIdToPallet[5]
        PalletDepotStoring.store(pp, 5, false)
        PalletDepotPallets.store(pp, 2500)
        local changed = spawner.fillTypeIdToPallet[5] ~= game5
        PalletDepotPallets.store(pp, 1000)
        PalletDepotPallets.store(pp, 0)
        return changed, spawner.fillTypeIdToPallet[5] == game5, pp.outputFillTypeIdsToPallets[5] == game5,
            spawner.fillTypeIdToPallet[6] == nil
    """)
    eq(r, (True, True, True, True), "PAL-023 size 0 gives back the original tables (copied before any change)")


@test
def sized_entry():
    g = game()
    r = g.run("""
        STORE_SIZES[OWN:format(2500)] = {width = 1.2, length = 0.8, height = 0.804}
        local pp = hubPoint()
        local a = PalletDepotPallets.getSizedPallet(pp, 5, 2500)
        local b = PalletDepotPallets.getSizedPallet(pp, 5, 2500)
        local c = PalletDepotPallets.getSizedPallet(pp, 6, 2500)
        local none = PalletDepotPallets.getSizedPallet(pp, 5, 3000)
        return a.filename, a.capacity, a.palletDepotCapacity, a.size.height, a == b, a ~= c, none
    """)
    eq(r[:4], ("/mods/FS25_PalletDepot/vehicles/depotPallet2500.xml", 2500, 2500, 0.804),
       "PAL-024 own model, capacity, palletDepotCapacity and store size")
    eq(r[4:], (True, True, None), "PAL-024 made once per spawner, size and product; no entry for other sizes")


@test
def loading_into_a_spawner():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local spawner = pp.palletSpawner
        local before = shallowCopy(spawner.fillTypeIdToPallet)
        local pallet = PalletDepotPallets.loadPallet(spawner, 1000)
        local same = true
        for k, v in pairs(spawner.fillTypeIdToPallet) do if before[k] ~= v then same = false end end
        for k, v in pairs(before) do if spawner.fillTypeIdToPallet[k] ~= v then same = false end end
        local other = newProductionPoint({hub = true, products = {{fillType = 5}}})
        LOAD_PALLET_FAILS = true
        local missing = PalletDepotPallets.loadPallet(other.palletSpawner, 1000)
        PalletDepotPallets.loadPallet(other.palletSpawner, 1000)
        return pallet.filename, same, missing, #other.palletSpawner.loads, other.palletSpawner.palletDepotPallets[1000]
    """)
    eq(r[0], "/mods/FS25_PalletDepot/vehicles/depotPallet1000.xml", "PAL-025 the own pallet is loaded")
    eq(r[1], True, "PAL-025 the spawner's table is as it was")
    eq(r[2:], (None, 1, False), "PAL-025 a pallet that cannot be loaded is remembered as missing")


@test
def product_picture_file():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        local f = PalletDepotPallets.getProductPalletFile
        local sized = f(pp, 5, 1000)
        local own = f(pp, 5)                      -- the production's own game pallet
        pp.palletDepotSpawnerPallets = {[7] = {filename = OWN:format(5000)}}
        local fillTypePallet = f(pp, 7)           -- own pallet in the table: skipped, the fill type's pallet
        -- product without any pallet: another production's, else a shop pallet
        addFillType(8, "WOOL", "Wool", nil)
        local elsewhere = newProductionPoint({products = {{fillType = 8}}})
        elsewhere.palletSpawner.fillTypeIdToPallet[8] = {filename = "/mods/Fed/woolPallet.xml"}
        local fromMap = f(pp, 8)
        elsewhere.palletSpawner.fillTypeIdToPallet[8] = {filename = "/x.xml", palletDepotCapacity = 5000}
        STORE_ITEMS = {{xmlFilename = "/data/woolBag.xml", categoryName = "BIGBAGS"}}
        VEHICLE_XML["/data/woolBag.xml"] = {["vehicle.fillUnit.fillUnitConfigurations.fillUnitConfiguration(0).fillUnits.fillUnit(0)#fillTypes"] = "WOOL"}
        local fromShop = f(pp, 8)
        return sized, own, fillTypePallet, fromMap, fromShop
    """)
    eq(r[0], "/mods/FS25_PalletDepot/vehicles/depotPallet1000.xml", "PAL-030 with a size: the own pallet")
    eq(r[1], "/data/carrotPallet.xml", "PAL-030 the production's own game pallet")
    eq(r[2], "/data/flourPallet.xml", "PAL-030 not an own pallet: the fill type's pallet")
    eq(r[3], "/mods/Fed/woolPallet.xml", "PAL-030 else another production's pallet on the map")
    eq(r[4], "/data/woolBag.xml", "PAL-030 else a shop pallet made for it (a sized entry elsewhere does not count)")


@test
def shop_pallet_lookup():
    g = game()
    r = g.run("""
        addFillType(8, "WOOL", "Wool", nil)
        addFillType(9, "PAINT", "Paint", nil)
        addFillType(10, "SEEDS", "Seeds", nil)
        local key = "vehicle.fillUnit.fillUnitConfigurations.fillUnitConfiguration(0).fillUnits.fillUnit(0)#fillTypes"
        STORE_ITEMS = {
            {xmlFilename = "/data/tractor.xml", categoryName = "TRACTORSS"},
            {xmlFilename = OWN:format(1000), categoryName = "PALLETS"},
            {xmlFilename = "/data/mixed.xml", categoryName = "pallets"},
            {xmlFilename = "/data/wool1.xml", categoryName = "Pallets"},
            {xmlFilename = "/data/wool2.xml", categoryName = "PALLETS"},
            {xmlFilename = "/data/paint.xml", categoryName = "MODPALLETS"},
            {xmlFilename = "/data/seedBag.xml", categoryName = "BIGBAGS"},
        }
        VEHICLE_XML["/data/tractor.xml"] = {[key] = "SEEDS"}
        VEHICLE_XML[OWN:format(1000)] = {[key] = "PAINT"}
        VEHICLE_XML["/data/mixed.xml"] = {[key] = "WOOL PAINT"}
        VEHICLE_XML["/data/wool1.xml"] = {[key] = "WOOL"}
        VEHICLE_XML["/data/wool2.xml"] = {[key] = "WOOL"}
        VEHICLE_XML["/data/paint.xml"] = {[key] = "PAINT"}
        VEHICLE_XML["/data/seedBag.xml"] = {[key] = "SEEDS"}
        local f = PalletDepotPallets.findStorePallet
        return f(8), f(9), f(10), f(5), STORE_ITEMS_READ
    """)
    eq(r[0], "/data/wool1.xml", "PAL-031 one fill type only (not the mixed pallet); the first one found wins")
    eq(r[1], "/data/paint.xml", "PAL-031 a category containing 'pallet'; never an own pallet")
    eq(r[2], "/data/seedBag.xml", "PAL-031 'bigbags' counts; other categories (tractors) do not")
    eq(r[3], None, "PAL-031 no shop pallet for a product without one")
    eq(r[4], 1, "PAL-031 the shop is read once")


@test
def changes_on_server_and_client():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        PalletDepotPallets.request(pp, 2500)
        local b = SERVER.broadcasts[1]
        local serverOk = PalletDepotPallets.get(pp) == 2500 and b.event.size == 2500 and b.event.productionPoint == pp
        becomeClient()
        PalletDepotPallets.request(pp, 1000)
        local sent = SERVER_CONNECTION.sent[1]
        return serverOk, PalletDepotPallets.get(pp), sent.size, sent.productionPoint == pp, #SERVER.broadcasts
    """)
    eq(r[0], True, "PAL-040 the server applies and sends to every player")
    eq(r[1:4], (1000, 1000, True), "PAL-040 a client applies at once and sends to the server")
    eq(r[4], 1, "PAL-040 a client broadcasts nothing")


@test
def event_permission_and_stream():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        pp.farm = 2
        local fromClient = newConnection(false)
        PERMISSION = false
        local _, kinds = roundTrip(PalletDepotPalletsEvent.new(pp, 5000), fromClient)
        local denied = PalletDepotPallets.get(pp)
        local asked = PERMISSION_CALLS[1]
        PERMISSION = true
        roundTrip(PalletDepotPalletsEvent.new(pp, 5000), fromClient)
        local applied = PalletDepotPallets.get(pp)
        local relayed = SERVER.broadcasts[1].event.size
        -- a player's game receives from the server: applied without a check
        PERMISSION = false
        roundTrip(PalletDepotPalletsEvent.new(pp, 1000), SERVER_CONNECTION)
        return kinds, denied, asked.name, asked.farmId, asked.connection == fromClient, applied, relayed, PalletDepotPallets.get(pp)
    """)
    eq(r[0], "node UInt16", "PAL-041 the change travels as the production point and the size (UInt16)")
    eq(r[1:5], (0, "manageProductions", 2, True), "PAL-041 without the right to manage the building's farm: not applied")
    eq(r[5:7], (5000, 5000), "PAL-041 with it: applied and sent to every player")
    eq(r[7], 1000, "PAL-041 a player's game applies what the server sends")


@test
def join_stream():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        PalletDepotPallets.store(pp, 2500)
        STREAM = {}
        local toClient = newConnection(false)
        PalletDepotPallets.writeStream(pp, "s", toClient)
        local kinds = streamKinds()
        local value = STREAM[1].value
        PalletDepotPallets.data = {}
        PalletDepotPallets.readStream(pp, "s", SERVER_CONNECTION)
        local read = PalletDepotPallets.get(pp)
        -- 0: nothing applied
        local other = hubPoint()
        STREAM = {}
        PalletDepotPallets.writeStream(other, "s", toClient)
        local zero = STREAM[1].value
        local applied = 0
        local store = PalletDepotPallets.apply
        PalletDepotPallets.apply = function(...) applied = applied + 1 return store(...) end
        PalletDepotPallets.readStream(other, "s", SERVER_CONNECTION)
        -- the server's own side writes nothing
        STREAM = {}
        PalletDepotPallets.writeStream(pp, "s", SERVER_CONNECTION)
        return kinds, value, read, zero, applied, #STREAM
    """)
    eq(r[:3], ("UInt16", 2500, 2500), "PAL-042 the size travels with the join data and is applied")
    eq(r[3:5], (0, 0), "PAL-042 0 for the game's pallets, not applied")
    eq(r[5], 0, "PAL-042 only the server writes it")


@test
def savegame():
    g = game()
    r = g.run("""
        local a, b = hubPoint(), factoryPoint()
        a.owningPlaceable.uniqueId, b.owningPlaceable.uniqueId = "hubA", "factoryB"
        local c = hubPoint()
        PalletDepotPallets.store(a, 5000)
        PalletDepotPallets.store(b, 1000)
        FSBaseMission.saveSavegame(g_currentMission)
        local file = XML_FILES["/savegame1/palletDepotPallets.xml"]
        local saved = {}
        for i = 0, 2 do
            local k = string.format("palletDepotPallets.production(%d)", i)
            if file[k .. "#placeable"] then saved[file[k .. "#placeable"]] = file[k .. "#pallet"] end
        end
        PalletDepotPallets.data = {}
        file["palletDepotPallets.production(2)#placeable"] = "sold"
        file["palletDepotPallets.production(2)#pallet"] = 2500
        Mission00.onStartMission(g_currentMission)
        return saved.hubA, saved.factoryB, PalletDepotPallets.get(a), PalletDepotPallets.get(b), PalletDepotPallets.get(c),
            a.palletSpawner.fillTypeIdToPallet[5].palletDepotCapacity
    """)
    eq(r[:2], (5000, 1000), "PAL-043 each size saved by the building's unique id")
    eq(r[2:5], (5000, 1000, 0), "PAL-043 read back when the mission starts; unknown buildings ignored")
    eq(r[5], 5000, "PAL-043 the loaded size is applied")


@test
def client_does_not_save_or_load_and_delete_forgets():
    g = game()
    r = g.run("""
        local pp = hubPoint()
        PalletDepotPallets.store(pp, 5000)
        ProductionPoint.delete(pp)
        local forgotten = PalletDepotPallets.data[pp] == nil
        becomeClient()
        PalletDepotPallets.store(pp, 5000)
        FSBaseMission.saveSavegame(g_currentMission)
        return forgotten, XML_FILES["/savegame1/palletDepotPallets.xml"] == nil
    """)
    eq(r[0], True, "PAL-044 a removed production point forgets its setting")
    eq(r[1], True, "PAL-043 only the server saves")
