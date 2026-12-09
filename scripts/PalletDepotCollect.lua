-- Logistics Hub: collect lost pallets (docs/specs/collect.md).
--
-- A floating "!" marker inside each hub (over the pallet stack by the workbench) collects the farm's loose pallets
-- from anywhere on the map into that hub's storage: pallets that fell off a truck or were left somewhere. The
-- pallet goes whole or not at all, and pallets still held by a vehicle stay. The game's Hörmann control panel stands
-- in the corner as decoration.

PalletDepotCollect = {}
PalletDepotCollect.PANEL = {13.9, 0.05, 6.4}    -- in the building's root, the same as the placeable XML's panel
PalletDepotCollect.MARKER = {14.25, 0.25, 4.7}  -- the "!" marker's node, the same as tools/layout.py COLLECT_MARKER_POS
PalletDepotCollect.REACH = 1.5                  -- meters from the marker, along the ground
PalletDepotCollect.CHECK_INTERVAL = 250         -- ms between range checks
PalletDepotCollect.DEBOUNCE = 600               -- ms: one key press runs one collection
PalletDepotCollect.activatables = {}            -- production point -> its prompt
PalletDepotCollect.timer = 0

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

-- --- the prompt at the marker (players' games) ------------------------------------------------------------
-- Like the game's own prompts, it is in the activatable system only while the player is at the marker: a range
-- check every CHECK_INTERVAL adds it when the player comes within REACH and takes it out again when they leave.

PalletDepotCollectActivatable = {}
local PalletDepotCollectActivatable_mt = Class(PalletDepotCollectActivatable)

function PalletDepotCollectActivatable.new(productionPoint)
    local self = setmetatable({}, PalletDepotCollectActivatable_mt)
    self.productionPoint = productionPoint
    self.activateText = text("pdo_collectAction")
    self.inRange = false
    return self
end

-- the local player's position on foot; nil without a player or in a vehicle
local function playerPosition()
    local player = g_localPlayer
    if player == nil then
        return nil
    end
    if player.getIsInVehicle ~= nil then
        if player:getIsInVehicle() then
            return nil
        end
    elseif player.getCurrentVehicle ~= nil and player:getCurrentVehicle() ~= nil then
        return nil
    end
    if player.getPosition ~= nil then
        local x, y, z = player:getPosition()
        if x ~= nil then
            return x, y, z
        end
    end
    if player.rootNode ~= nil then
        return getWorldTranslation(player.rootNode)
    end
    return nil
end

function PalletDepotCollectActivatable:getMarkerPosition()
    local placeable = self.productionPoint.owningPlaceable
    if placeable == nil or placeable.rootNode == nil then
        return nil
    end
    local m = PalletDepotCollect.MARKER
    return localToWorld(placeable.rootNode, m[1], m[2], m[3])
end

-- along the ground, from the marker
function PalletDepotCollectActivatable:getDistance(x, y, z)
    local mx, _, mz = self:getMarkerPosition()
    if mx == nil then
        return math.huge
    end
    return math.sqrt((x - mx) ^ 2 + (z - mz) ^ 2)
end

-- the player may use it: on foot, the hub's farm, allowed to manage that farm's productions
function PalletDepotCollectActivatable:getIsAllowed()
    local mission = g_currentMission
    return mission:getFarmId() == self.productionPoint:getOwnerFarmId() and mission:getHasPlayerPermission("manageProductions")
end

function PalletDepotCollectActivatable:getIsActivatable()
    return playerPosition() ~= nil and self:getIsAllowed()
end

-- whether the prompt should be in the activatable system now
function PalletDepotCollectActivatable:getIsInRange()
    local x, y, z = playerPosition()
    return x ~= nil and self:getIsAllowed() and self:getDistance(x, y, z) <= PalletDepotCollect.REACH
end

-- the key, registered like the game's barn doors (AnimatedObjectActivatable) on ACTIVATE_OBJECT
function PalletDepotCollectActivatable:registerCustomInput(inputContext)
    local _
    _, self.actionEventId = g_inputBinding:registerActionEvent(InputAction.ACTIVATE_OBJECT, self, self.onInput, false, true, false, true)
    if self.actionEventId ~= nil then
        g_inputBinding:setActionEventTextPriority(self.actionEventId, GS_PRIO_VERY_HIGH)
        g_inputBinding:setActionEventTextVisibility(self.actionEventId, true)
        g_inputBinding:setActionEventText(self.actionEventId, self.activateText)
    end
end

function PalletDepotCollectActivatable:removeCustomInput(inputContext)
    g_inputBinding:removeActionEventsByTarget(self)
    self.actionEventId = nil
end

function PalletDepotCollectActivatable:onInput()
    self:run()
end

-- the game can deliver one press twice (own key and the prompt's key): one collection per press
function PalletDepotCollectActivatable:run()
    local now = g_time or 0
    if self.lastRun ~= nil and now - self.lastRun < PalletDepotCollect.DEBOUNCE then
        return
    end
    self.lastRun = now
    PalletDepotCollect.request(self.productionPoint)
end

function PalletDepotCollect.setInRange(activatable, inRange)
    if activatable.inRange == inRange then
        return
    end
    activatable.inRange = inRange
    local system = g_currentMission.activatableObjectsSystem
    if inRange then
        system:addActivatable(activatable)
    else
        system:removeActivatable(activatable)
    end
end

function PalletDepotCollect.checkRange()
    for _, activatable in pairs(PalletDepotCollect.activatables) do
        PalletDepotCollect.setInRange(activatable, activatable:getIsInRange())
    end
end

function PalletDepotCollect:update(dt)
    PalletDepotCollect.timer = PalletDepotCollect.timer + dt
    if PalletDepotCollect.timer < PalletDepotCollect.CHECK_INTERVAL then
        return
    end
    PalletDepotCollect.timer = 0
    PalletDepotCollect.checkRange()
end

addModEventListener(PalletDepotCollect)

function PalletDepotCollect.load(productionPoint, superFunc, ...)
    local success = superFunc(productionPoint, ...)
    local system = g_currentMission ~= nil and g_currentMission.activatableObjectsSystem or nil
    if success and g_client ~= nil and system ~= nil and PalletDepot.isDepot(productionPoint)
        and PalletDepotCollect.activatables[productionPoint] == nil then
        PalletDepotCollect.activatables[productionPoint] = PalletDepotCollectActivatable.new(productionPoint)
    end
    return success
end

ProductionPoint.load = Utils.overwrittenFunction(ProductionPoint.load, PalletDepotCollect.load)
if ProductionPoint.delete ~= nil then
    ProductionPoint.delete = Utils.prependedFunction(ProductionPoint.delete, function(productionPoint)
        local activatable = PalletDepotCollect.activatables[productionPoint]
        if activatable ~= nil then
            PalletDepotCollect.setInRange(activatable, false)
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
