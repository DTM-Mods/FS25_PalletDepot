"""docs/specs/hubs.md: the two Logistics Hub buildings (placeable XML and model)."""
import json
import xml.etree.ElementTree as ET

from harness import ROOT, check, eq, test

HUBS = {"food": ("placeables/depot_food.xml", "i3d/depot_food.i3d"),
        "goods": ("placeables/depot_goods.xml", "i3d/depot_goods.i3d")}
NODE_TAGS = ("TransformGroup", "Shape", "Light", "Camera")


def xml(rel):
    return ET.parse(ROOT / rel).getroot()


def i3d_names(rel):
    """index path ('0>8|1') -> node name, the way the game resolves an i3dMapping"""
    scene = xml(rel).find("Scene")
    top = [c for c in scene if c.tag in NODE_TAGS]
    names = {"0>": top[0].get("name")}

    def walk(elem, prefix):
        kids = [c for c in elem if c.tag in NODE_TAGS]
        for i, child in enumerate(kids):
            path = prefix + [str(i)]
            names["0>" + "|".join(path)] = child.get("name")
            walk(child, path)
    walk(top[0], [])
    return names


def check_mappings(xml_rel, i3d_rel, req):
    root = xml(xml_rel)
    names = i3d_names(i3d_rel)
    mappings = {}
    for m in root.findall("i3dMappings/i3dMapping"):
        check(m.get("node") in names, "%s %s: mapping %s points at no node (%s)" % (req, xml_rel, m.get("id"), m.get("node")))
        eq(names[m.get("node")], m.get("id"), "%s %s: the node at %s is named after its mapping" % (req, xml_rel, m.get("node")))
        mappings[m.get("id")] = m.get("node")
    check(len(mappings) > 3, "%s %s has mappings" % (req, xml_rel))
    node_attrs = ("node", "startNode", "endNode", "widthNode", "heightNode", "triggerNode", "linkNode", "teleportNode",
                  "exactFillRootNode", "aiNode")
    for elem in root.iter():
        if elem.tag in ("i3dMapping", "fillRootNode"):
            continue
        for attr in node_attrs:
            value = elem.get(attr)
            if value is not None:
                check(value in mappings, "%s %s: <%s %s=%s> is one of the mappings" % (req, xml_rel, elem.tag, attr, value))
    return mappings


@test
def two_hubs_shop():
    food, goods = xml(HUBS["food"][0]), xml(HUBS["goods"][0])
    eq(food.findtext("storeData/name"), "$l10n_shopItem_depotFood", "HUB-001 Food & Drinks name text")
    eq(goods.findtext("storeData/name"), "$l10n_shopItem_depotGoods", "HUB-001 Textiles & Goods name text")
    texts = {t.get("name"): t.findtext("en") for t in xml("modDesc.xml").findall("l10n/text")}
    eq(texts["shopItem_depotFood"], "Logistics Hub: Food & Drinks", "HUB-001 Food & Drinks English name")
    eq(texts["shopItem_depotGoods"], "Logistics Hub: Textiles & Goods", "HUB-001 Textiles & Goods English name")
    eq(food.findtext("base/filename"), "i3d/depot_food.i3d", "HUB-001 Food & Drinks model")
    eq(goods.findtext("base/filename"), "i3d/depot_goods.i3d", "HUB-001 Textiles & Goods model")
    # the two files differ only in name, picture, model and products
    def rest(root):
        r = ET.fromstring(ET.tostring(root))
        r.find("storeData").remove(r.find("storeData/name"))
        r.find("storeData").remove(r.find("storeData/image"))
        r.find("base").remove(r.find("base/filename"))
        pp = r.find("productionPoint")
        pp.remove(pp.find("productions"))
        pp.remove(pp.find("storage"))
        for trigger in pp.find("sellingStation"):
            trigger.attrib.pop("fillTypes")
        return ET.tostring(r)
    eq(rest(food), rest(goods), "HUB-001 the hubs differ only in name, picture, model and products")
    for root in (food, goods):
        sd = root.find("storeData")
        eq(sd.findtext("price"), "50000", "HUB-002 price")
        eq(sd.findtext("dailyUpkeep"), "0", "HUB-002 no daily upkeep")
        eq(sd.findtext("lifetime"), "1000", "HUB-002 lifetime")
        eq(sd.findtext("brand"), "NONE", "HUB-002 brand")
        eq(sd.findtext("category"), "productionPoints", "HUB-002 shop category")
        eq(sd.findtext("brush/category"), "production", "HUB-002 brush category")
        eq(sd.findtext("brush/tab"), "factories", "HUB-002 brush tab")
        eq(root.findtext("base/canBeRenamed"), "true", "HUB-002 can be renamed")
        eq(sd.findtext("functions/function"), "$l10n_function_palletDepot", "HUB-002 function text")
        check((ROOT / sd.findtext("image")).is_file(), "HUB-001 the shop picture exists")
    eq(texts["function_palletDepot"], "Stores pallets and sends them on: to pickup, to your productions or to sale",
       "HUB-002 function text in English")


@test
def product_lines():
    products = json.loads((ROOT / "build/products.json").read_text(encoding="utf-8"))
    counts = {}
    for key, (rel, _) in HUBS.items():
        lines = xml(rel).findall("productionPoint/productions/production")
        counts[key] = len(lines)
        ids = []
        for line in lines:
            inputs, outputs = line.findall("inputs/input"), line.findall("outputs/output")
            eq((len(inputs), len(outputs)), (1, 1), "HUB-010 one input and one output (%s)" % line.get("id"))
            eq(inputs[0].get("fillType"), outputs[0].get("fillType"), "HUB-010 same product in and out")
            eq((inputs[0].get("amount"), outputs[0].get("amount")), ("1", "1"), "HUB-010 1 L in, 1 L out")
            eq(line.get("cyclesPerHour"), "1000", "HUB-010 1000 cycles per hour")
            eq(line.get("costsPerActiveHour"), "0", "HUB-010 no running costs")
            eq(line.get("id"), outputs[0].get("fillType").lower(), "HUB-010 line id is the fill type in lower case")
            name = line.get("name")
            check(name == "$l10n_depot_productLine" or name.startswith("$l10n_fillType_"),
                  "HUB-010 line named after the fill type or 'Stored product': %s" % name)
            ids.append(outputs[0].get("fillType"))
        eq(len(ids), len(set(ids)), "HUB-010 no product has two lines")
        eq(sorted(ids), sorted(p["fillType"] for p in products[key]), "HUB-011 the lines are build/products.json's list")
        check(len(lines) <= 255, "HUB-011 at most 255 lines")
    eq(counts, {"food": 201, "goods": 83}, "HUB-011 201 lines in Food & Drinks, 83 in Textiles & Goods")
    texts = {t.get("name"): t.findtext("en") for t in xml("modDesc.xml").findall("l10n/text")}
    eq(texts["depot_productLine"], "Stored product", "HUB-010 the fallback line name")


@test
def storage_and_unload_pad():
    for rel, _ in HUBS.values():
        pp = xml(rel).find("productionPoint")
        products = sorted(o.get("fillType") for o in pp.findall("productions/production/outputs/output"))
        caps = pp.findall("storage/capacity")
        eq(sorted(c.get("fillType") for c in caps), products, "HUB-012 one capacity per product, nothing else")
        eq({c.get("capacity") for c in caps}, {"1000000"}, "HUB-012 1,000,000 L each")
        eq(pp.find("storage").get("isExtension"), "false", "HUB-012 storage is no extension")
        station = pp.find("sellingStation")
        eq(station.get("hideFromPricesMenu"), "true", "HUB-013 hidden from the prices menu")
        eq(station.get("allowMissions"), "false", "HUB-013 no missions")
        eq(station.get("supportsExtension"), "false", "HUB-013 no extension")
        eq(station.get("appearsOnStats"), "false", "HUB-013 not in the statistics")
        unload = station.findall("unloadTrigger")
        pallets = station.findall("palletTrigger")
        eq(len(unload), 1, "HUB-013 one unload trigger")
        eq(len(pallets), 9, "HUB-013 nine pallet triggers")
        for trigger in unload + pallets:
            eq(sorted(trigger.get("fillTypes").split()), products, "HUB-013 the triggers accept exactly the products")
        for trigger in pallets:
            eq((trigger.get("autoUnload"), trigger.get("autoUnloadStrapped")), ("true", "true"),
               "HUB-013 pallet triggers unload by themselves, strapped ones too")
        places = pp.findall("palletSpawner/spawnPlaces/spawnPlace")
        eq(len(places), 4, "HUB-014 four pickup lanes")


@test
def doors():
    for rel, _ in HUBS.values():
        objects = xml(rel).findall("animatedObjects/animatedObject")
        eq([o.get("saveId") for o in objects], ["doorBack", "doorLeft", "doorRight"], "HUB-020 three saved doors")
        for o in objects:
            eq(o.find("animation").get("duration"), "5.0", "HUB-020 5 second animation")
            controls = o.find("controls")
            eq((controls.get("posAction"), controls.get("posText"), controls.get("negText")),
               ("ACTIVATE_HANDTOOL", "action_openGate", "action_closeGate"), "HUB-020 the door key and texts")
            eq(controls.get("triggerNode"), o.get("saveId") + "Trigger", "HUB-020 each door has its trigger")
            templates = [s.get("template") for s in o.find("sounds")]
            eq(templates, ["slidingGateMetalLoop", "slidingGateMetalOpen", "slidingGateMetalClose"], "HUB-020 gate sounds")


@test
def mappings_resolve():
    for rel, i3d in HUBS.values():
        mappings = check_mappings(rel, i3d, "HUB-021")
        eq(len(mappings), 73, "HUB-021 every mapping of %s checked" % rel)


@test
def rack_units_in_the_model():
    for _, i3d in HUBS.values():
        stock = [n for n in xml(i3d).iter() if n.get("name") == "stock"]
        eq(len(stock), 1, "HUB-022 one stock node")
        units = [c for c in stock[0] if c.tag in NODE_TAGS]
        eq(len(units), 84, "HUB-022 84 rack units")
        eq([u.get("name") for u in units], ["stock%02d" % i for i in range(1, 85)], "HUB-022 stock01..stock84 in order")


@test
def markers_and_lights():
    for rel, _ in HUBS.values():
        root = xml(rel)
        hotspots = root.findall("hotspots/hotspot")
        eq([(h.get("type"), h.get("linkNode")) for h in hotspots], [("PRODUCTION_POINT", "unloadTriggerMarker")],
           "HUB-023 production point hotspot at the unload marker")
        markers = {m.get("node"): m.get("filename") for m in root.findall("triggerMarkers/triggerMarker")}
        eq(markers.get("unloadTriggerMarker"), "$data/shared/assets/marker/markerIconUnload.i3d", "HUB-023 unload marker")
        eq(markers.get("loadMarker"), "$data/shared/assets/marker/markerIconLoad.i3d", "HUB-023 load marker")
        eq(markers.get("playerTriggerMarker"), "$data/shared/assets/marker/markerIconWrench.i3d", "HUB-023 player marker")
        lights = root.findall("lights/sharedLight")
        eq(len(lights), 6, "HUB-023 six wall lights")
        eq(root.find("lights/group").get("weatherRequiredFlags"), "NIGHT", "HUB-023 lights on at night")


@test
def autodrive_route():
    for rel, _ in HUBS.values():
        root = xml(rel)
        ad = root.find("AutoDrive")
        children = [c.tag for c in ad]
        check(children.index("waypoints") < children.index("wayPoints"), "HUB-024 waypoint data before the marker")
        eq(len(ad.find("wayPoints")), 0, "HUB-024 the wayPoints marker is empty")
        wp = ad.find("waypoints")
        xs = wp.findtext("x").split(",")
        zs = [float(z) for z in wp.findtext("z").split(",")]
        eq(len(xs), 14, "HUB-024 14 waypoints")
        eq(zs[:7], [9.9] * 7, "HUB-024 a lane of seven over the unload pad")
        eq(zs[7:], [-19.5] * 7, "HUB-024 a lane of seven behind the pickup lanes")
        out = wp.findtext("out").split(";")
        eq(out[6], "-1", "HUB-024 the front lane ends at waypoint 7")
        eq(out[13], "-1", "HUB-024 the back lane ends at waypoint 14")
        markers = [(m.findtext("id"), m.findtext("name")) for m in ad.find("mapmarker")]
        eq(markers, [("4", "Hub unload"), ("11", "Hub pickup")], "HUB-024 the two map markers")
