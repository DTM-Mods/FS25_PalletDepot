# Goods layers and stacking (STACK)
The own pallets show their goods in whole layers and their built-in collision follows the same layers, so pallets
stack on each other at the height of what they carry. Universal Autoload gets their real footprint and height
(`scripts/PalletDepotStack.lua`).

## Layers
- **STACK-001** On an own pallet the number of goods layers shown is the fill share times the number of layers,
  rounded up (a tiny rounding error does not add a layer): at least one layer when it holds anything, none when it
  is empty. Each layer's visibility is set only when it changes, and the tension belts are updated then.
- **STACK-002** The stacking collision animation is moved to the shown share of the layers: its scale is
  max(0.001, shown / layers) and the animation time (scale - 0.001) / (1 - 0.001); the animation is stopped without
  a network event and its stop time set there. The first time, the animation is put to its end first, because the
  model starts full.
- **STACK-003** The layers are worked out again after the game's fill level change, after every fill level change
  of a pallet that is not being deleted, and after the pallet's and its fill unit's post-load.
- **STACK-004** Pallets that are not own pallets, pallets without goods contents or fill units, and fill units
  without capacity are left as the game shows them.

## Universal Autoload
- **STACK-010** With Universal Autoload installed, the size it uses for an own pallet is a copy of its measurement
  with the pallet's width and length (1.20 x 0.80 m, `width` the smaller and `length` the larger), the height of the
  deck plus the collision's current share of the rest, and no offset. Its cached measurement is not changed.
- **STACK-011** Other objects, objects without a measurement yet and own pallets whose collision node cannot be
  found keep Universal Autoload's own measurement.
- **STACK-012** The size lookup is wrapped once, when the mission has loaded, and only when Universal Autoload is
  installed.
- **STACK-013** Mixed sizes of own pallets stack on each other and on trucks without floating, sinking or falling
  off, and Universal Autoload puts them three across on a trailer. [manual]
