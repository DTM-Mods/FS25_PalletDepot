# Weight cap and pallet capacity (MASS)
No pallet a hub spawns, and no pallet of the own sizes, weighs more than 400 kg, whatever the product; it still
holds its full liters. A pallet spawned with one of the own sizes holds that many liters. Both are kept through
saving, loading and multiplayer (`scripts/PalletDepotPalletMass.lua`).

## Spawning (server)
- **MASS-001** Every pallet a hub's pallet spawner spawns, and every pallet spawned from a sized entry (see
  PAL-024) at any production, gets a weight cap of 400 kg (`maxComponentMass` 0.4 t) and ignores the fill limit,
  before the spawner fills it. Other spawns are not changed, and clients change nothing.
- **MASS-002** A pallet spawned from a sized entry gets that capacity on its fill unit; the pallet's own capacity
  from its XML is remembered as its look capacity.
- **MASS-003** The server tells every player about a capped pallet (the vehicle, the cap in kg as UInt16 and the
  capacity in liters as Int32); their games apply the capacity, then the cap. The log names the pallet, the cap and
  the capacity.

## Keeping the cap
- **MASS-010** Every weight update of a capped vehicle puts the cap back first, so nothing that resets the
  maximum mass removes it.
- **MASS-011** A capacity or cap of 0 or less, or for no vehicle, changes nothing.

## Joining players
- **MASS-020** Each vehicle's join data ends with a flag whether it is capped, followed by the cap in kg (UInt16);
  a joining player applies it.
- **MASS-021** A pallet's fill unit join data starts with a flag whether it has an own capacity, followed by the
  capacity (Int32), before the game's fill levels, so the joining player has the capacity before the liters. Only
  the server writes it and only clients read it.

## Savegame
- **MASS-030** A capped vehicle saves its cap as `#palletDepotMaxMass` and its own capacity as
  `#palletDepotCapacity` on its savegame entry.
- **MASS-031** When a vehicle loads from a savegame, a saved capacity is applied before the saved liters go back
  in, and a vehicle with a saved cap or a saved capacity gets today's 400 kg cap (also one saved with an older cap,
  or a pallet of an own size saved without a cap).

## Goods on resized product pallets
- **MASS-040** A pallet that is not an own pallet but has a changed capacity shows its goods against its look
  capacity: while the game counts the visible goods, the fill unit has its look capacity, and afterwards the real
  one again. If that count stopped with an error before, the real capacity is put back first. Own pallets and
  pallets without a changed capacity are counted the game's way.
