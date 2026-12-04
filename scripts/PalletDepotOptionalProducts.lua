-- Pallet Depot: lets both depots load with or without the FedMods packs and the Beans & Alpacas and Highlands
-- Fishing DLCs.
--
-- The depots list the base products, the FedMods products and the Beans & Alpacas and Highlands Fishing products.
-- Before a depot's production point reads its XML, this removes every line, storage capacity and trigger fill type
-- whose product the game does not know or that has no pallet, so without those mods the depot simply offers the base
-- products.
-- The pallet check matters for the DLC: its files are encrypted, so its list may hold bulk goods (ores, crops).

PalletDepotOptionalProducts = {}
PalletDepotOptionalProducts.modName = g_currentModName

function PalletDepotOptionalProducts.isKnown(fillTypeName)
    local fillType = fillTypeName ~= nil and g_fillTypeManager:getFillTypeByName(fillTypeName) or nil
    return fillType ~= nil and fillType.palletFilename ~= nil
end

-- removes the elements at path(i) whose fill type (path(i) .. attribute) is unknown; returns how many
function PalletDepotOptionalProducts.removeUnknown(xmlFile, path, attribute)
    local unknownKeys = {}
    xmlFile:iterate(path, function(_, elementKey)
        if not PalletDepotOptionalProducts.isKnown(xmlFile:getString(elementKey .. attribute)) then
            table.insert(unknownKeys, elementKey)
        end
    end)
    for i = #unknownKeys, 1, -1 do        -- last first, so the remaining indices stay valid
        xmlFile:removeProperty(unknownKeys[i])
    end
    return #unknownKeys
end

-- keeps only known names in a space-separated fillTypes attribute of every element at path(i)
function PalletDepotOptionalProducts.filterLists(xmlFile, path)
    xmlFile:iterate(path, function(_, elementKey)
        local names = xmlFile:getString(elementKey .. "#fillTypes")
        if names ~= nil then
            local known = {}
            for _, name in ipairs(string.split(names, " ")) do
                if PalletDepotOptionalProducts.isKnown(name) then
                    table.insert(known, name)
                end
            end
            xmlFile:setString(elementKey .. "#fillTypes", table.concat(known, " "))
        end
    end)
end

-- loaded with this mod's environment, or a hub by the shared rule (its building's environment or config file path;
-- the game sets owningPlaceable before it loads the production point)
function PalletDepotOptionalProducts.isDepot(productionPoint, customEnvironment)
    return customEnvironment == PalletDepotOptionalProducts.modName or PalletDepot.isDepot(productionPoint)
end

function PalletDepotOptionalProducts.load(productionPoint, superFunc, components, xmlFile, key, customEnvironment, ...)
    if PalletDepotOptionalProducts.isDepot(productionPoint, customEnvironment) then
        local skipped = PalletDepotOptionalProducts.removeUnknown(xmlFile, key .. ".productions.production",
            ".outputs.output(0)#fillType")
        if skipped > 0 then
            PalletDepotOptionalProducts.removeUnknown(xmlFile, key .. ".storage.capacity", "#fillType")
            PalletDepotOptionalProducts.filterLists(xmlFile, key .. ".sellingStation.unloadTrigger")
            PalletDepotOptionalProducts.filterLists(xmlFile, key .. ".sellingStation.palletTrigger")
            Logging.info("Pallet Depot: %d products skipped (FedMods packs or DLCs not loaded, or no pallet)",
                skipped)
        end
    end
    return superFunc(productionPoint, components, xmlFile, key, customEnvironment, ...)
end

ProductionPoint.load = Utils.overwrittenFunction(ProductionPoint.load, PalletDepotOptionalProducts.load)
