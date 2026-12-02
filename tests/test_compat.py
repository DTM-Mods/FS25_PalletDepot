"""docs/specs/compat.md: Price Ticker and Production Storage Control."""
from harness import Game, eq, test

PRICE_TICKER = """
    PT_CALLS = 0
    FS25_PriceTicker = {PriceTickerUtils = {getSellingStations = function(mission)
        PT_CALLS = PT_CALLS + 1
        return PT_RESULT
    end}}
"""


@test
def price_ticker_list():
    g = Game(PRICE_TICKER)
    r = g.run("""
        addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
        local hub = newProductionPoint({hub = true, products = {{fillType = 5}}})
        hub.unloadingStation = {name = "hub pad"}
        local other = {name = "dairy"}
        local byBuilding = {name = "other pad", owningPlaceable = {customEnvironment = "FS25_PalletDepot"}}
        local farm = {name = "farm"}
        PT_RESULT = {other, hub.unloadingStation, farm, byBuilding, "not a table"}
        local list = FS25_PriceTicker.PriceTickerUtils.getSellingStations(g_currentMission)
        PT_RESULT = 42
        local passed = FS25_PriceTicker.PriceTickerUtils.getSellingStations(g_currentMission)
        return #list, list[1].name, list[2].name, list[3], passed, logCount("Price Ticker found")
    """)
    eq(r[:4], (3, "dairy", "farm", "not a table"), "COMPAT-001 hub pads left out, the others in their order")
    eq(r[4], 42, "COMPAT-001 anything that is not a list passes unchanged")
    eq(r[5], 1, "COMPAT-002 installed when the scripts load if Price Ticker is there")


@test
def price_ticker_later_and_once():
    g = Game()
    r = g.run(PRICE_TICKER + """
        PT_RESULT = {}
        local original = FS25_PriceTicker.PriceTickerUtils.getSellingStations
        Mission00.loadMission00Finished(g_currentMission)
        local wrapped = FS25_PriceTicker.PriceTickerUtils.getSellingStations
        PalletDepotPriceTicker.install()
        FS25_PriceTicker.PriceTickerUtils.getSellingStations(g_currentMission)
        return wrapped ~= original, FS25_PriceTicker.PriceTickerUtils.getSellingStations == wrapped, PT_CALLS
    """)
    eq(r, (True, True, 1), "COMPAT-002 installed when the mission has loaded, once")
    g = Game()
    eq(g.run("Mission00.loadMission00Finished(g_currentMission) return PalletDepotPriceTicker.installed"), None,
       "COMPAT-002 without Price Ticker nothing changes")


PSC = """
    PSC_SHOWN = {}
    PSC_SPAWNS = 0
    FS25_ProductionStorageControl = {ProductionStorageDialog = {show = function(farmList, target, title, options, productionPoint)
        table.insert(PSC_SHOWN, options)
    end}}
    ProductionPoint.ReceiveSpawnEvent = function() PSC_SPAWNS = PSC_SPAWNS + 1 end
"""

SETUP = """
    addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
    hub = newProductionPoint({hub = true, products = {{fillType = 5, level = 7500}}})
    factory = newProductionPoint({products = {{fillType = 5, level = 7500}}})
    OWN = "/mods/FS25_PalletDepot/vehicles/depotPallet%d.xml"
    STORE_SIZES[OWN:format(2500)] = {width = 1.2, length = 0.8, height = 0.804}
    Mission00.loadMission00Finished(g_currentMission)
    function options()
        return {{fillTypeIndex = 5, fillLevel = 7500.4, unitShort = "L", packages = {{capacity = 1000, title = "old"}}},
            {openmenu = true, packages = {{title = "menu"}}}, {fillTypeIndex = 0, packages = {{title = "none"}}}}
    end
"""


@test
def psc_spawn_window():
    g = Game(PSC)
    r = g.run(SETUP + """
        TEXTS.typeDesc_pallet = "Pallet"
        FS25_ProductionStorageControl.ProductionStorageDialog.show({}, nil, "t", options(), hub)
        local o = PSC_SHOWN[1]
        local p = o[1].packages
        FS25_ProductionStorageControl.ProductionStorageDialog.show({}, nil, "t", options(), factory)
        local f = PSC_SHOWN[2]
        return #p, p[1].capacity, p[1].max, p[2].capacity, p[2].max, p[2].title, p[2].height, p[2].type, p[3].capacity, p[3].max,
            p[1].modIcon, o[2].packages[1].title, o[3].packages[1].title, f[1].packages[1].title, p[1].palletDepotOwn
    """)
    eq(r[:5], (3, 1000, 8, 2500, 3), "COMPAT-010 only the own 1,000 / 2,500 / 5,000 L pallets, with how many the stock gives")
    eq(r[5:8], ("Pallet (2500 L)", 0.804, 6), "COMPAT-010 title, the own pallet's store size, package type 6")
    eq(r[8:10], (5000, 2), "COMPAT-010 the last pallet takes a rest of 1 L or more (7,500 L: two of 5,000)")
    eq(r[10], "/mods/FS25_PalletDepot/icon_palletDepot_clear.dds", "COMPAT-010 the mod's icon without background")
    eq(r[11:14], ("menu", "none", "old"), "COMPAT-010 menus, empty options and other buildings are not changed")
    eq(r[14], True, "COMPAT-010 the packages are marked as own pallets")


@test
def psc_rest_below_one_liter():
    g = Game(PSC)
    r = g.run(SETUP + """
        local o = options()
        o[1].fillLevel = 5000.5
        FS25_ProductionStorageControl.ProductionStorageDialog.show({}, nil, "t", o, hub)
        return o[1].packages[3].max, o[1].packages[1].max
    """)
    eq(r, (1, 5), "COMPAT-010 a rest under 1 L adds no pallet")


@test
def psc_spawn():
    g = Game(PSC)
    r = g.run(SETUP + """
        hub.palletSpawner.pendingItem = {[5] = {filename = "/data/cheese.xml", capacity = 1000}}
        factory.palletSpawner.pendingItem = {[5] = {filename = "/data/cheese.xml", capacity = 1000}}
        ProductionPoint.ReceiveSpawnEvent(hub, 1, 5, 7500, 1, 1, 1, 2500, 6)
        local item = hub.palletSpawner.pendingItem[5]
        local a = {item.filename, item.capacity, item.palletDepotCapacity, item.size.height, PSC_SPAWNS}
        hub.palletSpawner.pendingItem = {[5] = {filename = "/data/cheese.xml", capacity = 1000}}
        ProductionPoint.ReceiveSpawnEvent(hub, 1, 5, 7500, 1, 1, 1, 2500, 3)     -- another package type
        ProductionPoint.ReceiveSpawnEvent(hub, 1, 5, 7500, 1, 1, 1, 3000, 6)     -- not an own size
        ProductionPoint.ReceiveSpawnEvent(factory, 1, 5, 7500, 1, 1, 1, 2500, 6) -- not a hub
        return a[1], a[2], a[3], a[4], a[5], hub.palletSpawner.pendingItem[5].filename, factory.palletSpawner.pendingItem[5].filename
    """)
    eq(r[:5], ("/mods/FS25_PalletDepot/vehicles/depotPallet2500.xml", 2500, 2500, 0.804, 1),
       "COMPAT-011 the queued pallet becomes the own pallet of that size (PSC's own handling still runs)")
    eq(r[5:], ("/data/cheese.xml", "/data/cheese.xml"), "COMPAT-011 other types, sizes and buildings are not changed")


@test
def psc_installed_once_and_optional():
    g = Game(PSC)
    r = g.run(SETUP + """
        local show = FS25_ProductionStorageControl.ProductionStorageDialog.show
        PalletDepotSpawnSizes.install()
        return FS25_ProductionStorageControl.ProductionStorageDialog.show == show, PalletDepotSpawnSizes.installed
    """)
    eq(r, (True, True), "COMPAT-012 made once, when the mission has loaded")
    g = Game()
    eq(g.run("Mission00.loadMission00Finished(g_currentMission) return PalletDepotSpawnSizes.installed"), None,
       "COMPAT-012 only when Production Storage Control is installed")
