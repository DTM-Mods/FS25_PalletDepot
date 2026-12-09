# Collect lost pallets (COLLECT)
A floating "!" marker inside each hub collects the farm's loose pallets from anywhere on the map: pallets that fell
off a truck, were left in a field or parked somewhere. Their goods go into that hub's storage and the pallets are
removed, as if they had been dropped on the unload pad (`scripts/PalletDepotCollect.lua`). Added in 1.6.2.0 at the
control panel; the marker and the prompt at it since 1.7.1.0.

## The control panel and the marker
- **COLLECT-001** Both hubs carry the game's Hörmann control panel
  (`$data/placeables/rudolfHormann/controlPanel/controlPanel.i3d`) as a dynamically loaded part of the building's
  root, at x 13.9, y 0.05, z 6.4 (inside the hall, on the floor against the front wall in the right corner), turned
  180° to face into the hall. The script uses the same spot.
- **COLLECT-002** The panel stands on the floor against the front wall, clear of the front window, the corner
  column and the decor pallets, and a player on foot can walk up to it. [manual]
- **COLLECT-003** The prompt "Collect lost pallets" shows to the player on foot (not in a vehicle) within 1.5 m of
  the marker (measured flat, along the ground), when the player's farm owns the hub and the player may manage that
  farm's productions. Like the game's own prompts it is in the activatable system only while that is true: a check
  every 250 ms adds it and takes it out again.
- **COLLECT-004** Each hub makes its prompt once when it loads in a game with a player (not on a dedicated server),
  not shown until the player comes, and removes it when the hub is removed.
- **COLLECT-005** Both hubs carry a `collectMarker` node on the building's root at x 14.25, y 0.25, z 4.7, over the
  four-pallet stack by the workbench against the right wall inside the hall (`tools/layout.py` DECOR_STACKS
  (14.25, 4.7), COLLECT_MARKER_POS), with a trigger marker showing the game's exclamation mark icon
  (`$data/shared/assets/marker/markerIconExclamationMark.i3d`, floating 1 m above the node), not moved to the
  ground. The game shows it like the hub's other markers (owning farm, trigger markers switched on). The script
  uses the same spot.
- **COLLECT-006** The prompt registers the activate key (ACTIVATE_OBJECT) on press, with its text shown first, like
  the game's barn doors, and releases it when the prompt goes. One press runs one collection: a second run within
  600 ms is ignored.

## Request (server)
- **COLLECT-010** Pressing the key asks for the hub's collection: on the server (or in single player) it is carried
  out at once; a client sends the hub to the server.
- **COLLECT-011** The server carries a client's request out only when that player may manage the productions of the
  hub's farm; a request arriving at a client is ignored.

## Which pallets
- **COLLECT-020** Looked at: every vehicle on the map that is a pallet (the game's pallet flag, with fill units),
  belongs to the hub's farm and holds more than 0 L in at least one fill unit. Pallets of other farms, empty pallets
  and objects that are not pallets (bales, logs) are left alone and not counted.
- **COLLECT-021** A pallet held by a vehicle stays where it is and is not counted: mounted in any way (tension belts,
  a fork, a kinematic load), or in the load of a Universal Autoload trailer when that mod is loaded.
- **COLLECT-022** A pallet is collected whole or not at all: the hub's storage must have room for every product
  on it, counting the pallets already collected in the same press. The storage holds only the hub's own products
  (its lines), so a product the hub does not take has no room. Otherwise the pallet stays and counts as left.
- **COLLECT-023** A collected pallet's liters are added to the hub's storage, product by product, and the pallet is
  deleted.

## Result
- **COLLECT-030** The player who pressed is told "<n> pallets (<liters> L) collected into <building>" ("1 pallet
  (...)" for one) when any were collected, and "<n> pallets left where they are: <building> does not take them or
  has no room" ("1 pallet left where it is: ...") when any were left. With none collected and none left: "No lost
  pallets found". The first is an OK notification, the others are info.
- **COLLECT-031** A client gets the result through a result event (production point, pallets collected as UInt16,
  liters as Int32 rounded, pallets left as UInt16); the host is told directly.
