-- Stand-ins for the FS25 engine and game objects that the mod's scripts use, for tests/harness.py (Lua 5.1).
-- Nothing of the mod's own logic lives here. Everything the scripts do to the outside is recorded (log lines,
-- notifications, events, network streams, XML files, GUI elements, scene nodes) so the tests can check it.

g_currentModName = "FS25_PalletDepot"
g_currentModDirectory = "/mods/FS25_PalletDepot/"
g_time = 0

local function noop() end

function shallowCopy(t)
    local out = {}
    for k, v in pairs(t or {}) do out[k] = v end
    return out
end

-- --- log -------------------------------------------------------------------------------------------------
LOG = {}
local function logf(level, fmt, ...)
    table.insert(LOG, level .. ": " .. string.format(fmt, ...))
end
Logging = {
    info = function(fmt, ...) logf("info", fmt, ...) end,
    warning = function(fmt, ...) logf("warning", fmt, ...) end,
    error = function(fmt, ...) logf("error", fmt, ...) end,
    devInfo = function(fmt, ...) logf("dev", fmt, ...) end,
    devWarning = function(fmt, ...) logf("dev", fmt, ...) end,
    devError = function(fmt, ...) logf("dev", fmt, ...) end,
}
function logCount(text)
    local n = 0
    for _, line in ipairs(LOG) do
        if string.find(line, text, 1, true) then n = n + 1 end
    end
    return n
end

-- --- classes, events, hooks -----------------------------------------------------------------------------
function Class(class, super)
    if super ~= nil then
        setmetatable(class, {__index = super})
    end
    class.superClass = function() return super end
    return {__index = class}
end
Event = {new = function(mt) return setmetatable({}, mt) end}
EVENT_CLASSES = {}
function InitEventClass(class, name)
    EVENT_CLASSES[name] = class
    class.eventName = name
end

Utils = {}
function Utils.appendedFunction(old, new)
    if old == nil then return new end
    return function(...) old(...) new(...) end
end
function Utils.prependedFunction(old, new)
    if old == nil then return new end
    return function(...) new(...) return old(...) end
end
function Utils.overwrittenFunction(old, new)
    return function(self, ...) return new(self, old, ...) end
end
function Utils.getNoNil(value, default)
    if value == nil then return default end
    return value
end
-- the game's resolver: absolute paths stay, $data/ is the game's data folder, else relative to the base directory
function Utils.getFilename(filename, baseDirectory)
    if filename == nil then return nil end
    if filename:sub(1, 1) == "/" then return filename end
    if filename:sub(1, 6) == "$data/" then return "/game/data/" .. filename:sub(7) end
    return (baseDirectory or "") .. filename
end
function Utils.getModNameAndBaseDirectory(filename)
    local mod, dir = filename:match("^/mods/([^/]+)/(.*)$")
    if mod ~= nil then
        return mod, "/mods/" .. mod .. "/"
    end
    return nil, "/game/"
end

function string.split(str, separator)
    local out = {}
    for part in string.gmatch(str, "([^" .. separator .. "]+)") do
        table.insert(out, part)
    end
    return out
end

MOD_LISTENERS = {}
function addModEventListener(listener)
    table.insert(MOD_LISTENERS, listener)
end

MessageType = {HOUR_CHANGED = "HOUR_CHANGED", PERIOD_CHANGED = "PERIOD_CHANGED"}
SUBSCRIPTIONS = {}
g_messageCenter = {}
function g_messageCenter:subscribe(messageType, callback, target)
    table.insert(SUBSCRIPTIONS, {type = messageType, callback = callback, target = target})
end
function g_messageCenter:unsubscribeAll(target)
    for i = #SUBSCRIPTIONS, 1, -1 do
        if SUBSCRIPTIONS[i].target == target then table.remove(SUBSCRIPTIONS, i) end
    end
end
function publish(messageType)
    for _, s in ipairs(SUBSCRIPTIONS) do
        if s.type == messageType then s.callback(s.target) end
    end
end

-- --- texts ----------------------------------------------------------------------------------------------
TEXTS = TEXTS or {}       -- the English modDesc texts, filled in by harness.py
local function thousands(value)
    local s = string.format("%.0f", math.abs(value))
    local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
    if out:sub(1, 1) == "," then out = out:sub(2) end
    return (value < 0 and "-" or "") .. out
end
g_i18n = {}
function g_i18n:getText(key) return TEXTS[key] or ("<" .. key .. ">") end
function g_i18n:formatNumber(value, precision) return thousands(value) end
function g_i18n:formatVolume(value, precision) return thousands(value) .. " L" end
function g_i18n:formatMoney(value) return "$" .. thousands(value) end
function g_i18n:getCurrencySymbol() return "$" end

-- --- fill types -----------------------------------------------------------------------------------------
FillType = {UNKNOWN = 0}
FillTypeManager = {SEND_NUM_BITS = 10}
FILLTYPES = {[0] = {name = "UNKNOWN", title = "Unknown"}}
function addFillType(index, name, title, palletFilename, hud)
    FILLTYPES[index] = {index = index, name = name, title = title, palletFilename = palletFilename,
        hudOverlayFilename = hud or ("/hud/" .. name .. ".dds")}
    return FILLTYPES[index]
end
g_fillTypeManager = {indexToFillType = FILLTYPES}
function g_fillTypeManager:getFillTypeByIndex(i) return FILLTYPES[i] end
function g_fillTypeManager:getFillTypeTitleByIndex(i) return FILLTYPES[i] ~= nil and FILLTYPES[i].title or nil end
function g_fillTypeManager:getFillTypeNameByIndex(i) return FILLTYPES[i] ~= nil and FILLTYPES[i].name or nil end
function g_fillTypeManager:getFillTypeIndexByName(name)
    for i, ft in pairs(FILLTYPES) do
        if ft.name == name then return i end
    end
    return nil
end
function g_fillTypeManager:getFillTypeByName(name)
    local i = self:getFillTypeIndexByName(name)
    return i ~= nil and FILLTYPES[i] or nil
end

-- --- farms, mission, server and clients -----------------------------------------------------------------
FarmManager = {SPECTATOR_FARM_ID = 0, FARM_ID_SEND_NUM_BITS = 4}
FARMS = {{farmId = 0, name = "Spectators", color = 0}, {farmId = 1, name = "Green Acres", color = 1},
    {farmId = 2, name = "Blue Hills", color = 2}}
g_farmManager = {}
function g_farmManager:getFarmById(id)
    for _, farm in ipairs(FARMS) do
        if farm.farmId == id then return farm end
    end
    return nil
end
function g_farmManager:getFarms() return FARMS end
Farm = {COLOR_SINGLEPLAYER = {0.1, 0.2, 0.3, 1}, COLORS = {[1] = {0.9, 0.1, 0.1, 1}, [2] = {0.1, 0.1, 0.9, 1}},
    ICON_SLICE_IDS = {[1] = "gui.farmIcon_1", [2] = "gui.farmIcon_2"}}

FSBaseMission = {INGAME_NOTIFICATION_OK = "OK", INGAME_NOTIFICATION_CRITICAL = "CRITICAL",
    INGAME_NOTIFICATION_INFO = "INFO", saveSavegame = noop, sendInitialClientState = noop}
Mission00 = {loadMission00Finished = noop, onStartMission = noop}

NOTIFICATIONS = {}
PERMISSION = true
PERMISSION_CALLS = {}
PRICES = {}
SLOTS_FREE = 1000
g_currentMission = {
    time = 0, farmId = 1,
    environment = {currentHour = 5, currentPeriod = 1, currentYear = 1, currentDayInPeriod = 1},
    missionInfo = {savegameDirectory = "/savegame1", plannedDaysPerPeriod = 1},
    missionDynamicInfo = {isMultiplayer = false},
    productionChainManager = {productionPoints = {}, farmIds = {}},
    nodeToObject = {},
}
-- the map's vehicles (pallets among them) and the prompts players can activate
g_currentMission.vehicleSystem = {vehicles = {}}
ACTIVATABLES = {}
g_currentMission.activatableObjectsSystem = {
    addActivatable = function(_, a) table.insert(ACTIVATABLES, a) end,
    removeActivatable = function(_, a)
        for i, x in ipairs(ACTIVATABLES) do if x == a then table.remove(ACTIVATABLES, i) return end end
    end,
}
MountableObject = {MOUNT_TYPE_NONE = 0, MOUNT_TYPE_DEFAULT = 1, MOUNT_TYPE_KINEMATIC = 2, MOUNT_TYPE_DYNAMIC = 3}
g_currentMission.economyManager = {getPricePerLiter = function(_, fillType) return PRICES[fillType] or 0 end}
g_currentMission.slotSystem = {getCanAddLimitedObjects = function(_, kind, count) return count <= SLOTS_FREE end}
function g_currentMission:getFarmId() return self.farmId end
function g_currentMission:addIngameNotification(kind, text)
    table.insert(NOTIFICATIONS, {kind = kind, text = text})
end
function g_currentMission:getHasPlayerPermission(name, connection, farmId)
    table.insert(PERMISSION_CALLS, {name = name, connection = connection, farmId = farmId})
    return PERMISSION
end

-- connections: isServer = the connection leads to the server (a client's view)
function newConnection(isServer)
    local c = {sent = {}, isServerConnection = isServer}
    function c:getIsServer() return self.isServerConnection end
    function c:sendEvent(event) table.insert(self.sent, event) end
    return c
end
SERVER_CONNECTION = newConnection(true)
SERVER = {broadcasts = {}}
function SERVER:broadcastEvent(event, sendLocal, ignoreConnection)
    table.insert(self.broadcasts, {event = event, sendLocal = sendLocal, ignore = ignoreConnection})
end
g_server = SERVER
g_client = {getServerConnection = function() return SERVER_CONNECTION end}
-- a player's game in multiplayer: no server object
function becomeClient() g_server = nil end
function becomeDedicatedServer() g_client = nil end

-- --- network streams: every value is recorded with its type, a read must match the write ----------------
STREAM = {}
local function writer(kind)
    return function(streamId, value, bits)
        table.insert(STREAM, {kind = kind, value = value, bits = bits})
        return value
    end
end
local function reader(kind)
    return function(streamId, bits)
        local entry = table.remove(STREAM, 1)
        if entry == nil then error("stream: read " .. kind .. " past the end", 2) end
        if entry.kind ~= kind then error("stream: read " .. kind .. " but " .. entry.kind .. " was written", 2) end
        if bits ~= nil and entry.bits ~= bits then error("stream: read " .. bits .. " bits, " .. tostring(entry.bits) .. " written", 2) end
        return entry.value
    end
end
for _, kind in ipairs({"Bool", "UInt8", "UInt16", "Int32", "UIntN", "String", "Float32"}) do
    _G["streamWrite" .. kind] = writer(kind)
    _G["streamRead" .. kind] = reader(kind)
end
NetworkUtil = {writeNodeObject = writer("node"), readNodeObject = reader("node")}
function streamKinds()
    local kinds = {}
    for i, e in ipairs(STREAM) do kinds[i] = e.kind end
    return table.concat(kinds, " ")
end
-- writes an event and reads it back on the other side (readStream runs the event there)
function roundTrip(event, connection)
    STREAM = {}
    event:writeStream("stream", connection)
    local written = streamKinds()
    local copy = getmetatable(event).__index.emptyNew()
    copy:readStream("stream", connection)
    if #STREAM > 0 then error("stream: " .. #STREAM .. " values left unread") end
    return copy, written
end

-- --- savegame and settings XML (in memory) ---------------------------------------------------------------
XML_FILES = {}          -- filename -> {key = value}
local xmlHandles, nextXml = {}, 900000
function createXMLFile(name, filename, rootName)
    nextXml = nextXml + 1
    xmlHandles[nextXml] = {filename = filename, values = {}}
    return nextXml
end
function loadXMLFile(name, filename)
    if XML_FILES[filename] == nil then return 0 end
    nextXml = nextXml + 1
    xmlHandles[nextXml] = {filename = filename, values = shallowCopy(XML_FILES[filename])}
    return nextXml
end
function saveXMLFile(id) XML_FILES[xmlHandles[id].filename] = shallowCopy(xmlHandles[id].values) end
function fileExists(filename) return XML_FILES[filename] ~= nil end
-- as in the game's XML, "a.b" and "a.b(0)" are the same element
local function norm(key) return (key:gsub("%(0%)", "")) end
local function xmlSet(id, key, value) xmlHandles[id].values[key] = value end
local function xmlGet(id, key)
    local values = xmlHandles[id].values
    if values[key] ~= nil then return values[key] end
    local wanted = norm(key)
    for k, v in pairs(values) do
        if norm(k) == wanted then return v end
    end
    return nil
end
setXMLString, setXMLInt, setXMLBool, setXMLFloat = xmlSet, xmlSet, xmlSet, xmlSet
getXMLString, getXMLInt, getXMLBool, getXMLFloat = xmlGet, xmlGet, xmlGet, xmlGet
function hasXMLProperty(id, key)
    key = norm(key)
    for k in pairs(xmlHandles[id].values) do
        k = norm(k)
        if k == key or k:sub(1, #key + 1) == key .. "." or k:sub(1, #key + 1) == key .. "#" then return true end
    end
    return false
end
function newSaveXML()
    local id = createXMLFile("vehicles", "/savegame1/vehicles.xml", "vehicles")
    return {handle = id}
end
function xmlValues(id) return xmlHandles[id].values end

-- the game's XMLFile objects (vehicle XMLs read by the scripts): VEHICLE_XML[filename] = {key = value, ...}
VEHICLE_XML = {}
XMLFile = {}
function XMLFile.loadIfExists(name, filename, schema)
    local data = VEHICLE_XML[filename]
    if data == nil then return nil end
    local xml = {data = data}
    function xml:getValue(key, default, components, mappings)
        local v = self.data[key]
        if type(v) == "function" then return v(components, mappings) end
        if v == nil then return default end
        return v
    end
    function xml:getString(key) return self.data[key] end
    function xml:iterator(key)
        local list = self.data[key .. "[]"] or {}
        local i = 0
        return function()
            i = i + 1
            if list[i] ~= nil then return i, list[i] end
        end
    end
    function xml:delete() self.deleted = true end
    return xml
end
-- the XMLFile a production point's XML is read with (PROD-020): elements as keys, removable
function newProductionXML(values)
    local xml = {values = values, removed = {}}
    function xml:getString(key) return self.values[key] end
    function xml:setString(key, value) self.values[key] = value end
    function xml:iterate(path, callback)
        local i = 0
        while self.values[string.format("%s(%d)", path, i)] ~= nil do
            callback(i + 1, string.format("%s(%d)", path, i))
            i = i + 1
        end
    end
    -- removing element i moves the ones after it up, as the game's XML does
    function xml:removeProperty(key)
        table.insert(self.removed, key)
        local path, index = key:match("^(.*)%((%d+)%)$")
        index = tonumber(index)
        local moved = {}
        for k, v in pairs(self.values) do
            local p, i, rest = k:match("^(.-)%((%d+)%)(.*)$")
            if p == path and tonumber(i) == index then
                -- dropped
            elseif p == path and tonumber(i) > index then
                moved[string.format("%s(%d)%s", p, tonumber(i) - 1, rest)] = v
            else
                moved[k] = v
            end
        end
        self.values = moved
    end
    return xml
end

-- --- files of the personal settings and the CSV export --------------------------------------------------
function getUserProfileAppPath() return "/profile/" end
FOLDERS = {}
function createFolder(path) FOLDERS[path] = true end
WRITTEN = {}
IO_FAIL = false
io.open = function(filename, mode)
    if IO_FAIL then return nil end
    local file = {parts = {}}
    function file:write(text) table.insert(self.parts, text) end
    function file:close() WRITTEN[filename] = table.concat(self.parts) end
    return file
end

-- --- the shop ---------------------------------------------------------------------------------------------
STORE_ITEMS = {}
STORE_ITEMS_READ = 0
g_storeManager = {}
function g_storeManager:getItems() STORE_ITEMS_READ = STORE_ITEMS_READ + 1 return STORE_ITEMS end
function g_storeManager:getItemByXMLFilename(filename)
    for _, item in ipairs(STORE_ITEMS) do
        if item.xmlFilename == filename then return item end
    end
    return nil
end
STORE_SIZES = {}
StoreItemUtil = {}
function StoreItemUtil.getSizeValues(filename)
    return STORE_SIZES[filename] or {width = 1.2, length = 0.8, height = 1.0, file = filename}
end

-- --- the production point and its parts -----------------------------------------------------------------
ProductionPoint = {OUTPUT_MODE = {KEEP = 0, DIRECT_SELL = 1, AUTO_DELIVER = 2},
    PROD_STATUS = {INACTIVE = 0, RUNNING = 1, MISSING_INPUTS = 2, NO_OUTPUT_SPACE = 3}}
LOAD_SUCCESS = true
PRODUCTION_XML_SEEN = nil
function ProductionPoint.load(self, components, xmlFile, key, customEnvironment)
    PRODUCTION_XML_SEEN = xmlFile ~= nil and xmlFile.values ~= nil and shallowCopy(xmlFile.values) or nil
    return LOAD_SUCCESS
end
ProductionPoint.writeStream = noop
ProductionPoint.readStream = noop
ProductionPoint.delete = noop
UPDATE_PRODUCTION_CALLS = 0
function ProductionPoint.updateProduction(self) UPDATE_PRODUCTION_CALLS = UPDATE_PRODUCTION_CALLS + 1 end
STATE_EVENTS, MODE_EVENTS = {}, {}
ProductionPointProductionStateEvent = {sendEvent = function(pp, id, state, noEvent)
    table.insert(STATE_EVENTS, {pp = pp, id = id, state = state, noEvent = noEvent})
end}
ProductionPointOutputModeEvent = {sendEvent = function(pp, fillType, mode, noEvent)
    table.insert(MODE_EVENTS, {pp = pp, fillType = fillType, mode = mode, noEvent = noEvent})
end}

PalletSpawner = {RESULT_SUCCESS = 0, RESULT_NO_SPACE = 1, PALLET_LIMITED_REACHED = 2, RESULT_ERROR_LOADING_PALLET = 4}
-- the game's own: calls back the spawn request, which fills the new pallet (records the cap it has then)
function PalletSpawner.onFinishLoadingPallet(spawner, vehicles, state)
    spawner.gameFinished = (spawner.gameFinished or 0) + 1
    spawner.capWhenFilled = vehicles ~= nil and vehicles[1] ~= nil and vehicles[1].maxComponentMass or nil
end
ToolType = {UNDEFINED = 0}

function newStorage(levels, capacity)
    local storage = {fillLevels = levels or {}, capacities = {}}
    for fillType in pairs(storage.fillLevels) do storage.capacities[fillType] = capacity or 1000000 end
    function storage:getFillLevel(fillType) return self.fillLevels[fillType] or 0 end
    function storage:setFillLevel(value, fillType) self.fillLevels[fillType] = value end
    function storage:getCapacity(fillType) return self.capacities[fillType] end
    -- like the game's: 0 for a fill type the storage does not hold
    function storage:getFreeCapacity(fillType)
        if self.fillLevels[fillType] == nil then return 0 end
        return math.max((self.capacities[fillType] or 0) - self.fillLevels[fillType], 0)
    end
    return storage
end

-- a spawned pallet vehicle: fills up to its capacity
function newPalletVehicle(entry, farmId)
    local v = {configFileName = entry.filename, fill = 0, cap = entry.capacity, farm = farmId, deleted = false,
        spec_pallet = {fillUnitIndex = 1}, emptied = 0}
    function v:emptyAllFillUnits() self.fill = 0 self.emptied = self.emptied + 1 end
    function v:getFillUnitCapacity() return self.cap end
    function v:addFillUnitFillLevel(farm, fillUnit, amount, fillType)
        local delta = math.max(0, math.min(amount, self.cap - self.fill))
        self.fill = self.fill + delta
        self.fillType = fillType
        return delta
    end
    function v:delete() self.deleted = true end
    return v
end

-- a pallet spawner like the game's: requests queue up, run() spawns them (space: how many fit)
function newSpawner(pallets)
    local spawner = {fillTypeIdToPallet = pallets or {}, queue = {}, space = 999, spawned = {}, loads = {},
        spawnPlaces = {}, fillTypeToSpawnPlaces = {}}
    function spawner:loadPalletFromFilename(filename)
        table.insert(self.loads, filename)
        if LOAD_PALLET_FAILS then return nil end
        local pallet = {filename = filename, capacity = tonumber(filename:match("(%d+)%.xml")) or 1000}
        for fillType in pairs(FILLTYPES) do
            self.fillTypeIdToPallet[fillType] = pallet     -- as the game does: every fill type it supports
        end
        return pallet
    end
    function spawner:spawnPallet(farmId, fillType, callback, target)
        table.insert(self.queue, {pallet = self.fillTypeIdToPallet[fillType], fillType = fillType,
            callback = callback, target = target, farmId = farmId})
    end
    -- result: nil = by space; else every request gets that result without a vehicle
    function spawner:run(result)
        local queue = self.queue
        self.queue = {}
        for _, request in ipairs(queue) do
            if result ~= nil then
                request.callback(request.target, nil, result, request.fillType)
            elseif self.space > 0 then
                self.space = self.space - 1
                local vehicle = newPalletVehicle(request.pallet, request.farmId)
                table.insert(self.spawned, vehicle)
                request.callback(request.target, vehicle, PalletSpawner.RESULT_SUCCESS, request.fillType)
            else
                request.callback(request.target, nil, PalletSpawner.RESULT_NO_SPACE, request.fillType)
            end
        end
    end
    return spawner
end

local uniqueId = 0
-- a production point. o.hub: one of the mod's buildings; o.products: list of {fillType, level, status, id};
-- o.farm (1), o.name, o.spawner (true), o.storage (true)
function newProductionPoint(o)
    o = o or {}
    uniqueId = uniqueId + 1
    local pp = {productions = {}, productionsIdToObj = {}, outputFillTypeIds = {}, inputFillTypeIds = {},
        inputFillTypeIdsArray = {}, outputFillTypeIdsArray = {}, outputFillTypeIdsToPallets = {},
        outputFillTypeIdsDirectSell = {}, outputFillTypeIdsAutoDeliver = {}, modes = {}, stateCalls = {},
        farm = o.farm or 1, name = o.name or ("Building " .. uniqueId)}
    pp.owningPlaceable = {customEnvironment = o.hub and "FS25_PalletDepot" or "FS25_SomeFactory",
        configFileName = o.hub and "/mods/FS25_PalletDepot/placeables/depot_food.xml" or "/mods/FS25_SomeFactory/factory.xml",
        uniqueId = o.uniqueId or ("placeable" .. uniqueId)}
    function pp.owningPlaceable:getUniqueId() return self.uniqueId end
    local levels = {}
    for _, p in ipairs(o.products or {}) do
        local production = p.production or {id = p.id or string.lower(FILLTYPES[p.fillType].name),
            inputs = p.inputs or {{type = p.fillType, amount = 1}}, outputs = p.outputs or {{type = p.fillType, amount = 1}},
            status = p.status or ProductionPoint.PROD_STATUS.RUNNING, name = p.name}
        table.insert(pp.productions, production)
        pp.productionsIdToObj[production.id] = production
        for _, input in ipairs(production.inputs) do
            if not pp.inputFillTypeIds[input.type] then
                pp.inputFillTypeIds[input.type] = true
                table.insert(pp.inputFillTypeIdsArray, input.type)
            end
            levels[input.type] = levels[input.type] or 0
        end
        for _, output in ipairs(production.outputs) do
            if not pp.outputFillTypeIds[output.type] then
                pp.outputFillTypeIds[output.type] = true
                table.insert(pp.outputFillTypeIdsArray, output.type)
            end
            levels[output.type] = levels[output.type] or 0
        end
        if p.level ~= nil then levels[p.fillType] = p.level end
    end
    for fillType, level in pairs(o.levels or {}) do levels[fillType] = level end
    if o.storage ~= false then
        pp.storage = newStorage(levels, o.capacity)
    end
    if o.spawner ~= false then
        local game = {}
        for fillType in pairs(pp.outputFillTypeIds) do
            local filename = (FILLTYPES[fillType] or {}).palletFilename
            if filename ~= nil then
                game[fillType] = {filename = filename, capacity = 1000}
                pp.outputFillTypeIdsToPallets[fillType] = game[fillType]
            end
        end
        pp.palletSpawner = newSpawner(game)
        pp.gamePallets = shallowCopy(game)
    end
    function pp:getOwnerFarmId() return self.farm end
    function pp:getName() return self.name end
    function pp:setProductionState(id, state, noEvent)
        table.insert(self.stateCalls, {id = id, state = state})
        self.productionsIdToObj[id].status = state and ProductionPoint.PROD_STATUS.RUNNING or ProductionPoint.PROD_STATUS.INACTIVE
    end
    function pp:getOutputDistributionMode(fillType) return self.modes[fillType] or ProductionPoint.OUTPUT_MODE.KEEP end
    function pp:setOutputDistributionMode(fillType, mode) self.modes[fillType] = mode end
    if o.addToMap ~= false then
        table.insert(g_currentMission.productionChainManager.productionPoints, pp)
    end
    return pp
end

-- --- vehicles, fill units, pallets (the game's functions the scripts hook into) -------------------------
Vehicle = {xmlSchema = {}}
function Vehicle.updateMass(vehicle) vehicle.massSeenMax = vehicle.maxComponentMass end
Vehicle.writeStream = noop
Vehicle.readStream = noop
Vehicle.saveToXMLFile = noop
FillUnit = {onLoad = noop, onPostLoad = noop}
function FillUnit.onWriteStream(vehicle, streamId, connection) streamWriteUInt16(streamId, 777) end     -- the game's fill levels
function FillUnit.onReadStream(vehicle, streamId, connection)
    vehicle.capacityWhenLevelsRead = vehicle.spec_fillUnit.fillUnits[1].capacity
    streamReadUInt16(streamId)
end
function FillUnit.addFillUnitFillLevel(vehicle, farmId, index, delta, fillType)
    local unit = vehicle.spec_fillUnit.fillUnits[index]
    local old = unit.fillLevel
    unit.fillLevel = math.max(0, math.min(unit.capacity, old + delta))
    unit.fillType = unit.fillLevel > 0 and fillType or FillType.UNKNOWN
    return unit.fillLevel - old
end
PALLET_LEVEL_CHANGED = {}
PALLET_COUNT_FAILS = false
Pallet = {onPostLoad = noop, onDelete = noop}
-- the game's goods count: what capacity the fill unit has while it counts
function Pallet.onFillUnitFillLevelChanged(vehicle, fillUnitIndex)
    local unit = vehicle.spec_fillUnit.fillUnits[fillUnitIndex]
    table.insert(PALLET_LEVEL_CHANGED, unit.capacity)
    if PALLET_COUNT_FAILS then error("goods count failed") end
end

-- --- GUI ------------------------------------------------------------------------------------------------
InputAction = setmetatable({}, {__index = function(_, key) return key end})
Input = {MOUSE_BUTTON_LEFT = 1}
GS_PRIO_VERY_LOW = "VERY_LOW"
ACTION_EVENTS = {}
g_inputBinding = {}
function g_inputBinding:registerActionEvent(action, target, callback, triggerUp, triggerDown, triggerAlways, startActive, callbackState, textVisibility)
    local id = "actionEvent" .. (#ACTION_EVENTS + 1)
    table.insert(ACTION_EVENTS, {id = id, action = action, target = target, callback = callback,
        triggerUp = triggerUp, triggerDown = triggerDown, triggerAlways = triggerAlways, startActive = startActive,
        textVisibility = textVisibility})
    return true, id
end
function g_inputBinding:setActionEventTextPriority(id, priority) ACTION_EVENTS[#ACTION_EVENTS].priority = priority end
function g_inputBinding:setActionEventTextVisibility(id, visible) ACTION_EVENTS[#ACTION_EVENTS].visible = visible end
GS_PRIO_VERY_HIGH = "VERY_HIGH"
local function actionEvent(id)
    for _, e in ipairs(ACTION_EVENTS) do if e.id == id then return e end end
end
function g_inputBinding:setActionEventText(id, text) actionEvent(id).text = text end
function g_inputBinding:removeActionEventsByTarget(target)
    for i = #ACTION_EVENTS, 1, -1 do
        if ACTION_EVENTS[i].target == target then table.remove(ACTION_EVENTS, i) end
    end
end
PlayerInputComponent = {registerGlobalPlayerActionEvents = noop}

INFO_DIALOGS = {}
InfoDialog = {show = function(text) table.insert(INFO_DIALOGS, text) end}
FocusManager = {setFocus = noop}

Element = {}
local ElementMt = {__index = Element}
-- geometry: name -> {size, position} from the GUI file (px / 1000)
function newElement(name, geometry)
    local g = geometry ~= nil and geometry[name] or {}
    local size = g.size ~= nil and {g.size[1], g.size[2]} or {0.1, 0.05}
    local position = g.position ~= nil and {g.position[1], g.position[2]} or {0.2, 0.1}
    return setmetatable({name = name, text = "", visible = true, position = position, size = size,
        absPosition = {position[1], position[2]}, absSize = {size[1], size[2]}, textColor = {1, 1, 1, 1}}, ElementMt)
end
function Element:setText(text) self.text = text end
function Element:setTextColor(r, g, b, a) self.textColor = {r, g, b, a} end
function Element:setVisible(visible) self.visible = visible end
function Element:getIsVisible() return self.visible end
function Element:setPosition(x, y)
    if x ~= nil then self.position[1] = x end
    if y ~= nil then self.position[2] = y end
end
function Element:setSize(w, h)
    if w ~= nil then self.size[1] = w end
    if h ~= nil then self.size[2] = h end
end
function Element:setImageFilename(filename) self.image = filename end
function Element:setImageColor(state, r, g, b, a) self.imageColor = {r, g, b, a} end
function Element:setImageSlice(state, slice) self.slice = slice end
function Element:setInputAction(action) self.inputAction = action end
function Element:updateLayoutCells() self.laidOut = true end
function Element:applyCellPositions() end
function Element:setDataSource(source) self.dataSource = source end
function Element:setDelegate(delegate) self.delegate = delegate end
function Element:setSelectedItem(section, index) self.selectedIndex = index end
function Element:getSelectedPath() return 1, self.selectedIndex end
function Element:mouseEvent(posX, posY, isDown, isUp, button, eventUsed)
    self.listClicks = (self.listClicks or 0) + 1
    return true
end
function Element:getElementAtScreenPosition(x, y) return self.hitCell end
-- a list draws its rows from its data source; each row has the attributes of the list's template
function Element:reloadData()
    self.rows = {}
    local n = self.dataSource:getNumberOfItemsInSection(self, 1)
    for i = 1, n do
        local row = {attributes = {}, indexInSection = i, absPosition = {0.2, 0.5}, absSize = {0.6, 0.05}}
        for _, attributeName in ipairs(self.itemNames or {}) do
            row.attributes[attributeName] = newElement(attributeName, self.geometry)
        end
        function row:getAttribute(attributeName) return self.attributes[attributeName] end
        self.dataSource:populateCellForItemInSection(self, 1, i, row)
        self.rows[i] = row
    end
end

MessageDialog = {}
function MessageDialog.new(target, mt) return setmetatable({}, mt) end
MessageDialog.onGuiSetupFinished = noop
MessageDialog.onOpen = noop
MessageDialog.onClose = noop
function MessageDialog:close() self.closed = true end
function MessageDialog:inputEvent(action, value, eventUsed) return false end

GUI_SPEC = GUI_SPEC or {}     -- gui file -> {ids = {...}, lists = {listId = {names}}}, filled in by harness.py
GUIS, PROFILES = {}, {}
g_gui = {}
function g_gui:loadProfiles(filename) table.insert(PROFILES, filename) end
function g_gui:loadGui(filename, name, controller)
    local spec = GUI_SPEC[filename:gsub("^/mods/FS25_PalletDepot/", "")]
    assert(spec ~= nil, "no GUI file " .. filename)
    for _, id in ipairs(spec.ids) do
        controller[id] = newElement(id, spec.geometry)
        controller[id].itemNames = spec.lists[id]
        controller[id].geometry = spec.geometry
    end
    if controller.pxRef ~= nil then controller.pxRef.size = {0.05, 0.02} end
    controller.guiFile = filename
    GUIS[name] = controller
    controller:onGuiSetupFinished()
end
function g_gui:showDialog(name)
    OPEN_DIALOG = GUIS[name]
    GUIS[name]:onOpen()
end

-- --- the scene: nodes with names, children, transforms, shapes, skins and materials ---------------------
NODES = {}
local nextNode = 1000
ClassIds = {SHAPE = "SHAPE"}
RigidBodyType = {NONE = "NONE", DYNAMIC = "DYNAMIC"}
-- o: name, parent, shape (bool), translation, visible, skin (list of bone nodes), materials (list), sphere
function node(o)
    o = o or {}
    nextNode = nextNode + 1
    NODES[nextNode] = {name = o.name or ("node" .. nextNode), parent = 0, children = {}, shape = o.shape == true,
        translation = o.translation or {0, 0, 0}, scale = {1, 1, 1}, visible = o.visible ~= false, skin = o.skin,
        materials = o.materials or {300}, sphere = o.sphere or {0, 0.1, 0, 0.3}, compound = o.shape == true,
        body = o.shape and "DYNAMIC" or "NONE", collisionGroup = o.shape and 255 or 0, params = {}}
    if o.parent ~= nil then link(o.parent, nextNode) end
    return nextNode
end
local function n(id)
    local data = NODES[id]
    if data == nil then error("unknown node " .. tostring(id), 3) end
    return data
end
function getNumOfChildren(id) return #n(id).children end
function getChildAt(id, i) return n(id).children[i + 1] end
function getParent(id) return NODES[id] ~= nil and NODES[id].parent or 0 end
function getName(id) return n(id).name end
function getHasClassId(id, class) return class == ClassIds.SHAPE and n(id).shape end
function getIsCompoundChild(id) return n(id).compound end
function setIsCompoundChild(id, v) n(id).compound = v end
function setRigidBodyType(id, v) n(id).body = v end
function setCollisionFilter(id, group, mask) n(id).collisionGroup = group n(id).collisionMask = mask end
function getShapeBoundingSphere(id) local s = n(id).sphere return s[1], s[2], s[3], s[4] end
function setShapeBoundingSphere(id, x, y, z, r) n(id).sphere = {x, y, z, r} end
function setTranslation(id, x, y, z) n(id).translation = {x, y, z} end
function getTranslation(id) local t = n(id).translation return t[1], t[2], t[3] end
function getWorldTranslation(id) return getTranslation(id) end
function setScale(id, x, y, z) n(id).scale = {x, y, z} end
function getScale(id) local s = n(id).scale return s[1], s[2], s[3] end
function setRotation(id, x, y, z) n(id).rotation = {x, y, z} end
function setDirection(id, dx, dy, dz, ux, uy, uz) n(id).direction = {dx, dy, dz, ux, uy, uz} end
function setVisibility(id, v) n(id).visible = v end
function getVisibility(id) return n(id).visible end
-- the fixtures only translate (no rotation or scale on the source graph), so a frame change is a difference of origins
local function origin(id)
    local x, y, z = 0, 0, 0
    while NODES[id] ~= nil do
        local t = NODES[id].translation
        x, y, z = x + t[1], y + t[2], z + t[3]
        id = NODES[id].parent
    end
    return x, y, z
end
function localToWorld(id, x, y, z)
    local ox, oy, oz = origin(id)
    return ox + x, oy + y, oz + z
end
function localToLocal(a, b, x, y, z)
    local ax, ay, az = origin(a)
    local bx, by, bz = origin(b)
    return x + ax - bx, y + ay - by, z + az - bz
end
function localDirectionToLocal(a, b, x, y, z) return x, y, z end
function link(parent, child)
    local old = NODES[NODES[child].parent]
    if old ~= nil then
        for i, c in ipairs(old.children) do
            if c == child then table.remove(old.children, i) break end
        end
    end
    NODES[child].parent = parent
    if NODES[parent] ~= nil then table.insert(NODES[parent].children, child) end
end
DELETED = {}
function delete(id)
    if xmlHandles[id] ~= nil then
        xmlHandles[id] = nil
        return
    end
    if NODES[id] == nil then return end
    for _, child in ipairs(NODES[id].children) do delete(child) end
    NODES[id].deleted = true
    DELETED[id] = true
end
CLONES = {}
function clone(root, underParent, callOnCreate, addPhysics)
    local remap = {}
    local function copy(old, parent)
        local src = NODES[old]
        local out = node({parent = parent})
        for k, v in pairs(src) do
            if k ~= "children" and k ~= "parent" then
                NODES[out][k] = type(v) == "table" and shallowCopy(v) or v
            end
        end
        remap[old] = out
        for _, child in ipairs(src.children) do copy(child, out) end
        return out
    end
    local out = copy(root)
    for old, new in pairs(remap) do
        if NODES[old].skin ~= nil then
            for i, bone in ipairs(NODES[old].skin) do NODES[new].skin[i] = remap[bone] or bone end
        end
    end
    table.insert(CLONES, {root = out, physics = addPhysics, onCreate = callOnCreate})
    return out
end
function createTransformGroup(name) return node({name = name}) end
function getShapeIsSkinned(id) return n(id).skin ~= nil end
function getNumOfShapeBones(id) return #n(id).skin end
function getShapeBone(id, i) return n(id).skin[i + 1] end
function getNumOfMaterials(id) return #n(id).materials end
function getMaterial(id, i) return n(id).materials[(i or 0) + 1] end
function setMaterial(id, material, i) n(id).materials[(i or 0) + 1] = material end
MATERIAL_MAPS = {}      -- material -> {diffuse, normal, gloss}
local function maps(m) return MATERIAL_MAPS[m] or {} end
function getMaterialDiffuseMapFilename(m) return maps(m).diffuse end
function getMaterialNormalMapFilename(m) return maps(m).normal end
function getMaterialGlossMapFilename(m) return maps(m).gloss end
local nextMaterial = 5000
local function newMaterial(from, kind, file)
    nextMaterial = nextMaterial + 1
    MATERIAL_MAPS[nextMaterial] = shallowCopy(maps(from))
    MATERIAL_MAPS[nextMaterial][kind] = file
    MATERIAL_MAPS[nextMaterial].base = maps(from).base or from
    return nextMaterial
end
function setMaterialDiffuseMapFromFile(m, file) return newMaterial(m, "diffuse", file) end
function setMaterialNormalMapFromFile(m, file) return newMaterial(m, "normal", file) end
function setMaterialGlossMapFromFile(m, file) return newMaterial(m, "gloss", file) end
function setShaderParameter(id, name, x, y, z, w) n(id).params[name] = {x, y, z, w} end

-- the i3d mapping of a pallet XML: VEHICLE_XML entries name the mappings, I3D_MAPPINGS fills them in
I3DUtil = {}
function I3DUtil.loadI3DMapping(xml, root, components, mappings)
    if I3D_MAPPING_FUNCTION ~= nil then I3D_MAPPING_FUNCTION(components, mappings) end
end
-- shared i3d files: SHARED_I3D[filename] = function() return scene end (nil: fails)
SHARED_I3D, I3D_LOADS, I3D_RELEASES = {}, {}, {}
DEFER_I3D = false
g_i3DManager = {}
local nextRequest = 0
function g_i3DManager:loadSharedI3DFile(filename, callOnCreate, addPhysics)
    nextRequest = nextRequest + 1
    local make = SHARED_I3D[filename]
    table.insert(I3D_LOADS, {filename = filename, id = nextRequest, sync = true, onCreate = callOnCreate, physics = addPhysics})
    if make == nil then return 0, nextRequest end
    return make(), nextRequest
end
function g_i3DManager:loadSharedI3DFileAsync(filename, callOnCreate, addPhysics, callback, target)
    nextRequest = nextRequest + 1
    local load = {filename = filename, id = nextRequest, onCreate = callOnCreate, physics = addPhysics,
        callback = callback, target = target}
    table.insert(I3D_LOADS, load)
    if not DEFER_I3D then finishI3D(load) end
    return nextRequest
end
function finishI3D(load)
    local make = SHARED_I3D[load.filename]
    if make == nil then
        load.callback(load.target, 0, "missing")
    else
        load.callback(load.target, make(), nil)
    end
end
function g_i3DManager:releaseSharedI3DFile(id) I3D_RELEASES[id] = (I3D_RELEASES[id] or 0) + 1 end

-- --- the game's production menu (InGameMenuProductionFrame): its list functions record what they see -------
MENU_SEEN = {}
local function seen(frame)
    local pp = frame.selectedProductionPoint or frame.lookupPoint
    if pp == nil then return {} end
    return {inputs = shallowCopy(pp.inputFillTypeIdsArray), outputs = shallowCopy(pp.outputFillTypeIdsArray),
        inputIds = shallowCopy(pp.inputFillTypeIds), outputIds = shallowCopy(pp.outputFillTypeIds),
        productions = shallowCopy(pp.productions)}
end
InGameMenuProductionFrame = {}
for _, name in ipairs({"getNumberOfSections", "getNumberOfItemsInSection", "getTitleForSectionHeader",
    "getCellTypeForItemInSection", "populateCellForItemInSection", "onListSelectionChanged",
    "setSelectedProductionPoint", "updateProductionLists"}) do
    InGameMenuProductionFrame[name] = function(frame, ...)
        MENU_SEEN[name] = seen(frame)
        if MENU_FAIL == name then error("menu function failed") end
        if frame.inner ~= nil and name ~= "getNumberOfSections" then
            InGameMenuProductionFrame.getNumberOfSections(frame)      -- a nested call
        end
        return #(MENU_SEEN[name].productions or {})
    end
end
function InGameMenuProductionFrame.getSelectedProduction(frame)
    MENU_SEEN.getSelectedProduction = seen(frame)
    return frame.lookupProduction, frame.lookupPoint
end
MENU_OPENED = 0
function InGameMenuProductionFrame.onFrameOpen(frame) MENU_OPENED = MENU_OPENED + 1 end
function InGameMenuProductionFrame.updateMenuButtons(frame) frame.menuButtonInfo = {} end

-- --- other engine bits ------------------------------------------------------------------------------------
CollisionFlag = {VEHICLE = 1, DYNAMIC_OBJECT = 2}
SlotSystem = {LIMITED_OBJECT_PALLET = "PALLET"}
OVERLAPS, OVERLAP_HITS = {}, {}
function overlapBox(x, y, z, rx, ry, rz, ex, ey, ez, callback, target, mask)
    table.insert(OVERLAPS, {x = x, y = y, z = z, ex = ex, mask = mask})
    for _, hit in ipairs(OVERLAP_HITS) do target[callback](target, hit) end
end
