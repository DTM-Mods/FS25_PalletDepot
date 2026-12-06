"""docs/specs/collect.md: Collect lost pallets (PalletDepotCollect)."""
import xml.etree.ElementTree as ET

from harness import ROOT, Game, check, eq, test

SETUP = """
    addFillType(5, "CHEESE", "Cheese", nil)
    addFillType(6, "FLOUR", "Flour", nil)
    addFillType(9, "WOOL", "Wool", nil)
    function hub(levels, capacity)
        return newProductionPoint({hub = true, name = "Hub", products = {{fillType = 5}, {fillType = 6}},
            levels = levels, capacity = capacity})
    end
    -- a pallet on the map; units: {{fillType, liters}, ...}; o.mount: dynamicMountType; o.notPallet: a bale
    function pallet(farm, units, o)
        o = o or {}
        local v = {isPallet = not o.notPallet, farm = farm, units = units, deleted = 0, dynamicMountType = o.mount,
            isDeleting = o.deleting}
        function v:getFillUnits() return self.units end
        function v:getFillUnitFillLevel(i) return self.units[i][2] end
        function v:getFillUnitFillType(i) return self.units[i][1] end
        function v:getOwnerFarmId() return self.farm end
        function v:delete()          -- as the game: the vehicle leaves the vehicle system's list
            self.deleted = self.deleted + 1
            local list = g_currentMission.vehicleSystem.vehicles
            for i, x in ipairs(list) do if x == self then table.remove(list, i) break end end
        end
        table.insert(g_currentMission.vehicleSystem.vehicles, v)
        return v
    end
    function loadHub(pp) return ProductionPoint.load(pp, {}, newProductionXML({}), "k", "FS25_PalletDepot") end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


def panel_parts(rel):
    root = ET.parse(ROOT / rel).getroot()
    return root.findall("dynamicallyLoadedParts/dynamicallyLoadedPart")


@test
def panel_in_both_hubs():
    lua_panel = tuple(game().run("local p = PalletDepotCollect.PANEL return p[1], p[2], p[3]"))
    for rel in ("placeables/depot_food.xml", "placeables/depot_goods.xml"):
        parts = panel_parts(rel)
        eq(len(parts), 1, "COLLECT-001 %s loads one part" % rel)
        part = parts[0]
        eq(part.get("filename"), "$data/placeables/rudolfHormann/controlPanel/controlPanel.i3d",
           "COLLECT-001 %s: the game's Hörmann control panel" % rel)
        eq(part.get("linkNode"), None, "COLLECT-001 %s: on the building's root" % rel)
        eq(tuple(float(v) for v in part.get("position").split()), (13.9, 0.05, 6.4),
           "COLLECT-001 %s: in the front right corner of the hall" % rel)
        eq(part.get("rotation"), "0 180 0", "COLLECT-001 %s: turned to face into the hall" % rel)
        eq(tuple(float(v) for v in part.get("position").split()), lua_panel,
           "COLLECT-001 %s: the script uses the same spot" % rel)


@test
def prompt():
    g = game()
    r = g.run("""
        local h = hub()
        h.owningPlaceable.rootNode = node({translation = {100, 10, 200}})
        loadHub(h)
        local a = ACTIVATABLES[1]
        local player = {rootNode = node({translation = {100 + 13.9 + 1.9, 15, 200 + 6.4}})}
        function player:getCurrentVehicle() return self.vehicle end
        g_localPlayer = player
        local near = a:getIsActivatable()                       -- 1.9 m away, 5 m higher: measured flat
        setTranslation(player.rootNode, 100 + 13.9, 10, 200 + 6.4 + 2.1)
        local far = a:getIsActivatable()
        setTranslation(player.rootNode, 100 + 13.9, 10, 200 + 6.4 + 1.5)
        player.vehicle = {}
        local inVehicle = a:getIsActivatable()
        player.vehicle = nil
        g_currentMission.farmId = 2
        local otherFarm = a:getIsActivatable()
        g_currentMission.farmId = 1
        PERMISSION = false
        local noPermission = a:getIsActivatable()
        PERMISSION = true
        local again = a:getIsActivatable()
        g_localPlayer = nil
        local noPlayer = a:getIsActivatable()
        h.owningPlaceable.rootNode = nil
        return a.activateText, near, far, inVehicle, otherFarm, noPermission, again, noPlayer,
            a:getDistance(0, 0, 0) == math.huge
    """)
    eq(r[0], "Collect lost pallets", "COLLECT-003 the prompt's text")
    eq(r[1:3], (True, False), "COLLECT-003 within 2 m of the panel along the ground, not beyond")
    eq(r[3:6], (False, False, False), "COLLECT-003 not in a vehicle, not for another farm, not without permission")
    eq(r[6], True, "COLLECT-003 on foot, own farm, with permission: shown")
    eq(r[7:], (False, True), "COLLECT-003 no player (dedicated server), no building node: nothing")


@test
def prompt_registered_once_and_removed():
    g = game()
    r = g.run("""
        local h = hub()
        loadHub(h)
        loadHub(h)
        local once = #ACTIVATABLES
        local factory = newProductionPoint({products = {{fillType = 5}}})
        ProductionPoint.load(factory, {}, {}, "k", "FS25_X")
        local withFactory = #ACTIVATABLES
        ProductionPoint.delete(h)
        local afterDelete = #ACTIVATABLES
        LOAD_SUCCESS = false
        loadHub(hub())
        local failed = #ACTIVATABLES
        LOAD_SUCCESS = true
        becomeDedicatedServer()
        loadHub(hub())
        return once, withFactory, afterDelete, failed, #ACTIVATABLES
    """)
    eq(r[:2], (1, 1), "COLLECT-004 one prompt per hub, none for other productions")
    eq(r[2], 0, "COLLECT-004 removed with the hub")
    eq(r[3:], (0, 0), "COLLECT-004 none when the hub failed to load or on a dedicated server")


@test
def request_server_and_client():
    g = game()
    r = g.run("""
        local h = hub()
        local p = pallet(1, {{5, 1000}})
        loadHub(h)
        ACTIVATABLES[1]:run()
        local serverDone = p.deleted
        local level = h.storage:getFillLevel(5)
        local sent = #SERVER_CONNECTION.sent
        local q = pallet(1, {{5, 1000}})
        becomeClient()
        ACTIVATABLES[1]:run()
        local e = SERVER_CONNECTION.sent[1]
        return serverDone, level, sent, q.deleted, e ~= nil and getmetatable(e).__index == PalletDepotCollectEvent,
            e ~= nil and e.productionPoint == h
    """)
    eq(r[:3], (1, 1000, 0), "COLLECT-010 on the server the panel collects at once")
    eq(r[3:], (0, True, True), "COLLECT-010 a client sends the hub to the server and collects nothing itself")


@test
def event_on_the_server():
    g = game()
    r = g.run("""
        local h = hub()
        h.farm = 2
        local p = pallet(2, {{5, 1000}})
        local client = newConnection(false)
        local copy, kinds = roundTrip(PalletDepotCollectEvent.new(h), client)
        local call = PERMISSION_CALLS[#PERMISSION_CALLS]
        local result = client.sent[1]
        local q = pallet(2, {{6, 500}})
        PERMISSION = false
        local denied = newConnection(false)
        roundTrip(PalletDepotCollectEvent.new(h), denied)
        PERMISSION = true
        roundTrip(PalletDepotCollectEvent.new(h), SERVER_CONNECTION)       -- arriving at a client
        return kinds, p.deleted, call.name, call.connection == client, call.farmId,
            result ~= nil and result.collected, result ~= nil and result.liters, q.deleted, #denied.sent,
            #SERVER_CONNECTION.sent
    """)
    eq(r[0], "node", "COLLECT-010 the request travels as the hub")
    eq(r[1], 1, "COLLECT-011 the server collects for a player who may manage the hub's productions")
    eq(r[2:5], ("manageProductions", True, 2), "COLLECT-011 the permission asked: that player, the hub's farm")
    eq(r[5:7], (1, 1000), "COLLECT-031 the result goes back to that player")
    eq(r[7:], (0, 0, 0), "COLLECT-011 nothing without permission, nothing at a client")


@test
def which_pallets():
    g = game()
    r = g.run("""
        local h = hub()
        local own = pallet(1, {{5, 800}})
        local other = pallet(2, {{5, 800}})
        local empty = pallet(1, {{5, 0}})
        local bale = pallet(1, {{5, 800}}, {notPallet = true})
        local going = pallet(1, {{5, 800}}, {deleting = true})
        local collected, liters, left = PalletDepotCollect.collect(h)
        return collected, liters, left, own.deleted, other.deleted, empty.deleted, bale.deleted, going.deleted,
            h.storage:getFillLevel(5)
    """)
    eq(r[:3], (1, 800, 0), "COLLECT-020 only the farm's filled pallet; the others are not counted")
    eq(r[3:8], (1, 0, 0, 0, 0), "COLLECT-020 other farms' and empty pallets, bales and deleted ones left alone")
    eq(r[8], 800, "COLLECT-023 its liters go into the storage")


@test
def held_pallets_stay():
    g = game()
    r = g.run("""
        local h = hub()
        local belted = pallet(1, {{5, 100}}, {mount = MountableObject.MOUNT_TYPE_DYNAMIC})
        local fork = pallet(1, {{5, 100}}, {mount = MountableObject.MOUNT_TYPE_DEFAULT})
        local kinematic = pallet(1, {{5, 100}}, {mount = MountableObject.MOUNT_TYPE_KINEMATIC})
        local loose = pallet(1, {{5, 100}}, {mount = MountableObject.MOUNT_TYPE_NONE})
        local onTrailer = pallet(1, {{6, 100}})
        local trailer = {spec_universalAutoload = {loadedObjects = {[onTrailer] = 1}}}
        _G.FS25_UniversalAutoload = {UniversalAutoload = {VEHICLES = {[trailer] = true}}}
        local c1, l1, left1 = PalletDepotCollect.collect(h)
        _G.FS25_UniversalAutoload = nil
        local c2 = PalletDepotCollect.collect(h)
        return c1, left1, belted.deleted, fork.deleted, kinematic.deleted, loose.deleted, c2, onTrailer.deleted
    """)
    eq(r[:2], (1, 0), "COLLECT-021 held pallets stay and are not counted as left")
    eq(r[2:6], (0, 0, 0, 1), "COLLECT-021 mounted pallets (belts, fork, kinematic) stay; a loose one is collected")
    eq(r[6:], (1, 1), "COLLECT-021 a Universal Autoload load stays only while that mod is loaded")


@test
def whole_pallets_only():
    g = game()
    r = g.run("""
        local h = hub({[5] = 1000, [6] = 0}, 3000)
        local wool = pallet(1, {{9, 500}})
        local mixed = pallet(1, {{5, 200}, {9, 100}})
        local first = pallet(1, {{5, 1500}})
        local second = pallet(1, {{5, 1500}})
        local exact = pallet(1, {{6, 3000}})
        local collected, liters, left = PalletDepotCollect.collect(h)
        return collected, liters, left, wool.deleted, mixed.deleted, first.deleted, second.deleted, exact.deleted,
            h.storage:getFillLevel(5), h.storage:getFillLevel(6), h.storage:getFillLevel(9)
    """)
    eq(r[3:5], (0, 0), "COLLECT-022 a product the hub does not take keeps the whole pallet out, mixed ones too")
    eq(r[5:7], (1, 0), "COLLECT-022 room counts the pallets already collected: the second 1,500 L no longer fits")
    eq(r[7], 1, "COLLECT-022 a pallet that fills the room exactly is collected")
    eq(r[:3], (2, 4500, 3), "COLLECT-022 two collected, three left")
    eq(r[8:], (2500, 3000, 0), "COLLECT-023 the storage gets exactly the collected liters, nothing of the others")


@test
def collected_product_by_product():
    g = game()
    r = g.run("""
        local h = hub()
        local a = pallet(1, {{5, 300}, {5, 200}, {6, 50}})
        local b = pallet(1, {{6, 100}})
        local c = pallet(1, {{6, 100}})
        local collected, liters = PalletDepotCollect.collect(h)
        return collected, liters, h.storage:getFillLevel(5), h.storage:getFillLevel(6), a.deleted, b.deleted, c.deleted,
            #g_currentMission.vehicleSystem.vehicles
    """)
    eq(r[:4], (3, 750, 500, 250), "COLLECT-023 liters added per product, several units of one product summed")
    eq(r[4:], (1, 1, 1, 0), "COLLECT-023 each collected pallet deleted once, pallets next to each other in the list too")


@test
def result_messages():
    g = game()
    r = g.run("""
        local h = hub()
        local function show(...)
            NOTIFICATIONS = {}
            PalletDepotCollect.showResult(h, ...)
            local out = {}
            for _, n in ipairs(NOTIFICATIONS) do table.insert(out, n.kind .. ": " .. n.text) end
            return table.concat(out, " | ")
        end
        return show(2, 2500, 0), show(1, 800, 0), show(0, 0, 3), show(0, 0, 1), show(0, 0, 0), show(1, 800, 2)
    """)
    eq(r[0], "OK: 2 pallets (2,500 L) collected into Hub", "COLLECT-030 pallets collected")
    eq(r[1], "OK: 1 pallet (800 L) collected into Hub", "COLLECT-030 one pallet")
    eq(r[2], "INFO: 3 pallets left where they are: Hub does not take them or has no room", "COLLECT-030 pallets left")
    eq(r[3], "INFO: 1 pallet left where it is: Hub does not take it or has no room", "COLLECT-030 one pallet left")
    eq(r[4], "INFO: No lost pallets found", "COLLECT-030 nothing found")
    eq(r[5], "OK: 1 pallet (800 L) collected into Hub | INFO: 2 pallets left where they are: Hub does not take "
       "them or has no room", "COLLECT-030 collected and left together")


@test
def result_event():
    g = game()
    r = g.run("""
        local h = hub()
        local copy, kinds = roundTrip(PalletDepotCollectResultEvent.new(h, 3, 1234.6, 2), SERVER_CONNECTION)
        local shown = NOTIFICATIONS[1] and NOTIFICATIONS[1].text
        NOTIFICATIONS = {}
        roundTrip(PalletDepotCollectResultEvent.new(h, 3, 1234.6, 2), newConnection(false))
        return kinds, copy.collected, copy.liters, copy.left, shown, #NOTIFICATIONS
    """)
    eq(r[0], "node UInt16 Int32 UInt16", "COLLECT-031 hub, collected UInt16, liters Int32, left UInt16")
    eq(r[1:4], (3, 1235, 2), "COLLECT-031 liters rounded")
    eq(r[4], "3 pallets (1,235 L) collected into Hub", "COLLECT-031 the player who asked sees the result")
    eq(r[5], 0, "COLLECT-031 not shown when it arrives at the server")
