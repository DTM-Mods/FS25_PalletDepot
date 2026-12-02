# Other mods (COMPAT)
What the mod changes in other mods when they are installed, without touching their files. None of them is needed.
(Universal Autoload is STACK-010, ModMux is FARM-050.)

## Price Ticker
- **COMPAT-001** With Price Ticker installed, its list of selling stations leaves out the hubs' unload pads (a
  hub's unloading station, or a station whose building is a hub); other stations and the list's order stay.
  Anything that is not a list is passed on unchanged.
- **COMPAT-002** The Price Ticker change is made once: when the scripts load if Price Ticker is already there, else
  when the mission has loaded. Without Price Ticker nothing changes.

## Production Storage Control
- **COMPAT-010** With Production Storage Control installed, its spawn window at a hub offers for every product only
  the own pallets of 1,000, 2,500 and 5,000 L: each with its capacity, how many pallets the stock gives (the last
  takes a rest of 1 L or more), the title "<pallet> (<capacity> <unit>)", the mod's icon without background, the
  own pallet's store size and the package type "pallet from the production's spawner" (6). Its other windows and
  other buildings are not changed.
- **COMPAT-011** When Production Storage Control spawns such a package at a hub, the queued pallet becomes the own
  pallet of that size (file, store size, capacity, `palletDepotCapacity`), so the weight cap and capacity apply (see
  MASS-001). Other package types, sizes that are not own sizes and other buildings are not changed.
- **COMPAT-012** These changes are made once, when the mission has loaded, and only when Production Storage
  Control is installed.
