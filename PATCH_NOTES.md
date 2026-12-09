# 1.7.1.0 - 2026-12-08 - Collect lost pallets: floating "!" marker

- The Collect lost pallets prompt never showed in game (seen on the server with converted hubs). It was added to the game's activatable system for good when the hub loaded and only hid itself beyond 2 m; every prompt of the game itself is added when the player arrives and taken out when they leave.
- New: a floating "!" marker (the game's `markerIconExclamationMark.i3d`, like the hub's wrench, load and unload markers) over the four-pallet stack by the workbench, against the right wall inside the hall. It shows only to the owning farm and while trigger markers are switched on, like the others. New node `collectMarker` in `i3d/depot.i3d` (and both hub i3ds), `<triggerMarker>` and mapping in both placeable XMLs; also in `tools/layout.py` (`COLLECT_MARKER_POS`), `tools/build_warehouse.py` and `tools/gen_placeables.py` so a rebuild keeps it.
- `scripts/PalletDepotCollect.lua`: a range check every 250 ms adds the prompt when the player is on foot within 1.5 m of the marker (flat), in the hub's farm and allowed to manage its productions, and takes it out when not. The key is registered like the game's barn doors (`registerCustomInput` on ACTIVATE_OBJECT, text priority very high), with a 600 ms guard so one press runs one collection. The Hörmann control panel stays as decoration.
- Spec COLLECT-003/004 changed, COLLECT-005/006 new, HUB-021 counts 73 mappings; offline tests for each. Untested in game.

# 1.7.0.0 - 2026-12-06 - New zip name FS25_LogisticsHub

- The mod now ships as one zip, `FS25_LogisticsHub.zip` (the build and CI no longer make `FS25_PalletDepot.zip`).
- Savegames made with the old `FS25_PalletDepot.zip` carry over: `scripts/PalletDepot.lua` wraps the game's `NetworkUtil.convertFromNetworkFilename` and reads a saved `$moddir$FS25_PalletDepot/...` (hubs in placeables.xml, own pallets in vehicles.xml) as this mod's path, so the store item is found and the hub loads with its saved stock and lines. The next save writes the new name. The mod's own savegame files (options, schedules, auto spawn, pallets) have fixed names and need nothing.
- Only while a mod called `FS25_PalletDepot` is not loaded itself (`g_modIsLoaded`); the old-name build changes nothing. Never load both zips.
- Spec PKG-030 changed (one zip), PKG-032/033 new; offline tests for each. Untested in game.
# 1.6.2.0 - 2026-12-06 - Collect lost pallets

- New: a control panel inside each Logistics Hub (the game's Hörmann panel, front right corner of the hall). Walk up to it and press the key to collect your farm's lost pallets from anywhere on the map: pallets that fell off a truck, were left in a field or parked somewhere. Each pallet goes whole into that hub's storage and disappears, like dropping it on the unload pad.
- Pallets still on a vehicle stay where they are: strapped down, on a fork or loaded by Universal Autoload. Pallets of products the hub doesn't take, or that no longer fit in its storage, stay too, and the message says how many. Other farms' pallets, empty pallets, bales and logs are never touched.
- Works in multiplayer: the server collects, and only players allowed to manage the farm's productions can use the panel.
- Offline tests for the new panel (12 requirements, COLLECT-001 to COLLECT-031). Untested in game.

# 1.6.1.2 - 2026-12-04 - Running costs per month, "1 pallet"

- Fixed: the Finances page (and the CSV export) multiplied each line's running costs by the days per month. Like the cycles per hour (1.6.1.1), the game's running costs per hour are for one day per month and are charged slower with more days, so a month always costs 24 times the hourly rate. At 3 days per month the page showed three times the real costs. Daily upkeep is still counted per day.
- Fixed: one pallet now reads "1 pallet" in the spawn message, the pallet limit and pickup lane warnings and the number line of the Spawn goods window (was "1 pallets").
- The pallet setting's description lists all three own pallet sizes (1,000, 2,500 and 5,000 L).
- Cleanup: two code branches that could never run (a size-0 pallet in the Spawn goods window, a non-hub check inside the hub-only pallet code) are gone; stale comments (key D, product counts) fixed. README: version, product counts (201 / 83) and the Highlands Fishing pack; ModHub sheet version.
- Offline tests for each fix. Untested in game.

# 1.6.1.1 - 2026-12-04 - Supply time, fresh lists, hubs found by their path

- Fixed: the Logistics page's Supply column counted a line's cycles per hour as if a month had one day. The game's cycles per hour are for one day per month and run slower with more days, so at 3 days per month the column showed a third of the real time. It now divides by the days per month.
- Fixed: in the game's productions menu, selecting a hub, then a building that is not a hub, then the same hub again kept the hub's old shortened lists. Selecting a hub after any other building now makes them again.
- Fixed: a hub recognized only by its config file path (not by its mod environment) kept "Stored product" as its line names and loaded the lines of FedMods / DLC products that aren't there. Line names and the product check now use the same hub rule as the rest of the mod.
- Offline tests for each fix. Untested in game.

# 1.6.1.0 - 2026-11-20 - Skewed cargo on depot pallets

- Fixes the skewed / sheared goods on depot pallets for barrel, bucket, butter, canola oil, cement bags, cheese, chocolate, egg boxes, lettuce, potato chips, prefab walls, silage additive, soup cans, strawberries, tomatoes and wool (the game's pallets whose goods are one skinned piece placed by bones). Planks keep their 1.5.6.0 fit; goat milk is left as it was (it never comes out of a depot).
- Cause: the whole native model was scaled to our 1.20 x 0.80 m pallet, and scaled bones distort skinned meshes.
- Now no bone or bone parent is scaled. Each piece is stretched in its own space by a new shader (shaders/skinnedCargoFit.xml, the product's own diffuse/normal/specular maps through vehicles/skinnedCargoMaterial.i3d), each bone is moved to its fitted spot, and rigid parts (fruit, leaves, straps) sit under one scaled node with their pose and visibility kept.
- Verified in GIANTS Editor: all 16 products at 5,000 L full and half and at 1,000 L on a moved, turned pallet, before/after. 51 offline tests pass (new: bones never scaled and moved to their fitted height, goat milk unchanged). Untested in game.

# 1.6.0.0 - 2026-11-18 - Auto spawn

- Logistics page: AUTO column with a tick box for every Logistics Hub product (clicked with the mouse), and the farm's AUTO SPAWN on/off button in the page strip (ADAddOn's ON/OFF button). Only on the Logistics page; only hubs (our 5,000 L pallet exists there only).
- While AUTO SPAWN is on, the server spawns full 5,000 L pallets of ticked products with at least 5,000 L in stock in groups (as many full pallets as the stock has, up to 20 per round; the lanes take what fits; checked every second), through the Spawn goods code. Lanes full: it waits (8 s retries, no messages) until a truck has taken the pallets away. A hub works down its ticked products in Logistics-page order, one product after another: when less than a full pallet is left after spawning from it, its tick is taken off and the next ticked product starts. A ticked product that never had a full pallet is skipped and keeps its tick.
- A tick does not change the product's output mode (Storing / Distributing / Selling).
- Ticks saved in palletDepotAutoSpawn.xml (savegame), the switch with the farm settings (palletDepotAutoManager.xml); both synced in multiplayer, changes need the right to manage productions.

# 1.5.8.5 - 2026-11-18 - Hide inactive is remembered

- Logistics page: the Hide/Show inactive toggle (C) is saved in the player's own settings file (modSettings/PalletDepot/settings.xml) and restored on the next start, instead of resetting every session.

# 1.5.8.4 - 2026-11-17 - Settings on ModMux's LIVE tab

- With ModMux installed, the farm settings of the productions window (auto-management, the three alerts, low and high threshold) and the personal "Hide sites without active productions" are also instant switches on ModMux's LIVE tab. Farm settings go to the server like from the Settings tab and need the right to manage productions; without it you get the usual message and nothing changes.

# 1.5.8.3 - 2026-11-17 - GIANTS' ModHub guidelines

- Description in GIANTS' ModHub layout (category, price, upkeep or hotkeys at the top).
- New mod icon in the ModHub standard.
- Shop images without mipmaps, as ModHub wants.
- No modder names in the description and the game texts any more.

# 1.5.8.2 - 2026-11-17 - Current game version

- Updated for the current game version: modDesc descVersion 116 (the game build of 2026-10-27; GIANTS TestRunner 0.9.24 accepts only 116).

# 1.5.8.1 - 2026-11-16 - Pass GIANTS' ModHub checks

- Meets GIANTS' ModHub checks (TestRunner). The mod icon is 512 x 512 (DXT1, no mipmaps); the buildings' shop pictures keep 3 mipmaps (tools/dds_mips.py, which render_store.py now runs; it renders the icon at 512 px).
- The Spawn goods window names its own pictures (textures/ui_*.dds) by their full path, so the check sees they are used. No visible change.
- The zip leaves out what the game never loads: the source images in src/, the Blender export i3d/depot.i3d and the unused pallet_goods textures. tools/build_mod.py now reads .modignore, the same list the DTM CI uses.
- Both buildings state their daily upkeep in the shop data (0, so still no upkeep).
- Errors are no longer hidden: they show in the log. The production menu's lists, the month names of schedules and the goods shown on pallets now call the game directly instead of catching its errors; if a menu function stops with an error, the depot's own tables are still put back on the next frame, and a pallet gets its capacity back on its next fill change.

# 1.5.8.0 - 2026-11-16 - Restore depot pallet pickup

- Fixes the loading failure introduced in 1.5.7.0. Universal Autoload can recognize depot pallets again and offer its loading action.
- The size lookup now reads the collision's numeric node ID from the game's mapping record. Missing collision mappings retain Autoload's original measurement.
- Regression checks use the game's mapping format and Universal Autoload's actual pickup callback, eligibility counts and loading-action gate, covering all three sizes and access/material filters. The released code fails these checks; the correction passes all 50 offline tests. Untested in game.

# 1.5.7.0 - 2026-11-16 - Match plank height and Autoload spacing

- Full 5,000 L planks fill the large pallet's 1.464 m height, so the visible cargo reaches the existing stacking and belt surface. The 1,000 / 2,500 L sizes likewise fill their 0.364 / 0.804 m heights; part-filled loads follow the complete layers.
- Fixes the game-only cargo-loading error that left a short plank bundle inside the full-size collision.
- Depot pallets report their 1.20 x 0.80 m footprint to Universal Autoload, preventing a bad cached measurement from wasting trailer space. The Krone Profi Liner fits three narrow sides across; partially emptied pallets retain their current collision height.
- Verified in GIANTS Editor with the unavailable game function disabled, plus the installed Universal Autoload packing code. Offline checks cover all three pallet sizes, partial loads and a bad cached size. Untested in game.

# 1.5.6.0 - 2026-11-16 - Align plank stacks with their pallet

- Plank stacks stay square with their wooden pallet when spawned or turned. The original game mesh and its diffuse, normal and specular textures are retained.
- Planks fit the 1.20 x 0.80 m base and the full 0.364 / 0.804 / 1.464 m heights of the 1,000 / 2,500 / 5,000 L pallets. Part-filled stacks follow the existing complete-layer collision height.
- Removes the failed 1.5.4.0/1.5.5.0 experiments. This correction is limited to the native boards-stack model; other cargo, capacity, weight and autoload behavior are unchanged.
- Verified in GIANTS Editor at three rotations and every partial-load height; 44 offline tests pass. Untested in game.

# 1.5.5.0 - 2026-11-16 - Fix skewed plank stacks (second attempt)

- 1.5.4.0 did not fix it and is reverted: cargo code is back to 1.5.3.0 with one change. One-mesh cargo (planks, barrels, wool, etc.) was copied with clone(), and the copy kept following the original model's bones, so the stacks drew skewed and off the pallet. It now uses the loaded model itself, like the game's own pallets.
- Test harness: added stand-ins for loadXMLFile, getName and setRotation (11 tests had failed since 1.5.3.0).
- Untested in game.

# 1.5.4.0 - 2026-11-16 - Fix leaning, sliding plank stacks

- Fixes planks (and other one-mesh cargo: barrels, buckets, cement bags, wool, etc.) leaning and hanging off the pallet. Uneven stretching sheared the skinned mesh; it is now scaled evenly and whole copies are stacked to fill the 1,000 / 2,500 / 5,000 L heights, with copies hidden as the pallet empties.
- Untested in game.

# 1.5.3.0 - 2026-11-15 - Fix stretched, overlapping cargo (planks and others)

- Fixes depot pallets showing tall stretched, overlapping slabs (planks, barrels, buckets, butter, cement bags, chocolate, potato chips, strawberries, tomatoes, wool, prefab walls, silage additive, and any mod pallet built the same way). Their layers are bones of one skinned mesh, so hiding a layer hid nothing and every layer drew the whole stack. Such cargo is now drawn once, fitted to the pallet's size (1,000 / 2,500 / 5,000 L) and shrinking with the fill level.
- Stacking collision, sizes, weights and liters unchanged (cargo stays visual only).
- Untested in game.

# 1.5.2.0 — 2026-11-13 — Restore missing cargo

- Fixes loaded pallets showing only wood: native product model paths now resolve against the original game or mod directory, following the game vehicle loader. Covers relative mod paths and base-game data paths.
- Fixes the missing CPU mesh flag on the shape used for tension belts.
- Keeps the 1 / 3 / 6 layers, capacities, stacking collision and 400 kg cap.
- Untested in game. Regression checks reproduce the 1.5.1.0 failure and pass after the correction.

# 1.5.1.0 — 2026-11-13 — Real product cargo and corrected heights

- Lettuce uses its original open crates and visible lettuce heads; carrot bags use the original bags, meshes and textures. Other products likewise load their original game or installed-mod cargo instead of HUD pictures on closed boxes.
- Full 1,000 L pallets are one layer tall (0.364 m including wood). Full 2,500 L pallets are three layers tall (0.804 m). The 5,000 L size remains six layers (1.464 m).
- Keeps the existing built-in stacking collision, fork gaps, 400 kg weight limit, liters and multiplayer synchronization. Native cargo is visual only.
- Original material maps are loaded from the installed game/mods. No copied third-party models or texture cache is shipped.
- Lettuce and carrot-bag cargo rendered and visually checked in GIANTS Editor in all three sizes. Native crates, leaves, bag geometry and textures are present. Untested in game: physics, multiplayer and other products. Indivisible cargo is fitted as a complete assembly to the depot collision envelope.

# 1.5.0.1 — 2026-11-13 — Carton flicker fix

- Product pictures on the depot cartons no longer flicker with plain white boxes. The white backing box inside each carton was only 0.2 mm under the label (z-fighting); it is now 5 mm under it.

# 1.5.0.0 — 2026-11-13 — Pallets with matching heights

- Depot spawns now use our own product-labeled cartons in 1,000 L, 2,500 L and 5,000 L sizes.
- All three sizes use a 1.20 × 0.80 m base. Full heights, including the wooden pallet, are 0.584 m, 1.024 m and 1.464 m.
- Cartons appear in complete layers, rounded up. When goods are sold, the visible layers and built-in collision shrink together.
- Mix sizes when stacking or loading a truck. Universal Autoload measures the pallet collision using its own code.
- Keeps the 400 kg weight cap, fork gaps, product information, Spawn goods window, saved liters and multiplayer synchronization.
- Pallets from earlier saves that use another product's model keep that model. Newly spawned depot sizes use the new models. Other productions keep their existing pallets.
- Untested in game. Offline game-Lua and source-build validation are recorded with the implementation handoff.
