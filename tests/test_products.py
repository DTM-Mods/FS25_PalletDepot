"""docs/specs/products.md: which buildings are hubs, line names, products of mods that are not loaded."""
from harness import Game, check, eq, test


@test
def hub_detection():
    game = Game()
    r = game.run("""
        local env = PalletDepot.isDepotPlaceable({customEnvironment = "FS25_PalletDepot"})
        local file = PalletDepot.isDepotPlaceable({customEnvironment = "other", configFileName = "/mods/FS25_PalletDepot/placeables/depot_food.xml"})
        local other = PalletDepot.isDepotPlaceable({customEnvironment = "FS25_Other", configFileName = "/mods/FS25_Other/x.xml"})
        local none = PalletDepot.isDepotPlaceable(nil)
        local noPlaceable = PalletDepot.isDepot({})
        local noPoint = PalletDepot.isDepot(nil)
        return env, file, other, none, noPlaceable, noPoint
    """)
    eq(r, (True, True, False, False, False, False), "PROD-001 hub by custom environment or config path; else not")


@test
def depots_on_the_map():
    game = Game()
    r = game.run("""
        addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
        local a = newProductionPoint({hub = true, farm = 1, products = {{fillType = 5, level = 100}}})
        local b = newProductionPoint({hub = true, farm = 2, products = {{fillType = 5, level = 50}}})
        local c = newProductionPoint({hub = false, farm = 1, products = {{fillType = 5}}})
        local d = newProductionPoint({hub = true, farm = 1, storage = false, products = {{fillType = 5}}})
        local all = PalletDepot.getDepots()
        local own = PalletDepot.getDepots(1)
        local okAll = #all == 2 and all[1] == a and all[2] == b
        local okOwn = #own == 1 and own[1] == a
        g_currentMission.productionChainManager = nil
        local none = #PalletDepot.getDepots()
        return okAll, okOwn, none
    """)
    eq(r, (True, True, 0), "PROD-002 hubs with storage; per farm; none without a manager")


@test
def total_stock():
    game = Game()
    eq(game.run("return PalletDepot.getTotalStock({storage = {fillLevels = {[1] = 100, [2] = 250.5, [3] = 0}}})"),
       350.5, "PROD-003 the sum of the fill levels")


@test
def lines_named_after_products():
    game = Game()
    r = game.run("""
        addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
        addFillType(6, "FLOUR", "Flour", "/data/flour.xml")
        addFillType(7, "MYSTERY", nil, "/data/m.xml")
        local function point(hub)
            return {owningPlaceable = {customEnvironment = hub and "FS25_PalletDepot" or "FS25_X"}, productions = {
                {name = "Stored product", primaryProductFillType = 5, outputs = {{type = 6}}},
                {name = "Stored product", outputs = {{type = 6}}},
                {name = "Stored product", outputs = {{type = 7}}},
                {name = "keep", outputs = {}}}}
        end
        local hub = point(true)
        local ok = ProductionPoint.load(hub, {}, newProductionXML({}), "placeable.productionPoint", "FS25_PalletDepot")
        local other = point(false)
        ProductionPoint.load(other, {}, {}, "placeable.productionPoint", "FS25_X")
        -- a hub found by its building, loaded with another environment
        local byPlaceable = point(true)
        ProductionPoint.load(byPlaceable, {}, newProductionXML({}), "k", "FS25_X")
        -- a hub found only by its config file path (another environment everywhere)
        local byPath = point(false)
        byPath.owningPlaceable.configFileName = "/mods/FS25_PalletDepot/placeables/depot_food.xml"
        ProductionPoint.load(byPath, {}, newProductionXML({}), "k", "FS25_X")
        local otherPath = point(false)
        otherPath.owningPlaceable.configFileName = "/mods/FS25_X/placeables/factory.xml"
        ProductionPoint.load(otherPath, {}, {}, "k", "FS25_X")
        LOAD_SUCCESS = false
        local failed = point(true)
        local result = ProductionPoint.load(failed, {}, newProductionXML({}), "k", "FS25_PalletDepot")
        return ok, hub.productions[1].name, hub.productions[2].name, hub.productions[3].name, hub.productions[4].name,
            other.productions[1].name, byPlaceable.productions[2].name, result, failed.productions[1].name,
            byPath.productions[2].name, otherPath.productions[2].name
    """)
    eq(r[0], True, "PROD-010 the load result is passed on")
    eq(r[1], "Cheese", "PROD-010 named after the primary product")
    eq(r[2], "Flour", "PROD-010 else after the first output")
    eq(r[3], "Stored product", "PROD-010 a product without a title keeps the name")
    eq(r[4], "keep", "PROD-010 a line without outputs keeps its name")
    eq(r[5], "Stored product", "PROD-010 other production points keep their names")
    eq(r[6], "Flour", "PROD-010 a hub is also found by its building")
    eq(r[7], False, "PROD-010 a failed load is passed on")
    eq(r[8], "Stored product", "PROD-010 a hub that failed to load keeps its names")
    eq(r[9], "Flour", "PROD-001 PROD-010 a hub found only by its config file path is named too")
    eq(r[10], "Stored product", "PROD-010 another mod's building with another path keeps its names")


HUB_XML = """
    addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
    addFillType(6, "FLOUR", "Flour", "/data/flour.xml")
    addFillType(9, "WHEAT", "Wheat", nil)          -- known, but no pallet
    local k = "placeable.productionPoint"
    local function values(names)
        local v = {}
        for i, name in ipairs(names) do
            v[string.format("%s.productions.production(%d)", k, i - 1)] = true
            v[string.format("%s.productions.production(%d).outputs.output(0)#fillType", k, i - 1)] = name
            v[string.format("%s.storage.capacity(%d)", k, i - 1)] = true
            v[string.format("%s.storage.capacity(%d)#fillType", k, i - 1)] = name
        end
        v[k .. ".sellingStation.unloadTrigger(0)"] = true
        v[k .. ".sellingStation.unloadTrigger(0)#fillTypes"] = table.concat(names, " ")
        v[k .. ".sellingStation.palletTrigger(0)"] = true
        v[k .. ".sellingStation.palletTrigger(0)#fillTypes"] = table.concat(names, " ")
        v[k .. ".sellingStation.palletTrigger(1)"] = true
        v[k .. ".sellingStation.palletTrigger(1)#fillTypes"] = table.concat(names, " ")
        return v
    end
"""


@test
def unknown_products_removed():
    game = Game()
    r = game.run(HUB_XML + """
        local xml = newProductionXML(values({"CHEESE", "FEDBUTTER", "FLOUR", "WHEAT"}))
        ProductionPoint.load({}, {}, xml, k, "FS25_PalletDepot")
        local seen = PRODUCTION_XML_SEEN
        local lines = {}
        for i = 0, 5 do lines[#lines + 1] = seen[string.format("%s.productions.production(%d).outputs.output(0)#fillType", k, i)] end
        local caps = {}
        for i = 0, 5 do caps[#caps + 1] = seen[string.format("%s.storage.capacity(%d)#fillType", k, i)] end
        return table.concat(lines, " "), table.concat(caps, " "),
            seen[k .. ".sellingStation.unloadTrigger(0)#fillTypes"], seen[k .. ".sellingStation.palletTrigger(1)#fillTypes"],
            logCount("Pallet Depot: 2 products skipped (FedMods packs or DLCs not loaded, or no pallet)")
    """)
    eq(r[0], "CHEESE FLOUR", "PROD-020 unknown (FEDBUTTER) and pallet-less (WHEAT) lines removed before the XML is read")
    eq(r[1], "CHEESE FLOUR", "PROD-021 their capacities removed")
    eq(r[2], "CHEESE FLOUR", "PROD-021 the unload trigger keeps only known products")
    eq(r[3], "CHEESE FLOUR", "PROD-021 the pallet triggers keep only known products")
    eq(r[4], 1, "PROD-021 the log line")


@test
def nothing_removed_nothing_changed():
    game = Game()
    r = game.run(HUB_XML + """
        local xml = newProductionXML(values({"CHEESE", "FLOUR"}))
        -- a trigger list with an unknown name: only cleaned when a line was removed
        xml.values[k .. ".sellingStation.unloadTrigger(0)#fillTypes"] = "CHEESE FLOUR OTHER"
        ProductionPoint.load({}, {}, xml, k, "FS25_PalletDepot")
        local untouched = PRODUCTION_XML_SEEN[k .. ".sellingStation.unloadTrigger(0)#fillTypes"]
        local other = newProductionXML(values({"CHEESE", "FEDBUTTER"}))
        ProductionPoint.load({}, {}, other, k, "FS25_SomeFactory")
        local otherLine = PRODUCTION_XML_SEEN[k .. ".productions.production(1).outputs.output(0)#fillType"]
        return untouched, #xml.removed, logCount("products skipped"), otherLine, #other.removed
    """)
    eq(r[:3], ("CHEESE FLOUR OTHER", 0, 0), "PROD-021 nothing removed: nothing else changes, no log line")
    eq(r[3:], ("FEDBUTTER", 0), "PROD-020 other production points' XML is not touched")


@test
def unknown_products_removed_from_a_hub_found_by_its_path():
    game = Game()
    r = game.run(HUB_XML + """
        local hubPoint = {owningPlaceable = {customEnvironment = "FS25_X", configFileName = "/mods/FS25_PalletDepot/placeables/depot_food.xml"}}
        local xml = newProductionXML(values({"CHEESE", "FEDBUTTER", "FLOUR"}))
        ProductionPoint.load(hubPoint, {}, xml, k, "FS25_X")
        local hubLine = PRODUCTION_XML_SEEN[k .. ".productions.production(1).outputs.output(0)#fillType"]
        local otherPoint = {owningPlaceable = {customEnvironment = "FS25_X", configFileName = "/mods/FS25_X/placeables/factory.xml"}}
        local other = newProductionXML(values({"CHEESE", "FEDBUTTER"}))
        ProductionPoint.load(otherPoint, {}, other, k, "FS25_X")
        return hubLine, #xml.removed > 0, #other.removed
    """)
    eq(r[0], "FLOUR", "PROD-001 PROD-020 a hub found only by its config file path loses its unknown lines")
    eq(r[1], True, "PROD-020 its XML was changed")
    eq(r[2], 0, "PROD-020 another mod's building with another path is not touched")
