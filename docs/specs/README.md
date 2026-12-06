# Specs

What Logistics Hub (`FS25_PalletDepot`) must do, as numbered requirements. The offline tests in `tests/` name the IDs
they check (`python tests/run_tests.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**HUB-012**~~ Retired in 1.7.0.0, replaced by HUB-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [package.md](package.md) | modDesc, the scripts and their load order, key binding, texts, the zip and the old zip name, the windows' styles and the files the models and scripts name | `PKG-` |
| [hubs.md](hubs.md) | The two Logistics Hub buildings: shop data, product lines, storage, triggers, pickup lanes, doors, AutoDrive route | `HUB-` |
| [products.md](products.md) | Which buildings count as hubs, line names, products of mods that are not loaded | `PROD-` |
| [racks.md](racks.md) | The rack pallets inside the hall that grow with the stock | `RACK-` |
| [report.md](report.md) | The daily stock report at 06:00 | `RPT-` |
| [menu.md](menu.md) | Hide empty materials in the game's production menu | `MENU-` |
| [pallets.md](pallets.md) | The own pallets (1,000 / 2,500 / 5,000 L) and the per-production pallet setting | `PAL-` |
| [mass.md](mass.md) | The 400 kg weight cap and the pallet capacity: spawn, save, load, multiplayer | `MASS-` |
| [stack.md](stack.md) | Whole goods layers, the built-in stacking collision, Universal Autoload sizes | `STACK-` |
| [cargo.md](cargo.md) | The product's own goods drawn on the own pallets | `CARGO-` |
| [storing.md](storing.md) | The Storing output: products stay in stock | `STORE-` |
| [spawn.md](spawn.md) | Spawn goods on the server: checks, pallets, liters taken, result messages, events | `SPAWN-` |
| [spawndialog.md](spawndialog.md) | The Spawn goods window | `DLG-` |
| [autospawn.md](autospawn.md) | Auto spawn: ticked hub products come out as full 5,000 L pallets | `AUTO-` |
| [collect.md](collect.md) | Collect lost pallets: the control panel in the hall, which pallets, the result | `COLLECT-` |
| [farm.md](farm.md) | Farm settings: auto-management, alerts, sync, savegame; personal settings; ModMux LIVE tab | `FARM-` |
| [schedules.md](schedules.md) | Production schedules (months a line runs) and their window | `SCHED-` |
| [options.md](options.md) | The capacity option per hub | `OPT-` |
| [overview.md](overview.md) | The productions window (Right Shift + P) | `OVW-` |
| [compat.md](compat.md) | Price Ticker and Production Storage Control | `COMPAT-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, liter; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
