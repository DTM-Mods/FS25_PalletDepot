-- scripts/PalletDepotSpawn.lua: what the Spawn goods window offers and what the server spawns.
local tests = {}

function tests.offersPalletsPerProduct()
    local pp = newProductionPoint(true)
    local products = PalletDepotSpawn.getProducts(pp)
    assertEqual(#products, 3, "SPAWN-002 products in stock")
    assertEqual(products[1].fillType, 5, "SPAWN-002 sorted by name")
    assertEqual(#products[1].pallets, 3, "SPAWN-001 1,000 L + 2,500 L + 5,000 L (no normal size)")
    assertEqual(#products[2].pallets, 3, "SPAWN-001 a hub product without a pallet of its own gets our three sizes")
end

function tests.otherProductionsOnlyOfferProductsWithPallets()
    local pp = newProductionPoint(false)
    local products = PalletDepotSpawn.getProducts(pp)
    assertEqual(#products, 0, "SPAWN-001 our pallet sizes only in the depots")
end

function tests.maxPallets()
    assertEqual(PalletDepotSpawn.getMaxPallets(30987, 5000), 7, "SPAWN-003 with the rest")
    assertEqual(PalletDepotSpawn.getMaxPallets(30987, 5000, true), 6, "SPAWN-003 full only")
    assertEqual(PalletDepotSpawn.getMaxPallets(4000, 5000, true), 0, "SPAWN-003 not enough for a full one")
end

function tests.spawnsSizedOwnPalletsAndTakesTheRest()
    local pp = newProductionPoint(true)
    local spawner = pp.palletSpawner
    PalletDepotSpawn.request(pp, 5, 5000, 2, 7)
    assertEqual(spawner.fillTypeIdToPallet[5], pp.gamePallet, "SPAWN-012 spawner table restored")
    spawner:run()
    assertEqual(#spawner.spawned, 7, "SPAWN-011 pallets")
    assertEqual(spawner.spawned[1].file, "/mods/FS25_PalletDepot/vehicles/depotPallet5000.xml", "SPAWN-012 our own 5,000 L model")
    assertEqual(spawner.spawned[1].sized, 5000, "SPAWN-012 PAL-024 holding 5,000 L")
    assertEqual(spawner.spawned[1].farm, 2, "SPAWN-012 for the chosen farm")
    assertEqual(spawner.spawned[6].fill, 5000, "SPAWN-020 full")
    assertEqual(spawner.spawned[7].fill, 987, "SPAWN-020 the last one takes the rest")
    assertEqual(pp.storage.fillLevels[5], 0, "SPAWN-020 stock")
end

function tests.fullOnlyLeavesTheRest()
    local pp = newProductionPoint(true, {[5] = 12500})
    PalletDepotSpawn.request(pp, 5, 5000, 1, 5, true)
    assertEqual(#pp.palletSpawner.queue, 2, "SPAWN-011 clamped to full pallets")
    pp.palletSpawner:run()
    assertEqual(pp.storage.fillLevels[5], 2500, "SPAWN-020 rest stays")
end

function tests.fullOnlyRemovesAPalletTheStockCanNoLongerFill()
    local pp = newProductionPoint(true, {[5] = 5000})
    PalletDepotSpawn.request(pp, 5, 5000, 1, 1, true)
    pp.storage.fillLevels[5] = 4000
    pp.palletSpawner:run()
    assertEqual(pp.palletSpawner.spawned[1].deleted, true, "SPAWN-021 removed")
    assertEqual(pp.storage.fillLevels[5], 4000, "SPAWN-021 nothing taken")
end

function tests.noSpaceIsReported()
    local pp = newProductionPoint(true, {[5] = 1500})
    pp.palletSpawner.space = 1
    notifications = {}
    PalletDepotSpawn.request(pp, 5, 1000, 1, 50)
    assertEqual(#pp.palletSpawner.queue, 2, "SPAWN-011 clamped to the stock")
    pp.palletSpawner:run()
    assertEqual(pp.storage.fillLevels[5], 500, "SPAWN-020 one pallet came out")
    assertEqual(notifications[2], "pdo_spawnNoSpace", "SPAWN-030 warning")
end

function tests.rejectsBadRequests()
    local pp = newProductionPoint(true)
    PalletDepotSpawn.request(pp, 5, 1000, 7, 1)     -- unknown farm
    PalletDepotSpawn.request(pp, 5, 3000, 1, 1)     -- size not offered
    PalletDepotSpawn.request(pp, 9, 1000, 1, 1)     -- not an output
    assertEqual(#pp.palletSpawner.queue, 0, "SPAWN-011 nothing queued")
end

function tests.plainPalletForProductsWithoutOne()
    local pp = newProductionPoint(true)
    PalletDepotSpawn.request(pp, 6, 1000, 1, 1)
    pp.palletSpawner:run()
    assertEqual(pp.palletSpawner.spawned[1].file:find("depotPallet1000") ~= nil, true, "SPAWN-001 our plain 1,000 L pallet")
    assertEqual(pp.palletSpawner.spawned[1].fill, 400, "SPAWN-020 the cheese in stock")
end

return tests
