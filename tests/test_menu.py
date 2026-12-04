"""docs/specs/menu.md: shortened lists for a hub in the game's production menu."""
from harness import Game, eq, test

SETUP = """
    addFillType(5, "CHEESE", "Cheese", "/data/cheese.xml")
    addFillType(6, "FLOUR", "Flour", "/data/flour.xml")
    addFillType(7, "SUGAR", "Sugar", "/data/sugar.xml")
    addFillType(8, "EGG", "Eggs", "/data/egg.xml")
    hub = newProductionPoint({hub = true, products = {{fillType = 5}, {fillType = 6}, {fillType = 7}, {fillType = 8}},
        levels = {[5] = 100, [6] = 0, [7] = 0.4, [8] = 0}})
    -- a factory of the farm that makes flour from eggs
    factory = newProductionPoint({products = {{fillType = 6, inputs = {{type = 8, amount = 1}}, outputs = {{type = 6, amount = 1}}}}})
    -- a pure storage of the farm that puts out sugar: not a factory
    storage = newProductionPoint({products = {{fillType = 7}}})
    -- another farm's factory making eggs
    theirs = newProductionPoint({farm = 2, products = {{fillType = 8, inputs = {{type = 5, amount = 1}}, outputs = {{type = 8, amount = 1}}}}})
    function newFrame(pp)
        local frame = {selectedProductionPoint = pp, menuButtonInfo = {}, dirty = 0, selections = 0}
        frame.productsList = {reloads = 0, getSelectedPath = function() return 1, 2 end}
        function frame.productsList:reloadData() self.reloads = self.reloads + 1 end
        frame.detailsList = {viewOffset = 42, reloads = 0}
        function frame.detailsList:reloadData() self.reloads = self.reloads + 1 self.viewOffset = 0 end
        function frame.detailsList:updateView() self.updated = true end
        function frame:setMenuButtonInfoDirty() self.dirty = self.dirty + 1 end
        function frame:onListSelectionChanged(list, section, index)
            self.selections = self.selections + 1
            self.selectedIndex = index
            InGameMenuProductionFrame.onListSelectionChanged(self, list, section, index)
        end
        frame.updateMenuButtons = InGameMenuProductionFrame.updateMenuButtons
        return frame
    end
    function names(list)
        local out = {}
        for _, v in ipairs(list or {}) do out[#out + 1] = type(v) == "table" and v.id or tostring(v) end
        return table.concat(out, " ")
    end
    function keys(set)
        local out = {}
        for k in pairs(set or {}) do out[#out + 1] = k end
        table.sort(out)
        return table.concat(out, " ")
    end
"""


def game():
    g = Game()
    g.run(SETUP)
    return g


@test
def stocked_only_while_selected():
    g = game()
    r = g.run("""
        local frame = newFrame(hub)
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        local s = MENU_SEEN.getNumberOfItemsInSection
        return names(s.inputs), names(s.outputs), keys(s.inputIds), keys(s.outputIds),
            names(hub.inputFillTypeIdsArray), names(hub.outputFillTypeIdsArray), #hub.productions
    """)
    eq(r[:4], ("5", "5", "5", "5"), "MENU-001 the menu sees only products with more than 0.5 L (0.4 L sugar is out)")
    eq(r[4:], ("5 6 7 8", "5 6 7 8", 4), "MENU-001 the hub's own tables are back afterwards")


@test
def lookup_through_the_menus_selection():
    g = game()
    r = g.run("""
        local frame = newFrame(nil)
        frame.lookupPoint = hub
        InGameMenuProductionFrame.populateCellForItemInSection(frame, {}, 2, 1)
        return names(MENU_SEEN.populateCellForItemInSection.outputs)
    """)
    eq(r, "5", "MENU-001 a hub found through the menu's own selection is shortened too")


@test
def products_list():
    g = game()
    r = g.run("""
        local frame = newFrame(hub)
        InGameMenuProductionFrame.updateProductionLists(frame)
        local shown = names(MENU_SEEN.updateProductionLists.productions)
        -- nothing in stock and no factory: every line
        local bare = newProductionPoint({hub = true, farm = 3, products = {{fillType = 5}, {fillType = 6}}, levels = {[5] = 0, [6] = 0}})
        InGameMenuProductionFrame.updateProductionLists(newFrame(bare))
        return shown, names(MENU_SEEN.updateProductionLists.productions)
    """)
    eq(r[0], "cheese flour", "MENU-002 lines in stock (cheese) or made by a factory of the farm (flour); not sugar "
       "(only a pure storage puts it out) nor eggs (another farm's factory)")
    eq(r[1], "cheese flour", "MENU-002 never an empty products list")


@test
def other_production_points_untouched():
    g = game()
    r = g.run("""
        InGameMenuProductionFrame.getNumberOfItemsInSection(newFrame(storage), {}, 2)
        local other = names(MENU_SEEN.getNumberOfItemsInSection.outputs)
        hub.inputFillTypeIdsArray, saved = nil, hub.inputFillTypeIdsArray
        InGameMenuProductionFrame.getNumberOfItemsInSection(newFrame(hub), {}, 2)
        InGameMenuProductionFrame.getNumberOfItemsInSection(newFrame(hub), {}, 2)
        local missing = names(MENU_SEEN.getNumberOfItemsInSection.outputs)
        return other, missing, logCount("production point has no 'inputFillTypeIdsArray' table")
    """)
    eq(r[0], "7", "MENU-003 a production point that is not a hub is shown as the game shows it")
    eq(r[1:], ("5 6 7 8", 1), "MENU-003 a hub without one of the tables is not shortened (logged once)")


@test
def when_the_lists_are_made_again():
    g = game()
    r = g.run("""
        local frame = newFrame(hub)
        g_time = 10000
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        hub.storage.fillLevels[8] = 50
        hub.storage.fillLevels[5] = 0
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        local kept = names(MENU_SEEN.getNumberOfItemsInSection.outputs)
        g_time = 10500
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 1)      -- a reload, copy 0.5 s old
        local young = names(MENU_SEEN.getNumberOfItemsInSection.outputs)
        g_time = 11001
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 1)      -- a reload, copy 1.001 s old
        local reloaded = names(MENU_SEEN.getNumberOfItemsInSection.outputs)
        local productsOnReload = names(MENU_SEEN.getNumberOfItemsInSection.productions)
        InGameMenuProductionFrame.getNumberOfItemsInSection(newFrame(storage), {}, 2)
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)       -- a building that is no hub between
        local notHub = names(MENU_SEEN.getNumberOfItemsInSection.productions)
        local other = newProductionPoint({hub = true, farm = 3, products = {{fillType = 5}}, levels = {[5] = 9}})
        InGameMenuProductionFrame.getNumberOfItemsInSection(newFrame(other), {}, 2)
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)       -- another hub between: made again
        local reselected = names(MENU_SEEN.getNumberOfItemsInSection.productions)
        hub.storage.fillLevels[5] = 100
        InGameMenuProductionFrame.onFrameOpen(frame)
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        return kept, young, reloaded, productsOnReload, reselected, names(MENU_SEEN.getNumberOfItemsInSection.outputs), MENU_OPENED, notHub
    """)
    eq(r[0], "5", "MENU-004 the copy is kept while the same hub stays selected")
    eq(r[1], "5", "MENU-004 a reload of a copy younger than 1 second keeps it")
    eq(r[2], "8", "MENU-004 a reload of an older copy reads the stock again")
    eq(r[3], "cheese flour", "MENU-004 a reload keeps the same products list")
    eq(r[4], "flour egg", "MENU-004 selecting another hub and back makes the lists again")
    eq(r[5:7], ("5 8", 1), "MENU-004 opening the menu reads everything again (the game's onFrameOpen still runs)")
    eq(r[7], "flour egg", "MENU-004 a building that is no hub in between counts: back on the same hub, the lists are made again")


@test
def nested_calls_and_errors():
    g = game()
    r = g.run("""
        local frame = newFrame(hub)
        frame.inner = true
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        local nested = names(MENU_SEEN.getNumberOfSections.outputs)
        frame.inner = nil
        local after = names(hub.outputFillTypeIdsArray)
        MENU_FAIL = "getTitleForSectionHeader"
        local ok = pcall(InGameMenuProductionFrame.getTitleForSectionHeader, frame, {}, 1)
        MENU_FAIL = nil
        local during = names(hub.outputFillTypeIdsArray)
        PalletDepotHideEmpty:update(16)
        PalletDepotHideEmpty:update(16)
        local restored = names(hub.outputFillTypeIdsArray)
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        return nested, after, ok, during, restored, logCount("a production menu function stopped with an error"),
            names(MENU_SEEN.getNumberOfItemsInSection.outputs)
    """)
    eq(r[0], "5", "MENU-005 a nested call sees the shortened lists")
    eq(r[1], "5 6 7 8", "MENU-005 after a nested call the hub has its own tables")
    eq(r[2:5], (False, "5", "5 6 7 8"), "MENU-005 after an error the next frame puts the tables back")
    eq(r[5], 1, "MENU-005 the log says so once")
    eq(r[6], "5", "MENU-005 the lists work again afterwards")


@test
def button():
    g = game()
    r = g.run("""
        local frame = newFrame(hub)
        frame:updateMenuButtons()
        local b = frame.menuButtonInfo[1]
        local text1, action, dirty = b.text, b.inputAction, frame.dirty
        b.callback()
        local shown = names(MENU_SEEN.onListSelectionChanged.outputs)
        local text2 = frame.menuButtonInfo[1].text
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        local all = names(MENU_SEEN.getNumberOfItemsInSection.outputs)
        local reloads, details, offset, selections = frame.productsList.reloads, frame.detailsList.reloads, frame.detailsList.viewOffset, frame.selections
        frame.menuButtonInfo[1].callback()
        InGameMenuProductionFrame.getNumberOfItemsInSection(frame, {}, 2)
        local again = names(MENU_SEEN.getNumberOfItemsInSection.outputs)
        local other = newFrame(storage)
        other:updateMenuButtons()
        return text1, action, dirty, text2, all, reloads, details, offset, selections, shown, again, #other.menuButtonInfo
    """)
    eq(r[0:3], ("Show all materials", "MENU_EXTRA_2", 1), "MENU-010 the button on C while the lists are shortened")
    eq(r[3], "Hide empty materials", "MENU-010 its text after switching")
    eq(r[4], "5 6 7 8", "MENU-010 switched off, the menu sees every product")
    eq(r[5:9], (1, 1, 42, 1), "MENU-010 both lists reload, the details list keeps its scroll position")
    eq(r[9], "5 6 7 8", "MENU-010 the selection handler runs with the new setting")
    eq(r[10], "5", "MENU-010 switched on again, the lists are shortened")
    eq(r[11], 0, "MENU-010 no button for a production point that is not a hub")
