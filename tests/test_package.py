"""docs/specs/package.md: modDesc, scripts and load order, key binding, texts, release."""
import re
import xml.etree.ElementTree as ET

from harness import ROOT, Game, check, eq, moddesc, read, script_order, strip_lua_comments, test

SCRIPTS = ["PalletDepot", "PalletDepotLineNames", "PalletDepotOptionalProducts", "PalletDepotStock",
           "PalletDepotReport", "PalletDepotHideEmpty", "PalletDepotPriceTicker", "PalletDepotSchedules",
           "PalletDepotScheduleDialog", "PalletDepotAutoManager", "PalletDepotPallets", "PalletDepotStoring",
           "PalletDepotPalletMass", "PalletDepotStack", "PalletDepotGoodsLook", "PalletDepotSpawnSizes",
           "PalletDepotOptions", "PalletDepotSpawn", "PalletDepotAutoSpawn", "PalletDepotCollect", "PalletDepotSpawnDialog",
           "PalletDepotOverview"]


@test
def moddesc_basics():
    root = moddesc()
    eq(root.get("descVersion"), "116", "PKG-001 descVersion")
    eq(root.findtext("title/en"), "Logistics Hub", "PKG-001 English title")
    eq(root.findtext("title/de"), "Logistikzentrum", "PKG-001 German title")
    eq(root.findtext("author"), "DTM Mods, Fennell, PropaineX", "PKG-001 author")
    eq(root.findtext("iconFilename"), "icon_palletDepot.dds", "PKG-001 icon")
    check((ROOT / "icon_palletDepot.dds").is_file(), "PKG-001 the icon file exists")
    eq(root.find("multiplayer").get("supported"), "true", "PKG-001 multiplayer supported")


@test
def scripts_listed_in_order():
    eq(script_order(), ["scripts/%s.lua" % s for s in SCRIPTS], "PKG-005 the scripts and their order")
    for rel in script_order():
        check((ROOT / rel).is_file(), "PKG-005 %s exists" % rel)
    on_disk = sorted("scripts/" + p.name for p in (ROOT / "scripts").glob("*.lua"))
    eq(on_disk, sorted(script_order()), "PKG-005 every Lua file in scripts/ is listed")


@test
def scripts_load_in_lua51():
    game = Game()
    eq(game.run("return _VERSION"), "Lua 5.1", "PKG-006 the scripts run in Lua 5.1")
    for name in SCRIPTS:
        check(game.run("return type(%s)" % name) == "table", "PKG-006 %s defines its global table" % name)


@test
def store_items():
    items = [e.get("xmlFilename") for e in moddesc().findall("storeItems/storeItem")]
    eq(items, ["placeables/depot_food.xml", "placeables/depot_goods.xml", "vehicles/depotPallet1000.xml",
               "vehicles/depotPallet2500.xml", "vehicles/depotPallet5000.xml"], "PKG-004 the five shop items")


@test
def key_binding():
    root = moddesc()
    actions = root.findall("actions/action")
    eq([(a.get("name"), a.get("category")) for a in actions], [("PALLET_DEPOT_OVERVIEW", "SYSTEM")],
       "PKG-010 the action and its category")
    bindings = root.findall("inputBinding/actionBinding")
    eq(len(bindings), 1, "PKG-010 one action binding")
    eq(bindings[0].get("action"), "PALLET_DEPOT_OVERVIEW", "PKG-010 bound action")
    eq([(b.get("device"), b.get("input")) for b in bindings[0].findall("binding")],
       [("KB_MOUSE_DEFAULT", "KEY_rshift KEY_p")], "PKG-010 Right Shift + P, keyboard only (no controller)")
    texts = {t.get("name"): t.findtext("en") for t in root.findall("l10n/text")}
    eq(texts["input_PALLET_DEPOT_OVERVIEW"], "Logistics Hub: productions", "PKG-010 the action's English name")


@test
def texts_complete():
    names = [t.get("name") for t in moddesc().findall("l10n/text")]
    eq(len(names), len(set(names)), "PKG-020 no text defined twice")
    for t in moddesc().findall("l10n/text"):
        check((t.findtext("en") or "").strip() != "", "PKG-020 %s has English" % t.get("name"))
        check((t.findtext("de") or "").strip() != "", "PKG-020 %s has German" % t.get("name"))


GAME_TEXTS = {"typeDesc_pallet", "configuration_valueDefault", "unit_literShort", "action_openGate", "action_closeGate"}


@test
def every_text_used_exists():
    defined = {t.get("name") for t in moddesc().findall("l10n/text")}
    used = set()
    for folder, pattern in (("placeables", "*.xml"), ("vehicles", "*.xml"), ("gui", "*.xml")):
        for path in (ROOT / folder).glob(pattern):
            used |= set(re.findall(r"\$l10n_([A-Za-z0-9_]+)", path.read_text(encoding="utf-8")))
            # the doors' texts are the game's own keys without $l10n_
            used |= set(re.findall(r'(?:posText|negText)="([^"]+)"', path.read_text(encoding="utf-8")))
    lua_used = set()
    for rel in script_order():
        code = strip_lua_comments(read(rel))
        lua_used |= set(re.findall(r'"((?:pdo|depot)_[A-Za-z0-9]+)"', code))
        lua_used |= set(re.findall(r'getText\("([A-Za-z0-9_]+)"\)', code))
    # "pdo_month" .. period: the twelve month names
    lua_used |= {"pdo_month%d" % i for i in range(1, 13)}
    lua_used.discard("pdo_month")
    check(len(lua_used) > 100, "PKG-021 the scan finds the scripts' texts (%d)" % len(lua_used))
    game_titles = {u for u in used if u.startswith("fillType_")}
    check(len(game_titles) > 10, "PKG-021 lines named after the game's fill type titles")
    missing = sorted((used | lua_used) - defined - GAME_TEXTS - game_titles)
    eq(missing, [], "PKG-021 texts used but not defined in modDesc")
    check((used - defined) <= GAME_TEXTS | game_titles, "PKG-021 the XMLs use only the game's own texts beyond "
          "modDesc: %s" % sorted((used - defined) - GAME_TEXTS - game_titles))


@test
def description_numbers_match_the_xml():
    desc = moddesc().findtext("description/en")
    food = ET.parse(ROOT / "placeables/depot_food.xml").getroot()
    goods = ET.parse(ROOT / "placeables/depot_goods.xml").getroot()
    for hub in (food, goods):
        price = int(hub.findtext("storeData/price"))
        eq(price, 50000, "PKG-022 hub price in the XML")
        eq(hub.findtext("storeData/dailyUpkeep"), "0", "PKG-022 no upkeep in the XML")
        caps = {c.get("capacity") for c in hub.findall("productionPoint/storage/capacity")}
        eq(caps, {"1000000"}, "PKG-022 1,000,000 L per product in the XML")
    eq(desc.count("Price: $50,000"), 2, "PKG-022 both hubs at $50,000 in the description")
    eq(desc.count("Monthly upkeep: none"), 2, "PKG-022 no upkeep in the description")
    check("up to 1,000,000 L per product" in desc, "PKG-022 1,000,000 L per product in the description")
    for size, price in ((1000, "600"), (2500, "1,000"), (5000, "1,500")):
        pallet = ET.parse(ROOT / ("vehicles/depotPallet%d.xml" % size)).getroot()
        eq(int(pallet.findtext("storeData/price")), int(price.replace(",", "")), "PKG-022 pallet %d price in XML" % size)
        unit = pallet.find("fillUnit/fillUnitConfigurations/fillUnitConfiguration/fillUnits/fillUnit")
        eq(int(unit.get("capacity")), size, "PKG-022 pallet %d capacity in XML" % size)
        block = "Own pallet (%s L)\nCategory: Pallets (not sold in the shop: the hubs put goods out on them)\n" \
                "Price: $%s\nCapacity: %s l" % (format(size, ","), price, format(size, ","))
        check(block in desc, "PKG-022 the description's block for the %d L pallet" % size)
    check("Right Shift + P opens the productions window" in desc, "PKG-022 the hotkey in the description")
    binding = moddesc().find("inputBinding/actionBinding/binding").get("input")
    eq(binding, "KEY_rshift KEY_p", "PKG-022 the hotkey the description names is the binding")


@test
def one_zip_name():
    build = read(".github/workflows/build.yml")
    eq(re.search(r"^\s*zip-name:\s*(\S+)", build, re.M).group(1), "FS25_LogisticsHub", "PKG-030 the zip name")
    eq(re.search(r"^\s*zips:\s*(.+)$", build, re.M).group(1).split(), ["FS25_LogisticsHub"],
       "PKG-030 only the one zip is released")
    check("cp build/FS25_LogisticsHub.zip dist/" in build, "PKG-030 the build is copied under the new name")
    check(re.search(r'^ZIP_NAMES = \["FS25_LogisticsHub"\]', read("tools/build_mod.py"), re.M) is not None,
          "PKG-030 tools/build_mod.py builds only FS25_LogisticsHub.zip")


# the game's own conversion, as far as these tests need it: a loaded mod's "$moddir$<name>/" becomes its folder
RENAMED = r"""
    g_currentModName = "FS25_LogisticsHub"
    g_currentModDirectory = "/mods/FS25_LogisticsHub/"
    g_modIsLoaded = {FS25_LogisticsHub = true}
    NetworkUtil.convertFromNetworkFilename = function(filename)
        local name, rest = string.match(filename, "^%$moddir%$([^/\\]+)[/\\](.*)$")
        if name ~= nil and g_modIsLoaded[name] then
            return "/mods/" .. name .. "/" .. rest
        end
        return filename
    end
"""


@test
def old_zip_name_carried_over():
    g = Game(RENAMED)
    r = g.run(r"""
        local c = NetworkUtil.convertFromNetworkFilename
        return c("$moddir$FS25_PalletDepot/placeables/depot_food.xml"),
            c("$moddir$FS25_PalletDepot/vehicles/depotPallet5000.xml"),
            c("$moddir$fs25_palletdepot/placeables/depot_goods.xml"),
            c("$moddir$FS25_PalletDepot\\vehicles\\depotPallet1000.xml"),
            c("$moddir$FS25_LogisticsHub/placeables/depot_food.xml"),
            c("$moddir$FS25_PalletDepotExtra/placeables/x.xml"),
            c("$moddir$FS25_SomeFactory/factory.xml"),
            c("$data/placeables/shed.xml")
    """)
    eq(r[:2], ("/mods/FS25_LogisticsHub/placeables/depot_food.xml", "/mods/FS25_LogisticsHub/vehicles/depotPallet5000.xml"),
       "PKG-032 a saved hub and pallet of the old zip name load from the new mod")
    eq(r[2], "/mods/FS25_LogisticsHub/placeables/depot_goods.xml", "PKG-032 the old name in either case")
    eq(r[3], "/mods/FS25_LogisticsHub/vehicles\\depotPallet1000.xml", "PKG-032 a backslash after the old name")
    eq(r[4], "/mods/FS25_LogisticsHub/placeables/depot_food.xml", "PKG-032 the new name is passed on unchanged")
    eq(r[5:], ("$moddir$FS25_PalletDepotExtra/placeables/x.xml", "$moddir$FS25_SomeFactory/factory.xml",
               "$data/placeables/shed.xml"), "PKG-032 other paths, and names that only start with the old name, unchanged")
    check(g.run("""return PalletDepot.isDepotPlaceable({configFileName =
                   NetworkUtil.convertFromNetworkFilename("$moddir$FS25_PalletDepot/placeables/depot_food.xml")})"""),
          "PKG-032 a carried-over hub counts as one of the mod's hubs")


@test
def old_zip_name_left_alone():
    old = "$moddir$FS25_PalletDepot/placeables/depot_food.xml"
    g = Game(RENAMED + "g_modIsLoaded.FS25_PalletDepot = true")
    eq(g.run("return NetworkUtil.convertFromNetworkFilename('%s')" % old), "/mods/FS25_PalletDepot/placeables/depot_food.xml",
       "PKG-033 a loaded mod of the old name keeps its own files")
    g = Game()
    eq(g.run("return PalletDepot.convertOldModFilename('%s')" % old), old,
       "PKG-033 nothing changes while the mod carries the old name")


@test
def lua_size_limit():
    for rel in script_order():
        size = (ROOT / rel).stat().st_size
        check(size <= 512 * 1024, "PKG-031 %s is at most 0.5 MB (%d bytes)" % (rel, size))


WINDOWS = {"gui/PalletDepotOverview.xml": "PalletDepotOverview", "gui/PalletDepotSpawn.xml": "PalletDepotSpawnDialog",
           "gui/PalletDepotSchedule.xml": "PalletDepotScheduleDialog"}


@test
def gui_styles_and_callbacks():
    profiles = ET.parse(ROOT / "gui/PalletDepotOverviewProfiles.xml").getroot()
    defined = {p.get("name") for p in profiles.iter("Profile")}
    for p in profiles.iter("Profile"):
        parent = p.get("extends") or ""
        check(not parent.startswith("pd") or parent in defined,
              "PKG-040 the style %s extends %s, which is defined" % (p.get("name"), parent))
    game = Game()
    for rel, script in WINDOWS.items():
        root = ET.parse(ROOT / rel).getroot()
        used = {e.get("profile") for e in root.iter() if e.get("profile")}
        own = {u for u in used if u.startswith("pd")}
        check(len(own) > 3, "PKG-040 %s uses the mod's styles" % rel)
        eq(sorted(own - defined), [], "PKG-040 the mod's styles %s uses are defined" % rel)
        callbacks = {e.get("onClick") for e in root.iter() if e.get("onClick")}
        check(len(callbacks) > 1, "PKG-040 %s has buttons" % rel)
        missing = [c for c in sorted(callbacks) if game.run("return type(%s.%s)" % (script, c)) != "function"]
        eq(missing, [], "PKG-040 every onClick of %s is a function of %s" % (rel, script))


@test
def referenced_files_exist():
    # the models the shop items load, and the two material carriers the scripts load
    models = [ROOT / ET.parse(ROOT / item.get("xmlFilename")).getroot().findtext("base/filename")
              for item in moddesc().findall("storeItems/storeItem")]
    models += [ROOT / "vehicles/plankCargoMaterial.i3d", ROOT / "vehicles/skinnedCargoMaterial.i3d"]
    eq(len(models), 7, "PKG-041 the seven models are checked")
    for model in models:
        check(model.is_file(), "PKG-041 %s exists" % model.name)
        root = ET.parse(model).getroot()
        files = [f.get("filename") for f in root.iter("File")]
        files += [s.get("externalShapesFile") for s in root.iter("Shapes") if s.get("externalShapesFile")]
        check(len(files) > 0, "PKG-041 %s names its files" % model.name)
        for name in files:
            if not name.startswith("$"):
                check((model.parent / name).resolve().is_file(),
                      "PKG-041 %s: %s exists" % (model.relative_to(ROOT).as_posix(), name))
    named = set()
    for rel in script_order():
        named |= set(re.findall(r'"((?:gui|textures|vehicles)/[A-Za-z0-9_]+\.(?:xml|dds|i3d)|icon_[A-Za-z_]+\.dds)"',
                                strip_lua_comments(read(rel))))
    check({"gui/PalletDepotSpawn.xml", "textures/ui_palletBase.dds", "vehicles/depotPallet5000.xml",
           "vehicles/skinnedCargoMaterial.i3d", "icon_palletDepot_clear.dds"} <= named,
          "PKG-041 the scan finds the files the scripts load (%d)" % len(named))
    for rel in sorted(named):
        check((ROOT / rel).is_file(), "PKG-041 %s, named in a script, exists" % rel)
