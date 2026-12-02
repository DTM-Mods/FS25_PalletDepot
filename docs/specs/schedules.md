# Production schedules (SCHED)
A schedule picks the months a production line runs. The server switches scheduled lines on and off; schedules are
saved with the savegame and shared with every player (`scripts/PalletDepotSchedules.lua`; the window is
`scripts/PalletDepotScheduleDialog.lua`, `gui/PalletDepotSchedule.xml`).

## Schedules
- **SCHED-001** A schedule belongs to one line of one production point: an on/off switch and a set of months
  (periods 1 to 12). It is active when it is on and has at least one month; a schedule without months does
  nothing. Saving a schedule that is off and has no months removes it.
- **SCHED-002** The server switches a line with an active schedule on in its months and off in the others, for
  everyone, only when it is not already so: when the month changes, when the mission starts and right after the
  schedule is changed. Clients switch nothing.
- **SCHED-003** A line without an active schedule may run in any month; with one, only in its months (the
  auto-management asks this, see FARM-012).
- **SCHED-004** The Logistics page shows a schedule as its month ranges with short month names, e.g. "Mar-Jun,
  Sep" (the game's own month names when it has them, else the mod's March to February cut to three letters),
  "Paused" when it is off and "-" without months.

## Changes, multiplayer and savegame
- **SCHED-010** A change shows at once: the server stores it, applies it and sends it to every player; a client
  stores it and sends it to the server, which applies it only when that player may manage the productions of the
  building's farm, then sends it to every player.
- **SCHED-011** A schedule travels as the production point, the line id (string), the switch (flag) and the months
  as a 12-bit mask (bit 0 = period 1).
- **SCHED-012** A joining player gets all schedules of a production point with its join data: a count (UInt16),
  then line id, switch and month mask per schedule.
- **SCHED-013** The server saves the schedules in `palletDepotSchedules.xml` (`schedule(i)#placeable` = the
  building's unique id, `#production` = the line id, `#enabled`, `#months` = the mask) and reads them back when the
  mission starts, for lines that still exist (a missing switch counts as on, missing months as none); the log says
  how many were loaded.
- **SCHED-014** A production point that is removed forgets its schedules; leaving the game forgets them all.

## Schedule window
- **SCHED-020** The window (X on the Logistics page) lists the twelve months with the line's name as its title and
  the building as its subtitle; it opens on the current month, with the line's schedule (or every month off and the
  schedule on).
- **SCHED-021** Enter switches the selected month, X switches all months on (all off when all are on), C switches
  the schedule between paused and active, Space saves (see SCHED-010), closes and refreshes the productions window,
  Esc closes without saving.
- **SCHED-022** Each month shows "Runs" in green or "Off" dimmed, a switch whose knob sits right and turns green
  when on, and "now" at the current month. The state reads "Active" in green with months, "No months selected"
  without, "Paused" when off; the buttons read "All months on" / "All months off" and "Pause schedule" /
  "Activate schedule" to match.
- **SCHED-023** The window's layout looks right over the productions window. [manual]
