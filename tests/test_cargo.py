"""docs/specs/cargo.md: the product's own goods drawn on the own pallets (PalletDepotGoodsLook)."""
import xml.etree.ElementTree as ET

from harness import ROOT, Game, check, close, eq, test, xml_values

SETUP = """
    FED = "/mods/FS25_Fed/pallets/cheese.xml"
    addFillType(5, "CHEESE", "Cheese", FED)
    addFillType(6, "EGG", "Eggs", "/data/eggPallet.xml")
    addFillType(9, "NOTHING", "Nothing", nil)
    -- the source model: scene > root shape > (mount trigger, content > objects > tension meshes, wood)
    function sourceModel(rows, o)
        o = o or {}
        return function()
            local scene = node({name = "scene"})
            local root = node({name = "palletRoot", parent = scene, shape = true})
            node({name = "mountTrigger", parent = root, shape = true})
            local content = node({name = "content", parent = root})
            local bones = {}
            for i, y in ipairs(rows) do
                local obj = node({name = "obj" .. i, parent = o.woodHoldsGoods and nil or content, translation = {0, y, 0}})
                node({name = "tension" .. i, parent = obj, shape = true, sphere = {0, 0.11, 0, 0.3}})
                bones[i] = obj
            end
            local wood = node({name = "wood", parent = root, shape = true})
            if o.woodHoldsGoods then
                for _, obj in ipairs(bones) do link(wood, obj) end
            end
            if o.plank then node({name = "boardsStack1", parent = content, shape = true, sphere = {0, 0.4, 0, 0.9}}) end
            if o.skinned then
                local mesh = node({name = "goodsMesh", parent = root, shape = true, skin = bones, materials = {401}})
                local mesh2 = node({name = "goodsMesh2", parent = root, shape = true, skin = {bones[1]}, materials = {401}})
            end
            return scene
        end
    end
    MATERIAL_MAPS[401] = {diffuse = "/fed/cheese_diffuse.dds", normal = "/fed/cheese_normal.dds", gloss = "/fed/cheese_specular.dds"}
    I3D_MAPPING_FUNCTION = function(components, mappings)
        local function walk(id)
            mappings[getName(id)] = id
            for i = 0, getNumOfChildren(id) - 1 do walk(getChildAt(id, i)) end
        end
        for _, c in ipairs(components) do walk(c.node) end
    end
    function sourceXML(file, i3d, count, size)
        size = size or {1.3, 0.9, 1.0}
        local d = {["vehicle.base.filename"] = i3d, ["vehicle.base.size#width"] = size[1], ["vehicle.base.size#length"] = size[2],
            ["vehicle.base.size#height"] = size[3], ["vehicle.pallet.content[]"] = {"vehicle.pallet.content(0)"},
            ["vehicle.pallet#node"] = function(c, m) return m.wood end}
        local objects = {}
        for i = 1, count do
            local k = "vehicle.pallet.content(0).object(" .. (i - 1) .. ")"
            objects[i] = k
            d[k .. "#node"] = function(c, m) return m["obj" .. i] end
            d[k .. "#tensionBeltNode"] = function(c, m) return m["tension" .. i] end
        end
        d["vehicle.pallet.content(0).object[]"] = objects
        VEHICLE_XML[file] = d
    end
    function ownPallet(fillType, size, layers, height)
        local v = {configFileName = string.format("/mods/FS25_PalletDepot/vehicles/depotPallet%d.xml", size), ft = fillType,
            size = {width = 1.2, length = 0.8, height = height},
            spec_pallet = {fillUnitIndex = 1, contents = {{fillUnitIndex = 1, objects = {}}}}}
        for i = 1, layers do v.spec_pallet.contents[1].objects[i] = {node = node({name = "layer" .. i})} end
        function v:getFillUnitFillType() return self.ft end
        return v
    end
    function layerNode(v, i) return v.spec_pallet.contents[1].objects[i].node end
    function cargoOf(v, i) return NODES[layerNode(v, i)].children[1] end
    function find(root, name)
        if NODES[root].name == name then return root end
        for _, c in ipairs(NODES[root].children) do
            local f = find(c, name)
            if f then return f end
        end
    end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def source_model_order():
    g = game()
    r = g.run("""
        local f = PalletDepotGoodsLook.getSourceFile
        local fromFillType = f(5)
        local pp = newProductionPoint({products = {{fillType = 6}}})
        pp.palletSpawner.fillTypeIdToPallet[6] = {filename = "/mods/Fed/eggPallet.xml"}
        local fromProduction = f(6)
        FILLTYPES[9].palletFilename = "/mods/FS25_PalletDepot/vehicles/depotPallet1000.xml"
        local key = "vehicle.fillUnit.fillUnitConfigurations.fillUnitConfiguration(0).fillUnits.fillUnit(0)#fillTypes"
        STORE_ITEMS = {{xmlFilename = "/data/nothingPallet.xml", categoryName = "PALLETS"}}
        VEHICLE_XML["/data/nothingPallet.xml"] = {[key] = "NOTHING"}
        local fromShop = f(9)
        FILLTYPES[9].palletFilename = ""
        local emptyName = f(9)
        return fromFillType, fromProduction, fromShop, emptyName
    """)
    eq(r[0], "/mods/FS25_Fed/pallets/cheese.xml", "CARGO-001 the fill type's own pallet")
    eq(r[1], "/mods/Fed/eggPallet.xml", "CARGO-001 another production's pallet comes first")
    eq(r[2], "/data/nothingPallet.xml", "CARGO-001 an own pallet as the fill type's pallet is skipped: the shop pallet")
    eq(r[3], "/data/nothingPallet.xml", "CARGO-001 an empty pallet name is skipped too")


@test
def loading_the_model():
    g = game()
    r = g.run("""
        sourceXML(FED, "pallets/cheese.i3d", 3)
        DEFER_I3D = true
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        PalletDepotGoodsLook.update(v, 5)                    -- still loading: no second load
        local load = I3D_LOADS[1]
        local req = v.palletDepotGoodsRequest
        VEHICLE_XML["/data/eggPallet.xml"] = {["vehicle.base.filename"] = "$data/objects/eggs/eggPallet.i3d",
            ["vehicle.base.size#width"] = 0.01, ["vehicle.base.size#length"] = 0.02, ["vehicle.base.size#height"] = 0.1}
        local w = ownPallet(6, 1000, 1, 0.364)
        PalletDepotGoodsLook.update(w)
        local small = w.palletDepotGoodsRequest
        VEHICLE_XML["/data/eggPallet.xml"] = {["vehicle.base.filename"] = "$data/objects/eggs/eggPallet.i3d"}
        local u = ownPallet(6, 1000, 1, 0.364)
        PalletDepotGoodsLook.update(u)
        local defaults = u.palletDepotGoodsRequest
        return #I3D_LOADS, load.filename, load.onCreate, load.physics, load.callback ~= nil, req.width, req.length, req.height,
            I3D_LOADS[2].filename, small.width, small.length, small.height, defaults.width, defaults.length, defaults.height
    """)
    eq(r[0], 3, "CARGO-002 the model is loaded once per pallet and product")
    eq(r[1:5], ("/mods/FS25_Fed/pallets/cheese.i3d", False, False, True),
       "CARGO-002 loaded in the background, relative to its mod, without scripts or physics")
    eq(r[5:8], (1.3, 0.9, 1.0), "CARGO-002 the base size from its XML")
    eq(r[8], "/game/data/objects/eggs/eggPallet.i3d", "CARGO-002 $data paths resolved to the game's data folder")
    eq(r[9:12], (0.1, 0.1, 0.154), "CARGO-002 at least 0.1 x 0.1 x 0.154 m")
    eq(r[12:], (1.3, 0.9, 1.3), "CARGO-002 default 1.3 x 0.9 x 1.3 m")


@test
def no_model_no_goods():
    g = game()
    r = g.run("""
        local v = ownPallet(9, 1000, 1, 0.364)
        PalletDepotGoodsLook.update(v)
        PalletDepotGoodsLook.update(v)
        local other = {configFileName = "/data/eggPallet.xml", ft = 6, spec_pallet = {contents = {}},
            getFillUnitFillType = function() return 6 end}
        PalletDepotGoodsLook.update(other)
        local unknown = ownPallet(0, 1000, 1, 0.364)
        PalletDepotGoodsLook.update(unknown)
        return logCount("No original pallet for fill type 9; no substitute cartons will be drawn"), #I3D_LOADS,
            v.palletDepotGoodsNodes, other.palletDepotGoodsRequest, unknown.palletDepotGoodsRequest
    """)
    eq(r[0:3], (1, 0, None), "CARGO-002 a product without any model shows no goods; the log says so once")
    eq(r[3:], (None, None), "CARGO-002 nothing for pallets that are not own pallets, or for no product")


@test
def failed_and_late_loads():
    g = game()
    r = g.run("""
        sourceXML(FED, "pallets/cheese.i3d", 3)
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)                         -- the model is missing
        PalletDepotGoodsLook.update(v)
        local warned = logCount("Could not load product geometry /mods/FS25_Fed/pallets/cheese.i3d")
        local failedRelease = I3D_RELEASES[I3D_LOADS[1].id]
        SHARED_I3D["/mods/FS25_Fed/pallets/cheese.i3d"] = sourceModel({0.144, 0.364, 0.584})
        DEFER_I3D = true
        local d = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(d)
        local late = I3D_LOADS[#I3D_LOADS]
        d.isDeleted = true
        finishI3D(late)
        local deletedScene = 0
        for id in pairs(DELETED) do if NODES[id].name == "scene" then deletedScene = deletedScene + 1 end end
        -- product changed while loading
        local c = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(c)
        local first = I3D_LOADS[#I3D_LOADS]
        c.ft = 6
        VEHICLE_XML["/data/eggPallet.xml"] = {["vehicle.base.filename"] = "/data/egg.i3d"}
        PalletDepotGoodsLook.update(c)
        local releasedAtChange = I3D_RELEASES[first.id]
        finishI3D(first)
        return warned, failedRelease, I3D_RELEASES[late.id], deletedScene, releasedAtChange, I3D_RELEASES[first.id],
            cargoOf(c, 1) == nil, logCount("Could not load product geometry")
    """)
    eq(r[0:2], (1, 1), "CARGO-003 a model that cannot be loaded is logged once and released")
    eq(r[2:4], (1, 1), "CARGO-003 a model arriving after the pallet was deleted is deleted and released")
    eq(r[4:7], (1, 1, True), "CARGO-003 a model arriving after a product change is released once and not drawn")
    eq(r[7], 1, "CARGO-003 no warnings for discarded loads")


@test
def load_for_a_dropped_request():
    g = game()
    r = g.run("""
        sourceXML(FED, "pallets/cheese.i3d", 3)
        SHARED_I3D["/mods/FS25_Fed/pallets/cheese.i3d"] = sourceModel({0.144, 0.364, 0.584})
        DEFER_I3D = true
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local load = I3D_LOADS[#I3D_LOADS]
        v.palletDepotGoodsRequest = nil                        -- the pallet no longer waits for this model
        finishI3D(load)
        local deletedScene = 0
        for id in pairs(DELETED) do if NODES[id].name == "scene" then deletedScene = deletedScene + 1 end end
        return I3D_RELEASES[load.id], deletedScene, cargoOf(v, 1) == nil, v.palletDepotGoodsNodes == nil
    """)
    eq(r, (1, 1, True, True), "CARGO-003 a model that arrives after its request was dropped is deleted, released and not drawn")


@test
def visual_only_layers():
    g = game()
    r = g.run("""
        sourceXML(FED, "pallets/cheese.i3d", 3)
        SHARED_I3D["/mods/FS25_Fed/pallets/cheese.i3d"] = sourceModel({0.144, 0.444, 0.744})
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local out = {}
        local shapesOk = true
        for i = 1, 6 do
            local cargo = cargoOf(v, i)
            local function walk(id)
                local n = NODES[id]
                if n.shape and (n.compound or n.body ~= "NONE" or n.collisionGroup ~= 0) then shapesOk = false end
                for _, c in ipairs(n.children) do walk(c) end
            end
            walk(cargo)
            local s, t = NODES[cargo].scale, NODES[cargo].translation
            out[i] = {s[1], s[2], s[3], t[2], NODES[find(cargo, "obj1")].visible, NODES[find(cargo, "obj2")].visible,
                NODES[find(cargo, "obj3")].visible}
        end
        local layer2, layer6 = out[2], out[6]
        return shapesOk, #NODES[layerNode(v, 1)].children, out[1][1], out[1][2], out[1][3], out[1][4], layer2[4], layer6[4],
            out[1][5], out[1][6], out[1][7], NODES[find(cargoOf(v, 1), "wood")].visible, #CLONES, CLONES[1].physics, CLONES[1].onCreate
    """)
    eq(r[0], True, "CARGO-010 no shape of the goods is a compound child, has a body or collides")
    eq(r[1], 1, "CARGO-011 one copy per layer")
    pitch, source_pitch, deck = (1.464 - 0.144) / 6, 0.3, 0.144
    sy = pitch / source_pitch
    close(r[2], 1.2 / 1.3, "CARGO-011 scaled to the pallet's width")
    close(r[3], sy, "CARGO-011 scaled to one layer's height (0.22 m layer, 0.3 m source row)")
    close(r[4], 0.8 / 0.9, "CARGO-011 scaled to the pallet's length")
    center = 0.144 + 0.11
    for i, y in ((1, r[5]), (2, r[6]), (6, r[7])):
        close(y, deck + (i - 1) * pitch - (center - source_pitch / 2) * sy, "CARGO-011 layer %d placed on its layer" % i)
    eq(r[8:11], (True, False, False), "CARGO-011 each copy shows only the lowest row")
    eq(r[11], False, "CARGO-016 the model's own wood is hidden")
    eq(r[12:], (6, False, False), "CARGO-010 copies without physics or scripts")


@test
def rows_measured():
    g = game()
    r = g.run("""
        local f = PalletDepotGoodsLook.measureRows
        local function objs(ys) local o = {} for i, y in ipairs(ys) do o[i] = {y = y} end return o end
        local a1, a2 = f(objs({0.74, 0.3, 0.31, 0.52, 0.53}), 1.0)
        local b1, b2 = f(objs({0.4, 0.42}), 1.0)
        local c1, c2 = f(objs({0.3}), 0.15)
        local d1, d2 = f(objs({0.3, 0.332}), 1.0)
        return a1, a2, b1, b2, c1, c2, d1, d2
    """)
    close(r[0], 0.3, "CARGO-012 the lowest row")
    close(r[1], 0.22, "CARGO-012 rows within 0.03 m are one row; the row height is the first two rows' distance")
    close(r[2], 0.4, "CARGO-012 one row")
    close(r[3], 1.0 - 0.144, "CARGO-012 one row: the model's height above the deck")
    close(r[5], 0.01, "CARGO-012 at least 0.01 m")
    close(r[7], 0.032, "CARGO-012 rows more than 0.03 m apart are separate")


BONES_I3D = """<i3D name="x"><Scene>
  <Shape name="palletRoot" nodeId="10">
    <TransformGroup name="content" nodeId="11">
      <TransformGroup name="obj1" nodeId="12"/><TransformGroup name="obj2" nodeId="13"/><TransformGroup name="obj3" nodeId="14"/>
    </TransformGroup>
    <Shape name="goodsMesh" nodeId="20" skinBindNodeIds="12 13 14"/>
  </Shape></Scene></i3D>"""


def bones_game(i3d, model_lua, extra=""):
    g = game()
    g.g.XML_FILES[i3d] = g.table(xml_values(BONES_I3D))
    g.run("""
        sourceXML(FED, "%s", 3)
        SHARED_I3D["%s"] = %s
        %s
    """ % (i3d.replace("/mods/FS25_Fed/", ""), i3d, model_lua, extra))
    return g


@test
def bones_drawn_whole():
    g = bones_game("/mods/FS25_Fed/pallets/cheese.i3d", "sourceModel({0.144, 0.444, 0.744})")
    r = g.run("""
        local names = PalletDepotGoodsLook.getBoneNames("/mods/FS25_Fed/pallets/cheese.i3d")
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local cargo = cargoOf(v, 1)
        local s1 = shallowCopy(NODES[cargo].scale)
        v.palletDepotShownLayers = 3
        PalletDepotGoodsLook.update(v, 5)
        local s2, t2 = shallowCopy(NODES[cargo].scale), NODES[cargo].translation[2]
        v.palletDepotShownLayers = 0
        PalletDepotGoodsLook.update(v, 5)
        local s3 = NODES[cargo].scale[2]
        local others = #NODES[layerNode(v, 2)].children
        -- without separate objects: whole too
        sourceXML("/data/eggPallet.xml", "/data/egg.i3d", 0)
        SHARED_I3D["/data/egg.i3d"] = sourceModel({})
        local e = ownPallet(6, 2500, 3, 0.804)
        PalletDepotGoodsLook.update(e)
        return names.obj1, names.obj3, names.content, s1[1], s1[2], s1[3], s2[2], t2, s3, others, cargoOf(e, 1) ~= nil,
            #NODES[layerNode(e, 2)].children, e.palletDepotGoodsWhole ~= nil
    """)
    eq(r[0:3], (True, True, None), "CARGO-013 bone names from the model's i3d")
    sy = (1.464 - 0.144) / (1.0 - 0.144)
    close(r[3], 1.2 / 1.3, "CARGO-013 fitted to the pallet's width")
    close(r[4], sy, "CARGO-013 fitted to the height above the deck")
    close(r[5], 0.8 / 0.9, "CARGO-013 fitted to the pallet's length")
    close(r[6], sy * 0.5, "CARGO-013 the height follows the shown layers' share (3 of 6)")
    close(r[7], 0.144 * (1 - sy * 0.5), "CARGO-013 standing on the deck")
    close(r[8], sy * 0.001, "CARGO-013 at least 0.001")
    eq(r[9], 0, "CARGO-013 drawn once, on the first layer")
    eq(r[10:], (True, 0, True), "CARGO-013 goods without separate objects are drawn whole")


@test
def plank_stack():
    i3d = "/game/data/objects/pallets/boardsStackPallet/boardsStackPallet.i3d"
    g = game()
    g.g.XML_FILES[i3d] = g.table(xml_values(BONES_I3D))
    r = g.run("""
        sourceXML(FED, "$data/objects/pallets/boardsStackPallet/boardsStackPallet.i3d", 3)
        SHARED_I3D["%s"] = sourceModel({0.144, 0.444, 0.744}, {plank = true})
        SHARED_I3D["/mods/FS25_PalletDepot/vehicles/plankCargoMaterial.i3d"] = function()
            local s = node({name = "plankScene"})
            node({name = "plankCarrier", parent = s, shape = true, materials = {777}})
            return s
        end
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local cargo = cargoOf(v, 1)
        local shape = find(cargo, "boardsStack1")
        local p1 = shallowCopy(NODES[shape].params.cargoScale)
        v.palletDepotShownLayers = 3
        PalletDepotGoodsLook.update(v, 5)
        local p2 = NODES[shape].params.cargoScale
        local t, sphere = NODES[cargo].translation, NODES[shape].sphere
        local syncLoad
        for _, l in ipairs(I3D_LOADS) do if l.sync then syncLoad = l end end
        return NODES[shape].materials[1], p1[1], p1[2], p1[3], p2[2], t[1], t[2], t[3], sphere[2], sphere[4],
            NODES[cargo].scale[1], NODES[cargo].scale[2], syncLoad.onCreate, syncLoad.physics, I3D_RELEASES[syncLoad.id]
    """ % i3d)
    lo, hi = (-0.6065325737, 0.1446710825, -0.4158901572), (0.6073279977, 0.6446714997, 0.4158901572)
    sx, sy, sz = 1.2 / (hi[0] - lo[0]), (1.464 - 0.144) / (hi[1] - lo[1]), 0.8 / (hi[2] - lo[2])
    eq(r[0], 777, "CARGO-014 the material of plankCargoMaterial.i3d")
    close(r[1], sx, "CARGO-014 shader width scale from the measured bounds")
    close(r[2], sy, "CARGO-014 shader height scale from the measured bounds")
    close(r[3], sz, "CARGO-014 shader length scale from the measured bounds")
    close(r[4], sy * 0.5, "CARGO-014 the height follows the shown layers")
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    close(r[5], -cx * sx, "CARGO-014 centered in width")
    close(r[6], 0.144 - lo[1] * sy * 0.5, "CARGO-014 standing on the deck")
    close(r[7], -cz * sz, "CARGO-014 centered in length")
    close(r[8], lo[1] * sy * 0.5, "CARGO-014 the bounding sphere follows the shader")
    close(r[9], 0.9 * max(sx, sy * 0.5, sz), "CARGO-014 the bounding sphere grows with the shader")
    eq(r[10:12], (1, 1), "CARGO-014 the plank skeleton is never scaled")
    eq(r[12:], (False, False, 1), "CARGO-014 the material carrier loads without scripts or physics and is released")


@test
def plank_without_material():
    i3d = "/game/data/objects/pallets/boardsStackPallet/boardsStackPallet.i3d"
    g = game()
    g.g.XML_FILES[i3d] = g.table(xml_values(BONES_I3D))
    r = g.run("""
        sourceXML(FED, "$data/objects/pallets/boardsStackPallet/boardsStackPallet.i3d", 3)
        SHARED_I3D["%s"] = sourceModel({0.144, 0.444, 0.744}, {plank = true})
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local cargo = cargoOf(v, 1)
        return logCount("Could not load plank cargo material"), NODES[cargo].scale[1], NODES[find(cargo, "boardsStack1")].params.cargoScale
    """ % i3d)
    eq(r[0], 1, "CARGO-014 without the material the log warns")
    close(r[1], 1.2 / 1.3, "CARGO-014 and the planks are scaled like other goods")
    eq(r[2], None, "CARGO-014 no shader scale then")


SKIN_CARRIER = """
    SHARED_I3D["/mods/FS25_PalletDepot/vehicles/skinnedCargoMaterial.i3d"] = function()
        local s = node({name = "skinScene"})
        node({name = "skinCarrier", parent = s, shape = true, materials = {888}})
        return s
    end
"""


@test
def skinned_goods():
    g = bones_game("/mods/FS25_Fed/pallets/cheese.i3d", "sourceModel({0.144, 0.444, 0.744}, {skinned = true})", SKIN_CARRIER)
    r = g.run("""
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        v.palletDepotShownLayers = 6
        PalletDepotGoodsLook.update(v, 5)
        local cargo = cargoOf(v, 1)
        local mesh, mesh2 = find(cargo, "goodsMesh"), find(cargo, "goodsMesh2")
        local m = NODES[mesh].materials[1]
        local maps = MATERIAL_MAPS[m]
        local bone3 = find(cargo, "obj3")
        local rigid = find(cargo, "palletDepotRigidCargo")
        local wood = find(cargo, "wood")
        local p = NODES[mesh].params
        return maps.diffuse, maps.normal, maps.gloss, maps.base, NODES[mesh2].materials[1] == m,
            NODES[bone3].scale[1], NODES[bone3].scale[2], NODES[bone3].translation[2],
            NODES[rigid].scale[1], NODES[rigid].scale[2], NODES[wood].parent == rigid, NODES[cargo].scale[2],
            p.cargoScale[1], p.cargoScale[2], p.cargoOffset ~= nil, p.cargoRow0[1], p.cargoRow1[2], p.cargoRow2[3]
    """)
    sy = (1.464 - 0.144) / (1.0 - 0.144)
    eq(r[0:4], ("/fed/cheese_diffuse.dds", "/fed/cheese_normal.dds", "/fed/cheese_specular.dds", 888),
       "CARGO-015 the carrier's material with the product's own maps")
    eq(r[4], True, "CARGO-015 the material is made once per set of maps")
    eq(r[5:7], (1, 1), "CARGO-015 no bone is scaled")
    close(r[7], 0.144 * (1 - sy) + sy * 0.744, "CARGO-015 each bone moves to its fitted spot")
    close(r[8], 1.2 / 1.3, "CARGO-015 the other parts move under one scaled node (width)")
    close(r[9], sy, "CARGO-015 the other parts move under one scaled node (height)")
    eq(r[10], True, "CARGO-015 the model's other parts hang under that node")
    eq(r[11], 1, "CARGO-015 the goods' root is not scaled")
    close(r[12], 1.2 / 1.3, "CARGO-015 shader scale (width)")
    close(r[13], sy, "CARGO-015 shader scale (height)")
    eq(r[14:], (True, 1, 1, 1), "CARGO-015 shader offset and rotation rows")


@test
def goat_milk_and_missing_carrier():
    goat = "/mods/FS25_Fed/goatMilkCanPallet/goatMilkCanPallet.i3d"
    g = bones_game(goat, "sourceModel({0.144, 0.444, 0.744}, {skinned = true})", SKIN_CARRIER)
    r = g.run("""
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local cargo = cargoOf(v, 1)
        return find(cargo, "palletDepotRigidCargo") == nil, NODES[cargo].scale[1], NODES[find(cargo, "goodsMesh")].materials[1]
    """)
    eq(r[0], True, "CARGO-015 the goat milk can pallet is left out")
    close(r[1], 1.2 / 1.3, "CARGO-015 the goat milk cans are scaled whole")
    eq(r[2], 401, "CARGO-015 the goat milk cans keep their material")
    g = bones_game("/mods/FS25_Fed/pallets/cheese.i3d", "sourceModel({0.144, 0.444, 0.744}, {skinned = true})")
    r = g.run("""
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local w = ownPallet(5, 2500, 3, 0.804)
        PalletDepotGoodsLook.update(w)
        local cargo = cargoOf(v, 1)
        return logCount("Could not load skinned cargo material"), find(cargo, "palletDepotRigidCargo") == nil, NODES[cargo].scale[1]
    """)
    eq(r[0:2], (1, True), "CARGO-015 without the carrier the log warns once")
    close(r[2], 1.2 / 1.3, "CARGO-015 and the goods are scaled whole")


@test
def wood_kept_when_it_holds_the_goods():
    g = game()
    r = g.run("""
        sourceXML(FED, "pallets/cheese.i3d", 3)
        SHARED_I3D["/mods/FS25_Fed/pallets/cheese.i3d"] = sourceModel({0.144, 0.444, 0.744}, {woodHoldsGoods = true})
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        return NODES[find(cargoOf(v, 1), "wood")].visible
    """)
    eq(r, True, "CARGO-016 the wood stays when the goods are part of it")


@test
def shaders_and_carriers():
    def params(rel):
        return [p.get("name") for p in ET.parse(ROOT / rel).getroot().findall("Parameters/Parameter")]
    eq(params("shaders/skinnedCargoFit.xml"), ["cargoScale", "cargoOffset", "cargoRow0", "cargoRow1", "cargoRow2"],
       "CARGO-017 the skinned fit shader's parameters")
    eq(params("shaders/plankCargoScale.xml"), ["cargoScale"], "CARGO-017 the plank shader's parameter")
    for carrier, shader in (("vehicles/skinnedCargoMaterial.i3d", "../shaders/skinnedCargoFit.xml"),
                            ("vehicles/plankCargoMaterial.i3d", "../shaders/plankCargoScale.xml")):
        root = ET.parse(ROOT / carrier).getroot()
        files = {f.get("fileId"): f.get("filename") for f in root.findall("Files/File")}
        material = root.find("Materials/Material")
        eq(files[material.get("customShaderId")], shader, "CARGO-017 %s uses its shader" % carrier)
        check((ROOT / "vehicles" / shader).resolve().is_file(), "CARGO-017 the shader file exists")
    # the script sets exactly these parameters
    code = (ROOT / "scripts/PalletDepotGoodsLook.lua").read_text(encoding="utf-8")
    import re
    eq(sorted(set(re.findall(r'setShaderParameter\([^,]+, "(\w+)"', code))),
       ["cargoOffset", "cargoRow0", "cargoRow1", "cargoRow2", "cargoScale"], "CARGO-017 the parameters the script sets")


@test
def clearing():
    g = bones_game("/mods/FS25_Fed/pallets/cheese.i3d", "sourceModel({0.144, 0.444, 0.744})")
    r = g.run("""
        local v = ownPallet(5, 5000, 6, 1.464)
        PalletDepotGoodsLook.update(v)
        local cargo, id = cargoOf(v, 1), v.palletDepotGoodsRequest.id
        SHARED_I3D["/data/egg.i3d"] = sourceModel({0.144})
        sourceXML("/data/eggPallet.xml", "/data/egg.i3d", 1)
        v.ft = 6
        PalletDepotGoodsLook.update(v)
        local changed = DELETED[cargo] == true and I3D_RELEASES[id] == 1
        local cargo2, id2 = cargoOf(v, 1), v.palletDepotGoodsRequest.id
        Pallet.onDelete(v)
        local deleted = DELETED[cargo2] == true and I3D_RELEASES[id2] == 1 and v.palletDepotGoodsNodes == nil
        -- the bone list of a model is read once; an unreadable model has none
        local reads = 0
        local load = loadXMLFile
        loadXMLFile = function(...) reads = reads + 1 return load(...) end
        PalletDepotGoodsLook.getBoneNames("/mods/FS25_Fed/pallets/cheese.i3d")
        local none = PalletDepotGoodsLook.getBoneNames("/nowhere.i3d")
        PalletDepotGoodsLook.getBoneNames("/nowhere.i3d")
        return changed, deleted, reads, next(none)
    """)
    eq(r[0], True, "CARGO-020 a product change deletes the drawn goods and releases the model")
    eq(r[1], True, "CARGO-020 a deleted pallet loses its goods and releases its model")
    eq(r[2:], (1, None), "CARGO-020 bone lists are kept for the session; an unreadable model has no bones")
