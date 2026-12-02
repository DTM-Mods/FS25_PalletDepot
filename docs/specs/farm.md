# Farm settings, auto-management and alerts (FARM)
Each farm has settings for all its productions: auto-management, three alerts, their thresholds and the AUTO SPAWN
switch. They are saved with the savegame and shared with every player. Each player also has personal settings
kept on their own computer (`scripts/PalletDepotAutoManager.lua`).

## Settings
- **FARM-001** A farm without saved settings has auto-management and all alerts off, a low threshold of 20 %, a
  high threshold of 80 % and AUTO SPAWN off. The low threshold can be 10, 15, 20, 25 or 30 %, the high one 70, 75,
  80, 85 or 90 %.

## Auto-management (server)
- **FARM-010** Every 30 seconds the server checks every line of every production point whose farm has
  auto-management or the low or high alert on. Hubs are never checked: their lines are storage.
- **FARM-011** With auto-management on, a line that is on but stuck (missing inputs, or no space for its output) is
  switched off for everyone and remembered as paused by the auto-management.
- **FARM-012** A line the auto-management paused is switched on again once every input has at least the amount one
  cycle takes, no output is at or above the high threshold and its schedule allows this month (see SCHED-003).
  A paused line that a player switched on again is no longer the auto-management's.
- **FARM-013** With "Alert: paused / restarted" on, pausing a line sends "<line> at <building> paused: out of
  inputs." or "<line> at <building> paused: output storage full.", restarting it "<line> at <building>
  restarted.".
- **FARM-014** With "Alert: low inputs" on, a line that is on with an input below the low threshold (share of its
  storage capacity) sends "<line> at <building>: running low on <products>."; with "Alert: output nearly full" on,
  an output at or above the high threshold sends "<line> at <building>: <products> nearly full.". Each of these
  repeats for a line at most every 10 minutes of game time.

## Alerts
- **FARM-020** Alerts go from the server to every player and are shown only to players of the building's farm:
  restarted as a positive notification, low inputs and nearly full outputs as critical, paused as info. The line
  is named by its name (else its id) and the products by their titles.
- **FARM-021** An alert travels as the production point, the line id (string), the kind (UInt8), the number of
  products (UInt8, at most 255) and their fill types (the game's fill type bits).

## Changes, multiplayer and savegame
- **FARM-030** A change of the farm settings shows at once: the server applies it and sends it to every player; a
  client sends it to the server, which applies it only when that player may manage that farm's productions, then
  sends it to every player.
- **FARM-031** The settings travel as the farm id (UInt8), auto-management, the three alerts (flags), the low and
  high threshold (UInt8 each) and AUTO SPAWN (flag), in this order.
- **FARM-032** A joining player gets every farm's settings.
- **FARM-033** The server saves the settings in `palletDepotAutoManager.xml` (`farm(i)#id`, a flag per setting,
  `#lowThreshold`, `#highThreshold`) together with the lines the auto-management paused (`paused(i)#placeable` =
  the building's unique id, `#production` = the line id), and reads them back when the mission starts; a missing
  value takes its default.
- **FARM-034** A production point that is removed forgets its paused lines and alert times.

## Personal settings
- **FARM-040** "Hide sites without active productions" and the Logistics page's "Hide inactive" are this player's
  own, off by default, saved in `modSettings/PalletDepot/settings.xml` (`#hideInactiveSites`,
  `#hideInactiveLines`) and read when a game with a client loads the map.

## ModMux
- **FARM-050** With ModMux installed, its LIVE tab gets the six farm settings (auto-management, the three alerts,
  low and high threshold, ids `logisticsHub.farm.<setting>`, thresholds as choices shown as "<n> %") and
  "Hide sites without active productions" (`logisticsHub.personal.hideInactiveSites`), with this mod's texts;
  ModMux does not remember them itself. Without ModMux nothing is registered.
- **FARM-051** A farm setting changed on ModMux's LIVE tab goes through the same change as on the Settings tab
  (FARM-030), only for a player who may manage the farm's productions; others get "You are not allowed to manage
  productions on this farm." and nothing changes. The personal setting changes and is saved at once.
