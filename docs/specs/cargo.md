# Product goods on the own pallets (CARGO)
An own pallet carries the product's real goods: the model of the game's or the mod's own pallet of that product,
fitted to the own pallet's size and layers. The goods are visual only (`scripts/PalletDepotGoodsLook.lua`).

## Which goods
- **CARGO-001** The goods model of a product is the pallet another production on the map spawns it on, else the
  fill type's own pallet (when it is not an own pallet), else a shop pallet made for it (see PAL-031).
- **CARGO-002** When an own pallet gets a product (its fill level changes, or it is loaded), that product's model
  is loaded once, in the background, shared, without its scripts and without physics, its path resolved the way the
  game loads vehicles (relative to its mod, or the game's data folder). Its base size is read from its XML
  (default 1.3 x 0.9 x 1.3 m, at least 0.1 x 0.1 x 0.154 m). A product without any model shows no goods and the
  log says so once.
- **CARGO-003** A model that cannot be loaded is logged once ("Could not load product geometry"). A model that
  arrives after the pallet was deleted or changed product, or after its request was dropped, is deleted and
  released.

## Fitting
- **CARGO-010** The loaded goods are visual only: no shape in them is a compound child, has a rigid body or
  collides.
- **CARGO-011** Goods made of separate objects are drawn per layer: each goods layer of the own pallet gets a copy
  that shows only the model's lowest row of objects (within 0.03 m), scaled to the own pallet's width and length,
  and in height to one layer's share of the pallet above its 0.144 m deck, placed on its layer.
- **CARGO-012** The rows are measured on the objects' tension belt meshes (or the objects): rows more than 0.03 m
  apart are separate; the row height is the distance of the first two rows, or the model's height above the deck
  when it has one row, at least 0.01 m.
- **CARGO-013** Goods whose layers are bones of one skinned mesh (the bone names come from the model's i3d), and
  goods without separate objects, are drawn whole on the first layer, fitted to the pallet's width, length and
  height above the deck, and their height follows the shown layers' share (at least 0.001), standing on the deck.
- **CARGO-014** The game's plank stack (`boardsStackPallet`) is fitted by a shader on its mesh, from its measured
  bounds (x -0.6065 to 0.6073, y 0.1447 to 0.6447, z -0.4159 to 0.4159), with the material of
  `vehicles/plankCargoMaterial.i3d`; its skeleton is never scaled. Without that material it is scaled like other
  goods and the log warns.
- **CARGO-015** Other skinned goods (barrels, buckets, cheese, eggs, ...) are fitted without scaling any bone: each
  bone moves to its fitted spot (parents first), each skinned mesh gets the material of
  `vehicles/skinnedCargoMaterial.i3d` with the product's own diffuse, normal and gloss maps (made once per set of
  maps) and the shader's scale, offset and rotation rows, and the other parts move under one scaled node, keeping
  their pose and hidden parts. The goat milk can pallet is left out of this. Without the material carrier the
  goods are scaled whole and the log warns once.
- **CARGO-016** The model's own wooden pallet is hidden when the goods are not part of it.
- **CARGO-017** The shaders declare the parameters the script sets (`shaders/skinnedCargoFit.xml`: cargoScale,
  cargoOffset, cargoRow0, cargoRow1, cargoRow2; `shaders/plankCargoScale.xml`: cargoScale) and each material
  carrier uses its shader.

## Changes
- **CARGO-020** A pallet that changes product, or is deleted, loses its drawn goods and releases its model. A
  bone list read from a model is kept for the session; a model that cannot be read has no bones.
- **CARGO-021** The goods look like the product's own goods, sit square on the pallet and fill it at every size
  and fill level. [manual]
