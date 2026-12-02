# Auto spawn (AUTO)
Ticked products of a hub keep coming out as full 5,000 L pallets at its pickup lanes while the farm's AUTO SPAWN
switch is on (`scripts/PalletDepotAutoSpawn.lua`; the tick boxes and the switch are on the Logistics page, see
OVW-050).

## Ticks and switch
- **AUTO-001** Only products of a hub (with a pallet spawner and a storage) can be ticked; a tick does not change
  the product's output (Storing, Distributing, Selling).
- **AUTO-002** The AUTO SPAWN switch is the farm setting `autoSpawn` (off by default): switching it keeps the farm's
  other settings and goes the way every farm setting goes (see FARM-030).

## Spawning (server)
- **AUTO-010** Every second the server checks each hub with ticks whose owner is a real farm with AUTO SPAWN on and
  that is neither spawning nor waiting: the first ticked product, in the order of the hub's lines, with at least
  5,000 L in stock is spawned as up to 20 full 5,000 L pallets for the hub's farm, through Spawn goods (full pallets
  only, the lanes take what fits). Nothing else is spawned at that hub until that round is over.
- **AUTO-011** After a round that put out pallets, the product counts as started. After a round that put out none
  (lanes full, pallet limit), or a request that could not be queued, the hub waits 8 seconds before it tries again.
- **AUTO-012** A ticked product that was started and has less than 5,000 L left loses its tick (sent like a
  player's change) and the next ticked product follows; a ticked product that has never had a full pallet is
  skipped and keeps its tick.

## Changes, multiplayer and savegame
- **AUTO-020** A tick change shows at once: the server applies it and sends it to every player; a client applies it
  and sends it to the server. The server applies a player's change only when that player may manage the
  productions of the building's farm, then sends it to every other player. Changes for buildings that are not hubs
  or products that are not outputs are ignored. The change travels as the production point, the fill type (the
  game's fill type bits) and a flag.
- **AUTO-021** A joining player gets a hub's ticks with its join data: a count (UInt16) and the fill types.
- **AUTO-022** The server saves the ticks in `palletDepotAutoSpawn.xml` (`production(i)#placeable` = the
  building's unique id, `product(j)#fillType` = the fill type's name; only buildings with ticks) and reads them back
  when the mission starts, for hubs that still exist and products that are still outputs.
- **AUTO-023** A production point that is removed forgets its ticks and its spawning state.
