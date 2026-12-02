# Rack pallets (RACK)
The racks inside the hall show loaded pallets that grow with the hub's stock. Purely visual, on every player's
game.

## Racks
- **RACK-001** Each hub shows one rack pallet unit per 2,000 L of its total stock, rounded up, at most all units:
  the children of the node `stock` (searched at most two levels below the building's root), first child first.
  Units beyond that number are hidden.
- **RACK-002** The racks are updated every 5 seconds on every game with a client (not on a dedicated server), the
  first time on the first update; a unit's visibility is only set again when the number of shown units changes.
- **RACK-003** A hub without a `stock` node shows nothing, and the log names its file once. Hubs that are sold
  or removed are forgotten.
- **RACK-004** The rack pallets look like loaded pallets on the shelves. [manual]
