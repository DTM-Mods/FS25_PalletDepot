"""docs/specs/stack.md: whole goods layers, the stacking collision, Universal Autoload sizes."""
from harness import Game, check, close, eq, test

SETUP = """
    function layered(size, layers, file)
        local objects = {}
        for i = 1, layers do objects[i] = {node = node({name = "goodsLayer" .. i}), isActive = true} end
        local v = {configFileName = file or string.format("/mods/FS25_PalletDepot/vehicles/depotPallet%d.xml", size),
            spec_pallet = {fillUnitIndex = 1, contents = {{fillUnitIndex = 1, objects = objects}}},
            spec_fillUnit = {fillUnits = {{capacity = size, fillLevel = size, fillType = 5}}},
            belts = 0, anim = {}, objects = objects}
        function v:setPalletTensionBeltNodesDirty() self.belts = self.belts + 1 end
        function v:getAnimationExists(name) return name == "fillAnimation" end
        function v:stopAnimation(name, noEventSend) table.insert(self.anim, {"stop", name, noEventSend}) end
        function v:setAnimationTime(name, t, update, send) table.insert(self.anim, {"time", name, t}) self.time = t end
        function v:setAnimationStopTime(name, t) table.insert(self.anim, {"stopTime", name, t}) self.stopTime = t end
        function v:getFillUnitFillType() return FillType.UNKNOWN end
        return v
    end
    function visible(v)
        local n = 0
        for i, o in ipairs(v.objects) do
            if o.isActive and NODES[o.node].visible then n = n + 1 end
            if o.isActive ~= NODES[o.node].visible then return -1 end
        end
        return n
    end
    function at(v, liters) v.spec_fillUnit.fillUnits[1].fillLevel = liters PalletDepotStack.update(v, 1) return visible(v) end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def whole_layers():
    g = game()
    r = g.run("""
        local v = layered(5000, 6)
        local full, half, overHalf, one, empty = at(v, 5000), at(v, 2500), at(v, 2501), at(v, 1), at(v, 0)
        local exact = at(v, 5000 * 4 / 6)
        local small = layered(1000, 1)
        local third = layered(2500, 3)
        local float = at(third, 1666.6666666666672)      -- 2 layers' worth, 4e-16 over in floating point
        return full, half, overHalf, one, empty, exact, at(small, 1), at(small, 0), float
    """)
    eq(r[:5], (6, 3, 4, 1, 0), "STACK-001 the fill share times the layers, rounded up; one layer when not empty; none empty")
    eq(r[5], 4, "STACK-001 a tiny rounding error does not add a layer")
    eq(r[6:8], (1, 0), "STACK-001 one-layer pallet")
    eq(r[8], 2, "STACK-001 a tiny rounding error does not add a layer (2,500 L, 3 layers)")


@test
def belts_only_on_change():
    g = game()
    r = g.run("""
        local v = layered(2500, 3)
        at(v, 2500)
        local first = v.belts
        at(v, 2400)                     -- still 3 layers
        local same = v.belts
        at(v, 800)                      -- 1 layer: two layers change
        return first, same, v.belts
    """)
    eq(r, (0, 0, 2), "STACK-001 visibility and tension belts change only for layers that change")


@test
def collision_animation():
    g = game()
    r = g.run("""
        local v = layered(5000, 6)
        at(v, 2500)
        local a = v.anim
        local firstStop, prime, time, stopTime = a[1], a[2], a[3], a[4]
        v.anim = {}
        at(v, 0)
        local secondFirst = v.anim[2]
        return firstStop[1], firstStop[3], prime[1], prime[3], time[3], stopTime[1], stopTime[3], v.time, secondFirst[3], #v.anim
    """)
    eq(r[0:2], ("stop", True), "STACK-002 the animation is stopped without a network event")
    eq(r[2:4], ("time", 1), "STACK-002 the first time it is put to its end first")
    close(r[4], (0.5 - 0.001) / 0.999, "STACK-002 3 of 6 layers: time (0.5 - 0.001) / 0.999")
    eq(r[5], "stopTime", "STACK-002 the stop time is set")
    close(r[6], (0.5 - 0.001) / 0.999, "STACK-002 the stop time is the same time")
    close(r[7], 0, "STACK-002 empty: scale 0.001, time 0")
    close(r[8], 0, "STACK-002 later calls go straight to the time (no priming)")
    eq(r[9], 3, "STACK-002 stop, time and stop time only")


@test
def hooks():
    g = game()
    r = g.run("""
        local v = layered(5000, 6)
        v.spec_fillUnit.fillUnits[1].fillLevel = 1000
        Pallet.onFillUnitFillLevelChanged(v, 1)
        local afterChange = visible(v)
        FillUnit.addFillUnitFillLevel(v, 1, 1, 2000, 5)          -- the game's change first, then the layers
        local afterAdd = visible(v)
        v.isDeleted = true
        FillUnit.addFillUnitFillLevel(v, 1, 1, 2000, 5)
        local deleted = visible(v)
        v.isDeleted = false
        v.spec_fillUnit.fillUnits[1].fillLevel = 5000
        FillUnit.onPostLoad(v)
        local fillUnitPost = visible(v)
        v.spec_fillUnit.fillUnits[1].fillLevel = 10
        Pallet.onPostLoad(v)
        return afterChange, afterAdd, deleted, fillUnitPost, visible(v)
    """)
    eq(r[0], 2, "STACK-003 after the game's fill level change")
    eq(r[1], 4, "STACK-003 after a fill level change, with the new level")
    eq(r[2], 4, "STACK-003 not for a pallet being deleted")
    eq(r[3], 6, "STACK-003 after the fill unit's post-load")
    eq(r[4], 1, "STACK-003 after the pallet's post-load")


@test
def other_pallets_untouched():
    g = game()
    r = g.run("""
        local other = layered(1000, 4, "/data/carrotPallet.xml")
        at(other, 1)
        local noContents = layered(1000, 1)
        noContents.spec_pallet.contents = nil
        PalletDepotStack.update(noContents, 1)
        local noCapacity = layered(1000, 2)
        noCapacity.spec_fillUnit.fillUnits[1].capacity = 0
        local z = at(noCapacity, 0)
        return visible(other), #other.anim, #noContents.anim, z, #noCapacity.anim
    """)
    eq(r, (4, 0, 0, 2, 0), "STACK-004 other pallets, pallets without contents and fill units without capacity unchanged")


AUTOLOAD = """
    function ownPallet(scaleY)
        local collision = node({name = "contentCollision", translation = {0, 0.144, 0}})
        NODES[collision].scale = {1, scaleY, 1}
        return {configFileName = "/mods/FS25_PalletDepot/vehicles/depotPallet5000.xml",
            size = {width = 1.2, length = 0.8, height = 1.464}, i3dMappings = {contentCollision = {nodeId = collision}}}
    end
    MEASURED = {sizeX = 1.3, sizeY = 1.6, sizeZ = 0.95, width = 0.95, length = 1.3, offset = {x = 0.05, y = 0.1, z = 0.05}, type = "EURO_PALLET"}
"""


@test
def autoload_size():
    g = game()
    r = g.run(AUTOLOAD + """
        local t = PalletDepotStack.getAutoloadType(ownPallet(0.5), MEASURED)
        return t.sizeX, t.sizeZ, t.width, t.length, t.sizeY, t.offset.x, t.offset.y, t.offset.z, t.type, t ~= MEASURED,
            MEASURED.sizeX, MEASURED.sizeY, MEASURED.offset.x
    """)
    eq(r[:4], (1.2, 0.8, 0.8, 1.2), "STACK-010 the pallet's footprint; width the smaller, length the larger")
    close(r[4], 0.144 + (1.464 - 0.144) * 0.5, "STACK-010 deck plus the collision's share of the rest")
    eq(r[5:9], (0, 0, 0, "EURO_PALLET"), "STACK-010 no offset; the rest of the measurement copied")
    eq(r[9:], (True, 1.3, 1.6, 0.05), "STACK-010 a copy: Universal Autoload's cached measurement is unchanged")


@test
def autoload_keeps_its_own():
    g = game()
    r = g.run(AUTOLOAD + """
        local other = {configFileName = "/data/woodBeamPallet.xml", size = {width = 1, length = 1, height = 1}}
        local noMapping = ownPallet(1); noMapping.i3dMappings = {}
        local zero = ownPallet(1); zero.i3dMappings.contentCollision.nodeId = 0
        local noRecord = ownPallet(1); noRecord.i3dMappings = nil
        local noSize = ownPallet(1); noSize.size = nil
        local f = PalletDepotStack.getAutoloadType
        return f(other, MEASURED) == MEASURED, f(ownPallet(1), nil), f(noMapping, MEASURED) == MEASURED,
            f(zero, MEASURED) == MEASURED, f(noRecord, MEASURED) == MEASURED, f(noSize, MEASURED) == MEASURED
    """)
    eq(r, (True, None, True, True, True, True), "STACK-011 others, no measurement yet, no collision node: their own")


@test
def autoload_installed_once():
    g = game()
    r = g.run(AUTOLOAD + """
        local calls = 0
        local UAL = {getContainerType = function(object) calls = calls + 1 return MEASURED end}
        PalletDepotStack.installAutoload()                 -- not installed yet: nothing
        local before = PalletDepotStack.autoloadInstalled
        FS25_UniversalAutoload = {UniversalAutoload = UAL}
        local original = UAL.getContainerType
        Mission00.loadMission00Finished(g_currentMission)
        local wrapped = UAL.getContainerType
        PalletDepotStack.installAutoload()
        local own = UAL.getContainerType(ownPallet(1))
        local none = UAL.getContainerType(nil)
        return before, wrapped ~= original, UAL.getContainerType == wrapped, own.sizeX, none == MEASURED, calls
    """)
    eq(r[0], None, "STACK-012 without Universal Autoload nothing is installed")
    eq(r[1:3], (True, True), "STACK-012 wrapped when the mission has loaded, and only once")
    eq(r[3:], (1.2, True, 2), "STACK-012 the wrapper corrects own pallets and passes nil objects through")
