# Storing (STORE)
The mod's own Storing output: a product set to Storing stays in the building until it is spawned with Spawn goods,
delivered or sold. It is the game's Keep output with the product left out of the automatic spawning, so the game's
menus and other mods keep working (`scripts/PalletDepotStoring.lua`).

## What Storing does
- **STORE-001** A product set to Storing is left out of the production's table of automatically spawned products;
  it stays in the spawner's table, so Spawn goods still puts it on pallets.
- **STORE-002** Hubs store every product by default; other productions do not, unless a product is set to Storing.
  With Production Storage Control installed (it adds its own `STORE` output mode) there is no default: its own
  Storing is in charge.
- **STORE-003** A choice per product (Storing or not) overrides the default, both ways.
- **STORE-004** The default is applied once a production point first updates its production (also for buildings
  placed during the game), and only once per production point.

## Changes, multiplayer and savegame
- **STORE-010** Changing a product's choice shows at once: the server applies it and sends it to every player; a
  client applies it and sends it to the server. A choice for a product that is not an output of the production
  point is ignored.
- **STORE-011** The server applies a player's change only when that player may manage the productions of the
  building's farm, then sends it to every other player. The change travels as the production point, the fill type
  (the game's fill type bits) and a flag.
- **STORE-012** A joining player gets every choice of a production point with its join data: a count (UInt16),
  then fill type and flag per choice.
- **STORE-013** The server saves the choices in `palletDepotStoring.xml` (`production(i)#placeable` = the building's
  unique id, `product(j)#fillType` = the fill type's name, `#store`) and reads them back when the mission starts,
  for buildings that still exist and products that are still outputs; a missing `#store` counts as Storing.
- **STORE-014** A production point that is removed forgets its choices.
