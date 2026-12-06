# Package (PKG)
What the mod is made of: its modDesc, the scripts and the order they load in, the key binding, the texts and the
the zip it is released as. Everything here can be read from the files in the repository.

## modDesc
- **PKG-001** modDesc.xml (descVersion 116) names the mod "Logistics Hub" in English and "Logistikzentrum" in
  German, by "DTM Mods, Fennell, PropaineX", with the icon `icon_palletDepot.dds`, and declares multiplayer
  support.
- ~~**PKG-002**~~ Retired in 1.6.2.0, replaced by PKG-005 (PalletDepotCollect added, 22 scripts).
- ~~**PKG-003**~~ Retired in 1.6.2.0, replaced by PKG-006 (22 scripts).
- **PKG-005** The mod loads 22 scripts, in this order: PalletDepot, PalletDepotLineNames,
  PalletDepotOptionalProducts, PalletDepotStock, PalletDepotReport, PalletDepotHideEmpty, PalletDepotPriceTicker,
  PalletDepotSchedules, PalletDepotScheduleDialog, PalletDepotAutoManager, PalletDepotPallets, PalletDepotStoring,
  PalletDepotPalletMass, PalletDepotStack, PalletDepotGoodsLook, PalletDepotSpawnSizes, PalletDepotOptions,
  PalletDepotSpawn, PalletDepotAutoSpawn, PalletDepotCollect, PalletDepotSpawnDialog, PalletDepotOverview (each
  `scripts/<name>.lua`). Every listed file exists and every Lua file in `scripts/` is listed.
- **PKG-006** All 22 scripts load in that order in Lua 5.1 with only the game's globals present, and each defines
  its global table of the same name.
- **PKG-004** The shop lists five items: `placeables/depot_food.xml`, `placeables/depot_goods.xml`,
  `vehicles/depotPallet1000.xml`, `vehicles/depotPallet2500.xml` and `vehicles/depotPallet5000.xml`.

## Key binding
- **PKG-010** The mod adds the action `PALLET_DEPOT_OVERVIEW` (category SYSTEM), bound by default to Right Shift + P
  on keyboard and mouse (`KEY_rshift KEY_p`), with no controller binding; its English name is "Logistics Hub:
  productions".

## Texts
- **PKG-020** Every text in modDesc's l10n has an English and a German value, and no text name is defined twice.
- **PKG-021** Every `$l10n_` text the placeables, the pallets and the GUI files use, and every `pdo_` or `depot_`
  text the scripts ask for, is defined in modDesc; the only other texts used are the game's own: its fill type
  titles (`fillType_...`), `typeDesc_pallet`, `configuration_valueDefault`, `unit_literShort`, `action_openGate`
  and `action_closeGate`.
- **PKG-022** The numbers in the English description match the shop data: both hubs cost $50,000 with no upkeep,
  the own pallets cost $600 / $1,000 / $1,500 and hold 1,000 / 2,500 / 5,000 l, each hub stores up to
  1,000,000 L per product, and Right Shift + P opens the productions window.

## Release
- **PKG-030** CI builds and releases the mod as one zip, `FS25_LogisticsHub` (until 1.7.0.0 also as
  `FS25_PalletDepot`, the old name).
- **PKG-031** The mod stays within GIANTS' ModHub limits: every script is at most 0.5 MB.
- **PKG-032** A savegame made with the old zip name keeps its hubs and own pallets: a saved file
  `$moddir$FS25_PalletDepot/<path>` (either case, `/` or `\` after the name) is read as
  `$moddir$<this mod's name>/<path>`, so the game finds the store item and loads it with its saved data, and the next
  save writes the new name. Other paths, and names that only start with the old name, are passed on unchanged.
- **PKG-033** Nothing is changed while the mod itself carries the old name, or while a mod of the old name is loaded
  next to it.

## Windows and files
- **PKG-040** The three windows' GUI files (`gui/PalletDepotOverview.xml`, `gui/PalletDepotSpawn.xml`,
  `gui/PalletDepotSchedule.xml`) use, besides the game's own styles, only the mod's styles (`pd...`) defined in
  `gui/PalletDepotOverviewProfiles.xml`, where every `pd...` style a style extends is defined too; every `onClick`
  of a window names a function of its script (PalletDepotOverview, PalletDepotSpawnDialog,
  PalletDepotScheduleDialog).
- **PKG-041** Every file inside the mod that the models and the scripts name exists: the textures and shaders of the
  `.i3d` files (paths relative to the model), and the GUI files, window icons (`textures/ui_*.dds`,
  `icon_palletDepot_clear.dds`), own pallet files and material carriers the scripts load.
