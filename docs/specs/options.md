# Hub capacity option (OPT)
Each hub has a capacity option: how much of each product it stores (`scripts/PalletDepotOptions.lua`; shown on the
productions window's Settings page, see OVW-040).

## Capacity
- **OPT-001** The capacity per product can be 100,000, 500,000 or 1,000,000 L; a hub without a saved option has
  1,000,000 L.
- **OPT-002** Applying the option sets the storage capacity of every product of that production point to it. Stock
  above a lowered capacity stays; the hub just takes no more of that product.

## Changes, multiplayer and savegame
- **OPT-010** A change shows at once: the server applies it and sends it to every player; a client applies it and
  sends it to the server, which applies it only when that player may manage the productions of the building's farm,
  then sends it to every player. The change travels as the production point and the capacity (Int32).
- **OPT-011** A joining player gets a hub's option with its join data: a flag whether it has one, then the capacity
  (Int32).
- **OPT-012** The server saves the options in `palletDepotOptions.xml` (`depot(i)#placeable` = the building's
  unique id, `#capacity`) and reads them back when the mission starts, for buildings that still exist; a missing
  capacity is 1,000,000 L.
- **OPT-013** A pallet size saved in `palletDepotOptions.xml` by a version up to 1.0.0.24 (`#pallet`) becomes the
  production's pallet setting when it has none (see PAL-020).
- **OPT-014** A production point that is removed forgets its option.
