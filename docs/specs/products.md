# Hubs and their products (PROD)
How the scripts recognize a Logistics Hub, and what they change while a hub loads: each line is named after its
product, and products of mods or packs that are not loaded are left out, so a hub loads with or without them.

## Which buildings are hubs
- **PROD-001** A production point is a hub when its building (placeable) belongs to this mod: its custom
  environment is this mod's name, or its config file path contains this mod's name. A production point without a
  building is not a hub.
- **PROD-002** The hubs on the map are the production points that are hubs and have a storage with fill levels;
  asked for one farm, only that farm's. Without a production chain manager there are none.
- **PROD-003** A hub's total stock is the sum of its fill levels.

## Line names
- **PROD-010** Once a hub's production point (loaded with this mod's environment, or its building is a hub by
  PROD-001: its custom environment or its config file path) has loaded successfully, every line is named after its product: the title of its primary product
  fill type, else of its first output. A line whose product has no title keeps its name; lines of other production
  points and of a hub that failed to load keep theirs.

## Products that are not loaded
- **PROD-020** Before a hub's production point (loaded with this mod's environment, or its building is a hub by
  PROD-001: its custom environment or its config file path) reads its XML, every line whose
  product (first output) the game does not know, or knows but without a pallet, is removed from the XML. Other
  production points' XML is not touched.
- **PROD-021** When at least one line was removed, the storage capacities of unknown products are removed too, the
  fill type lists of the unload trigger and of the pallet triggers keep only known products, and the log says
  "Pallet Depot: <n> products skipped (FedMods packs or DLCs not loaded, or no pallet)". When nothing was
  removed, nothing else changes.
