# Spawn goods (SPAWN)
Spawn goods puts stock of a production on pallets at its pickup lanes: the player picks a product, a pallet size,
the farm that gets them, how many, and whether only full pallets come out. The server checks the request and
spawns the pallets through the building's own pallet spawner (`scripts/PalletDepotSpawn.lua`; the window is
DLG).

## What can be spawned
- **SPAWN-001** At a hub every product can go on the own pallets of 1,000, 2,500 and 5,000 L, in that order; the
  product's pallet in its normal size is not offered. Productions that are not hubs, and productions without a
  pallet spawner, offer no pallets.
- **SPAWN-002** The products offered are the production's outputs with at least 1 L in stock that can go on a
  pallet, sorted by name (a product without a title is "?").
- **SPAWN-003** The number of pallets for an amount: liters (whole liters) divided by the pallet's capacity,
  rounded down when only full pallets come out, else rounded up, at most 100. A capacity of 0 or less gives none.

## Request and checks (server)
- **SPAWN-010** On the server (or in single player) a request is carried out at once; a client sends it to the
  server.
- **SPAWN-011** The server spawns nothing when the product is not an output of the production, the production has
  no spawner or storage, the farm does not exist or is the spectator farm, the pallet size is not offered there,
  or the stock is not enough for one pallet. The number asked for is cut to what the stock gives (full pallets
  only when asked so).
- **SPAWN-012** The pallets are queued at the building's own pallet spawner for the chosen farm, with the own
  pallet of the chosen size for this request only: the spawner's table is as before afterwards.

## Filling the pallets
- **SPAWN-020** Each spawned pallet is emptied, then filled with the product, as much as the stock has up to its
  capacity, and exactly the amount that went on it is taken from the stock.
- **SPAWN-021** With full pallets only, a pallet the stock can no longer fill completely (it changed meanwhile)
  gets nothing and is removed; a spawned pallet that got nothing is removed, so no empty pallet is left.

## Result
- **SPAWN-030** When every pallet of a request has been tried, the player who asked is told: "<n> pallets of
  <product> (<liters> L) spawned at <building>" when any came out ("1 pallet of ..." for one), and, for the first problem met, "<building>: no
  free space at the pickup lanes for <product>", "Pallet limit reached: no more pallets can be spawned" or
  "<product>: the pallet could not be loaded". Problems are critical notifications.
- **SPAWN-031** A client gets the result through a result event (production point, fill type, code as UInt8,
  pallets as UInt8 up to 255, liters as Int32 rounded); the host is told directly. A caller that passes its own
  callback (Auto spawn, see AUTO-010) gets the code and the number of pallets instead, and no message is shown.

## Events
- **SPAWN-040** A client's request travels as the production point, fill type (the game's fill type bits), size
  (UInt16), farm (the game's farm id bits), number (UInt8, at most 255) and the full-only flag. The server carries
  it out only when the player may manage the productions of the building's farm; a client ignores it.
