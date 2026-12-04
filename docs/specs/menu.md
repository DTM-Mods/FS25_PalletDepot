# Game's production menu (MENU)
A hub stores up to 201 products, so the game's own production menu (Esc, Productions) would list mostly empty
rows for it. While a hub is selected there, the menu sees shortened lists. Other production points are not
changed.

## Shortened lists
- **MENU-001** While a hub is selected in the game's production menu, the menu's list functions see only the
  products with more than 0.5 L in stock in the hub's input and output lists; afterwards the hub's own tables are
  back.
- **MENU-002** The products list (production lines) of a hub shows the lines whose product a factory of the hub's
  farm makes (a production point of that farm that is neither a hub nor a pure storage where every line puts out
  what it takes in) or that the hub has in stock. When that would leave no line, every line is shown.
- **MENU-003** Production points that are not hubs, or that miss one of the tables the menu reads, are shown as the
  game shows them.
- **MENU-004** The shortened lists are made again when a hub is selected after another building (another hub, or a
  building that is not a hub, even when the same hub is selected again after it), when the button is used, when
  the menu opens and when a list reloads and the last copy is more than 1 second old; a list reload keeps the same
  products list so the selected row does not move.
- **MENU-005** A list function the menu calls from inside another one is not shortened twice. If a list function
  stops with an error, the hub gets its own tables back on the next frame and the log says so once.

## Button
- **MENU-010** While a hub is selected, the menu's button bar has an extra button on C (`MENU_EXTRA_2`): "Show all
  materials" while the lists are shortened, "Hide empty materials" while they are not; it switches between the two
  and reloads both lists, keeping the details list's scroll position.
