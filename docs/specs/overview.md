# Productions window (OVW)
Right Shift + P opens one table of all the player's productions, not only the hubs, with five pages: Productions
(stock), Recipes, Finances, Logistics and Settings (`scripts/PalletDepotOverview.lua`, `gui/PalletDepotOverview.xml`).
Changes go through the game's own events, so they work in multiplayer.

## Opening
- **OVW-001** The action `PALLET_DEPOT_OVERVIEW` (Right Shift + P) is registered with the player's global actions,
  its help text visible at very low priority, and opens the window; the window's styles are loaded the first time
  only.
- **OVW-002** The window lists every production point of the player's farm that has a storage, sorted by name
  (case does not matter); a name gets " (S)" or " (P)" when the building shares its throughput or runs its lines in
  parallel. With "Hide sites without active productions" on, buildings whose lines are all off are left out.
  Without any it shows "No productions".
- **OVW-003** The top shows "<sites> sites · <running> / <lines> productions running" and the page's title
  ("Productions", "Recipes", "Finances", "Logistics", "Settings"); the page strip highlights the current page, and
  clicking a page in the strip opens it.

## Productions page
- **OVW-010** Each building shows its inputs (X: its outputs) as "<stored> / <capacity> L" with the product's icon,
  five per line, the building's name on its first line only; outputs are the products its lines put out and stored
  products that are no input. Numbers are whole, with "," between thousands. A building with nothing to show reads
  "Nothing in stock".
- **OVW-011** Hubs list only products with more than 0.5 L in stock. A product with 0.5 L or less is dimmed, one
  above 90 % of its capacity orange.
- **OVW-012** A building with a line that misses inputs or has no space for its output has its name in orange.

## Recipes page
- **OVW-020** One row per line: its name with the product's icon, up to four ingredients as "<product>: <amount> L"
  and its status; a hub lists only lines that run or whose product has more than 0.5 L in stock, else "No
  productions with stock". An empty row separates the buildings.
- **OVW-021** The status reads "Active" in green, "Active (!)" in orange when inputs are missing, "Full" in orange
  when the output has no space, "Inactive" in red; " [S]" is added on the Logistics page when the line has an active
  schedule.

## Finances page
- **OVW-025** Each building shows its stock value (its outputs' liters times their price per liter), its running
  costs per month in red with " / month" (daily upkeep times the days per month, plus the running costs of every
  line that is on: its costs per active hour, or per minute times 60, or per month divided by 24, times 24; like
  the cycles in OVW-031 these are the game's rates for one day per month, so a month costs the same whatever the
  days per month) and the net (value minus costs) in green, or red when below zero.

## Logistics page
- **OVW-030** One row per line: name, "<stored> / <capacity> L" of its product, supply, output, destination and
  status. A line without a product shows "-" for the stock. With "Hide inactive" (C) on, lines that are off are left
  out, a building whose lines are all hidden is left out, and a building without lines reads "No active
  productions". "Hide inactive" is saved in the player's own settings (see FARM-040).
- **OVW-031** Supply: "-" for a line that is not running; else the hours until its first input runs out at the use
  of all running lines of the building per in-game hour (a line's cycles per hour, or per minute times 60, or per
  month divided by 24, are the game's rates for one day per month, so they are divided by the days per month):
  "N/A" when it uses nothing, "<h> h" (one decimal) under 24 hours (red under
  12, else orange), "<d> d" under 30 days, else "<m> mo" counted in months of the game's days per month.
- **OVW-032** Output: "Storing" for a product set to Storing (or Production Storage Control's own Storing, or any
  product of a building without pickup lanes that is kept), "Spawning" in orange for a kept product that comes out
  as pallets, "Distributing" in blue, "Selling" in green.
- **OVW-033** Enter changes the selected line's output in the order Storing, Spawning, Distributing, Selling and
  back to Storing; a building without pickup lanes goes from Storing straight to Distributing. The game's output
  mode is changed through the game's event when it differs, and the Storing choice is set when the result is the
  game's Keep mode at a building with pickup lanes. A line without a product says "This production has no output."
- **OVW-034** Destination: for a distributed product the first other building of the farm with an active line that
  uses it, else "Not set" in orange; for other products "Full" in red above 90 % of the capacity, else "-".
- **OVW-035** Backspace switches the selected line on or off (Recipes and Logistics pages) through the game's event.
- **OVW-036** X opens the schedule window for the selected line (see SCHED-020).

## Settings page
- **OVW-040** Enter on the Productions page opens the Settings page for the selected building: "Your farm (saved
  with the savegame, for all players of the farm)" with the farm settings, "This production: <name> (saved with the
  savegame)" with "Pallets it spawns" (only for a building with pickup lanes), "This hub: <name> (saved with the
  savegame)" with "Capacity per product" (only for a hub), and "Only for you" with "Hide sites without active
  productions". Each row shows its value and what it does.
- **OVW-041** Values read "On" in green or "Off" dimmed, thresholds "<n> %", the pallet setting "Game / mod pallets"
  or "Own pallets <size> L", the capacity "<capacity> L". Enter moves the selected setting to its next value (choices
  go round, switches flip) and applies it through its own change (FARM-030, PAL-040, OPT-010); the personal setting
  is saved at once.
- **OVW-042** Backspace goes back to the Productions page, onto the building the settings were opened for.

## Auto spawn on the Logistics page
- **OVW-050** On the Logistics page each line of a hub with a product has a tick box (AUTO column) that the mouse
  ticks and unticks (see AUTO-020), and the page strip has the AUTO SPAWN button with a power icon (on / off) that
  switches the farm's AUTO SPAWN (see AUTO-002). Neither shows on other pages.

## Keys and buttons
- **OVW-060** The keys per page: Productions X inputs / outputs, C recipes, Q finances, E logistics, Enter settings,
  Backspace spawn goods; Recipes C back, Q finances, E logistics, Backspace on / off; Finances Q back, E logistics,
  Backspace spawn goods; Logistics X schedule, C hide inactive, Q spawn goods, E back, Enter change output,
  Backspace on / off; Settings Enter change, Backspace back; Space exports a CSV on every page but Settings; Esc
  closes. A key only works while its button shows; Enter never closes the window.
- **OVW-061** The buttons read what they do next: "Show outputs" / "Show inputs", "Show recipes" / "Show fill types",
  "Show finances" / "Hide finances", "Show logistics" / "Hide logistics", "Hide inactive" / "Show inactive",
  "Activate" / "Deactivate" for the selected line.
- **OVW-062** Spawn goods is offered for a selected building of the player's farm with pickup lanes and a storage;
  it opens the Spawn goods window with the selected line's product chosen (see DLG-002).
- **OVW-063** Changing an output, switching a line, changing a farm, pallet or capacity setting, ticking, switching
  AUTO SPAWN and opening a schedule need the right to manage productions; without it the window says "You are not
  allowed to manage productions on this farm." and changes nothing.
- **OVW-064** After every change the window reads everything again and keeps the selection on the same building,
  line or setting where it still exists.

## CSV export
- **OVW-070** Space writes `modSettings/PalletDepot/productions_Y<year>_P<period>_D<day>.csv` (two digits each) in
  UTF-8 with a byte order mark: a header row (Production, Lines running, Type, Fill type, Amount (L), Capacity (L),
  Fill %, Stock value, Costs per month, Net, the money columns with the currency symbol), one row per input and
  output (hubs: only stocked ones) and one Finances row per building; every field quoted, quotes doubled. The window
  says "Exported to:" and the file name.
- **OVW-071** Without any building it says "No production data to export.", and "Export failed." when the file
  cannot be written.

## Look
- **OVW-080** The window's layout, columns and colors look right at the game's resolutions. [manual]
