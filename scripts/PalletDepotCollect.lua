-- Logistics Hub: collect lost pallets (docs/specs/collect.md).
--
-- A control panel inside each hub (the game's Hörmann panel, loaded by the placeable XML as a dynamically loaded
-- part) collects the farm's loose pallets from anywhere on the map into that hub's storage: pallets that fell off a
-- truck or were left somewhere. The pallet goes whole or not at all, and pallets still held by a vehicle stay.

PalletDepotCollect = {}
PalletDepotCollect.PANEL = {13.9, 0.05, 6.4}    -- in the building's root, the same as the placeable XML's panel
PalletDepotCollect.REACH = 2.0                  -- meters from the panel, along the ground
PalletDepotCollect.activatables = {}            -- production point -> its prompt

local function text(key)
    return g_i18n:getText(key)
end

-- --- which pallets (server) -------------------------------------------------------------------------------

-- mounted (tension belts, a fork, a kinematic load) or in a Universal Autoload trailer's load
function PalletDepotCollect.isHeld(vehicle)
    if vehicle.dynamicMountType ~= nil and vehicle.dynamicMountType ~= MountableObject.MOUNT_TYPE_NONE then
        return true
    end
    local mod = _G["FS25_UniversalAutoload"]
    local autoload = mod ~= nil and mod.UniversalAutoload or nil
    if autoload ~= nil and autoload.VEHICLES ~= nil then
        for trailer in pairs(autoload.VEHICLES) do
            local spec = trailer.spec_universalAutoload
            if spec ~= nil and spec.loadedObjects ~= nil and spec.loadedObjects[vehicle] ~= nil then
                return true
            end
        end
    end
    return false
end

-- liters per fill type of a farm's pallet; nil when it is no pallet, another farm's, being deleted or empty
function PalletDepotCollect.getContents(vehicle, farmId)
    if not vehicle.isPallet or vehicle.getFillUnits == nil or vehicle.isDeleted or vehicle.isDeleting
        or vehicle:getOwnerFarmId() ~= farmId then
        return nil
    end
    local contents, any = {}, false
    for index in pairs(vehicle:getFillUnits()) do
        local liters = vehicle:getFillUnitFillLevel(index)
        if liters > 0 then
            local fillType = vehicle:getFillUnitFillType(index)
            contents[fillType] = (contents[fillType] or 0) + liters
            any = true
        end
    end
    return any and contents or nil
end

-- moves every loose pallet of the hub's farm that fits into the hub's storage; returns collected, liters, left
function PalletDepotCollect.collect(productionPoint)
    local collected, liters, left = 0, 0, 0
    local storage = productionPoint.storage
    local system = g_currentMission.vehicleSystem
    if storage == nil or system == nil then
        return collected, liters, left
    end
    local farmId = productionPoint:getOwnerFarmId()
    local vehicles = {}
    for i, vehicle in ipairs(system.vehicles) do      -- a copy: deleting a pallet takes it out of the list
        vehicles[i] = vehicle
    end
    for _, vehicle in ipairs(vehicles) do
        local contents = PalletDepotCollect.getContents(vehicle, farmId)
        if contents ~= nil and not PalletDepotCollect.isHeld(vehicle) then
            local fits = true
            for fillType, amount in pairs(contents) do
                -- a hub's storage holds only its own products: no room (0) for any other
                if storage:getFreeCapacity(fillType) < amount then
                    fits = false
                end
            end
            if fits then
                for fillType, amount in pairs(contents) do
                    storage:setFillLevel(storage:getFillLevel(fillType) + amount, fillType)
                    liters = liters + amount
                end
                vehicle:delete()
                collected = collected + 1
            else
                left = left + 1
            end
        end
    end
    return collected, liters, left
end

-- --- request (client or server) ---------------------------------------------------------------------------

function PalletDepotCollect.request(productionPoint)
    if g_server ~= nil then
        PalletDepotCollect.showResult(productionPoint, PalletDepotCollect.collect(productionPoint))
    else
        g_client:getServerConnection():sendEvent(PalletDepotCollectEvent.new(productionPoint))
    end
end

-- --- result (the player who pressed) ----------------------------------------------------------------------

function PalletDepotCollect.showResult(productionPoint, collected, liters, left)
    local site = productionPoint.getName ~= nil and productionPoint:getName() or ""
    local mission = g_currentMission
    if collected == 1 then
        mission:addIngameNotification(FSBaseMission.INGAME_NOTIFICATION_OK,
            string.format(text("pdo_collectDoneOne"), g_i18n:formatNumber(liters, 0), site))
    elseif collected > 1 then
        mission:addIngameNotification(FSBaseMission.INGAME_NOTIFICATION_OK,
            string.format(text("pdo_collectDone"), collected, g_i18n:formatNumber(liters, 0), site))
    end
    if left == 1 then
        mission:addIngameNotification(FSBaseMission.INGAME_NOTIFICATION_INFO, string.format(text("pdo_collectLeftOne"), site))
    elseif left > 1 then
        mission:addIngameNotification(FSBaseMission.INGAME_NOTIFICATION_INFO, string.format(text("pdo_collectLeft"), left, site))
    end
    if collected == 0 and left == 0 then
        mission:addIngameNotification(FSBaseMission.INGAME_NOTIFICATION_INFO, text("pdo_collectNone"))
    end
end

-- --- the prompt at the panel (players' games) -------------------------------------------------------------

PalletDepotCollectActivatable = {}
local PalletDepotCollectActivatable_mt = Class(PalletDepotCollectActivatable)

function PalletDepotCollectActivatable.new(productionPoint)
    local self = setmetatable({}, PalletDepotCollectActivatable_mt)
    self.productionPoint = productionPoint
    self.activateText = text("pdo_collectAction")
    return self
end

function PalletDepotCollectActivatable:getDistance(x, y, z)
    local placeable = self.productionPoint.owningPlaceable
    if placeable == nil or placeable.rootNode == nil then
        return math.huge
    end
    local panel = PalletDepotCollect.PANEL
    local px, _, pz = localToWorld(placeable.rootNode, panel[1], panel[2], panel[3])
    return math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
end

function PalletDepotCollectActivatable:getIsActivatable()
    local player = g_localPlayer
    if player == nil or player.rootNode == nil or player:getCurrentVehicle() ~= nil then
        return false
    end
    local mission = g_currentMission
    if mission:getFarmId() ~= self.productionPoint:getOwnerFarmId() or not mission:getHasPlayerPermission("manageProductions") then
        return false
    end
    return self:getDistance(getWorldTranslation(player.rootNode)) <= PalletDepotCollect.REACH
end

function PalletDepotCollectActivatable:run()
    PalletDepotCollect.request(self.productionPoint)
end

function PalletDepotCollect.load(productionPoint, superFunc, ...)
    local success = superFunc(productionPoint, ...)
    local system = g_currentMission ~= nil and g_currentMission.activatableObjectsSystem or nil
    if success and g_client ~= nil and system ~= nil and PalletDepot.isDepot(productionPoint)
        and PalletDepotCollect.activatables[productionPoint] == nil then
        local activatable = PalletDepotCollectActivatable.new(productionPoint)
        PalletDepotCollect.activatables[productionPoint] = activatable
        system:addActivatable(activatable)
    end
    return success
end

ProductionPoint.load = Utils.overwrittenFunction(ProductionPoint.load, PalletDepotCollect.load)
if ProductionPoint.delete ~= nil then
    ProductionPoint.delete = Utils.prependedFunction(ProductionPoint.delete, function(productionPoint)
        local activatable = PalletDepotCollect.activatables[productionPoint]
        if activatable ~= nil then
            g_currentMission.activatableObjectsSystem:removeActivatable(activatable)
            PalletDepotCollect.activatables[productionPoint] = nil
        end
    end)
end

-- --- events -----------------------------------------------------------------------------------------------

PalletDepotCollectEvent = {}
local PalletDepotCollectEvent_mt = Class(PalletDepotCollectEvent, Event)
InitEventClass(PalletDepotCollectEvent, "PalletDepotCollectEvent")

function PalletDepotCollectEvent.emptyNew()
    return Event.new(PalletDepotCollectEvent_mt)
end

function PalletDepotCollectEvent.new(productionPoint)
    local self = PalletDepotCollectEvent.emptyNew()
    self.productionPoint = productionPoint
    return self
end

function PalletDepotCollectEvent:readStream(streamId, connection)
    self.productionPoint = NetworkUtil.readNodeObject(streamId)
    self:run(connection)
end

function PalletDepotCollectEvent:writeStream(streamId, connection)
    NetworkUtil.writeNodeObject(streamId, self.productionPoint)
end

function PalletDepotCollectEvent:run(connection)
    local productionPoint = self.productionPoint
    if productionPoint == nil or connection:getIsServer() then
        return
    end
    -- only players allowed to manage the owning farm's productions
    if not g_currentMission:getHasPlayerPermission("manageProductions", connection, productionPoint:getOwnerFarmId()) then
        return
    end
    local collected, liters, left = PalletDepotCollect.collect(productionPoint)
    connection:sendEvent(PalletDepotCollectResultEvent.new(productionPoint, collected, liters, left))
end

PalletDepotCollectResultEvent = {}
local PalletDepotCollectResultEvent_mt = Class(PalletDepotCollectResultEvent, Event)
InitEventClass(PalletDepotCollectResultEvent, "PalletDepotCollectResultEvent")

function PalletDepotCollectResultEvent.emptyNew()
    return Event.new(PalletDepotCollectResultEvent_mt)
end

function PalletDepotCollectResultEvent.new(productionPoint, collected, liters, left)
    local self = PalletDepotCollectResultEvent.emptyNew()
    self.productionPoint = productionPoint
    self.collected = collected
    self.liters = liters
    self.left = left
    return self
end

function PalletDepotCollectResultEvent:readStream(streamId, connection)
    self.productionPoint = NetworkUtil.readNodeObject(streamId)
    self.collected = streamReadUInt16(streamId)
    self.liters = streamReadInt32(streamId)
    self.left = streamReadUInt16(streamId)
    self:run(connection)
end

function PalletDepotCollectResultEvent:writeStream(streamId, connection)
    NetworkUtil.writeNodeObject(streamId, self.productionPoint)
    streamWriteUInt16(streamId, math.min(self.collected, 65535))
    streamWriteInt32(streamId, math.floor(self.liters + 0.5))
    streamWriteUInt16(streamId, math.min(self.left, 65535))
end

function PalletDepotCollectResultEvent:run(connection)
    if self.productionPoint ~= nil and connection:getIsServer() then
        PalletDepotCollect.showResult(self.productionPoint, self.collected, self.liters, self.left)
    end
end
