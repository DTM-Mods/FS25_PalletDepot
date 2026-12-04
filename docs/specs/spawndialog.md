# Spawn goods window (DLG)
The mod's own Spawn goods window, opened from the productions window for the selected production
(`scripts/PalletDepotSpawnDialog.lua`, `gui/PalletDepotSpawn.xml`). Spawning itself is SPAWN.

## Lines and preselection
- **DLG-001** The window has five lines: product, pallet, partial pallet, farm and number of pallets. Without a
  product in stock that can go on pallets it has no lines, no action buttons, and says "Nothing in stock that can
  go on pallets"; otherwise its hint is "Up / down: choose a line. Left / right or Enter / Backspace: change it.
  X / C: 10 pallets less / more, E: all.". Its title is the building's name.
- **DLG-002** It opens on the product selected in the productions window, else the one spawned last at this
  building (while the game runs), else the first. The farms are every farm but the spectator farm, sorted by id;
  it opens on the farm used last at this building, else the player's own.
- **DLG-003** For the same product as last time it opens on the last pallet size and number; otherwise on the
  building's pallet setting (else the first pallet) and 1 pallet. Full pallets only is kept from the last choice
  while the game runs.

## Changing the lines
- **DLG-010** Enter or right changes the selected line forward, Backspace or left backward: product and farm go
  round their lists (a new product keeps the pallet size when it has it), the pallet goes round the sizes, partial
  pallet switches between "Yes: the last pallet takes the rest" and "No: full pallets only", the number goes up or
  down by 1 and wraps between 1 and the most possible.
- **DLG-011** X takes 10 pallets off and C adds 10, within 1 and the most possible; E chooses all pallets and
  selects the number line. Left / right held down repeats every 180 ms.
- **DLG-012** After a change of product, pallet or partial pallet the number is kept within 1 and the most
  possible.

## What it shows
- **DLG-020** The product line shows the product and "<liters> L in stock"; the pallet line "Pallet of <size> L"
  and "<size> L per pallet"; the partial line, when the stock does not divide evenly, "<rest> L stay in stock"
  (full only) or "Last pallet: <rest> L"; the farm line the farm's name and "Your farm" for the player's own; the
  number line "<n> of <max> pallets" ("<n> of 1 pallet" when only one is possible) and the liters going out, or
  "Not enough in stock for a full pallet".
- **DLG-021** The summary says "1 pallet, <liters> L of <product> for <farm>" or "<n> pallets, <liters> L of
  <product> for <farm>", with "<rest> L stays in stock" or "Everything in stock goes out" below; without a full
  pallet "Not enough in stock for a full pallet" and the stock.
- **DLG-022** Before spawning it warns "Pallet limit: only <n> more pallets can be spawned" ("only 1 more pallet
  can be spawned" for one) when the game's pallet limit allows fewer pallets than chosen, else "<n> pallets are
  still standing at the pickup lanes" ("1 pallet is still standing ..." for one) when pallets stand on the spawn
  places; with a warning the summary moves up to make room.
- **DLG-023** The number of pallets is drawn as one block per possible pallet up to 20: chosen full pallets green,
  a chosen part-filled pallet light green and as wide as its share (at least 12 %), the others gray; above 20 a
  bar shows the chosen share instead.
- **DLG-024** The pallet's picture is the shop picture of the product's pallet; when it has none (or a blank
  `store_empty` one) the product's icon is shown on an empty pallet (`textures/ui_palletBase.dds`).
- **DLG-025** The farm line shows the farm's color: in single player the game's single player color, in
  multiplayer the farm's color and its farm icon.
- **DLG-026** The window's layout and colors look right and nothing of the window behind shows through. [manual]

## Spawning and mouse
- **DLG-030** Space spawns: it remembers product, size, number and farm for this building, sends the request,
  closes and refreshes the productions window. With nothing to spawn the action buttons are hidden and Space does
  nothing; Esc closes.
- **DLG-031** The < and > of every line can be clicked with the mouse (with some room around them): the click
  selects that line and changes it backward or forward; the arrow under the mouse lights up green. Clicks on the
  arrows are handled before the line list takes them.
