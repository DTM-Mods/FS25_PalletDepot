"""Test harness for the offline tests in tests/test_*.py.

Game() is a fresh Lua 5.1 runtime (lupa) with the engine stand-ins of tests/env.lua, the English modDesc texts and
the GUI files' element ids, and then the mod's 21 scripts loaded in modDesc order. Tests drive the real scripts
through it and check the results; every check message starts with the requirement IDs it checks
(docs/specs/*.md).
"""
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_rt        # real Lua 5.1, like the game
except ImportError:                     # older lupa: whatever Lua it brings
    import lupa as lupa_rt

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
MOD = "FS25_PalletDepot"
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class CheckFailed(AssertionError):
    pass


def check(condition, message):
    if not condition:
        raise CheckFailed(message)


def eq(actual, expected, message):
    if actual != expected:
        raise CheckFailed("%s: expected %r, got %r" % (message, expected, actual))


def close(actual, expected, message, tolerance=1e-6):
    if actual is None or abs(actual - expected) > tolerance:
        raise CheckFailed("%s: expected %r, got %r" % (message, expected, actual))


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def moddesc():
    return ET.parse(ROOT / "modDesc.xml").getroot()


def script_order():
    return [e.get("filename") for e in moddesc().findall("extraSourceFiles/sourceFile")]


def english_texts():
    return {t.get("name"): t.findtext("en") for t in moddesc().findall("l10n/text")}


def gui_spec(rel):
    """ids of a GUI file, per list (SmoothList id) the names of its row template's elements, and every element's
    size and position (px / 1000) by id or name"""
    root = ET.parse(ROOT / rel).getroot()
    ids = [e.get("id") for e in root.iter() if e.get("id")]
    lists = {}
    for lst in root.iter("SmoothList"):
        lists[lst.get("id")] = [e.get("name") for e in lst.iter() if e.get("name") and e.tag != "ListItem"]
    geometry = {}
    for e in root.iter():
        key = e.get("id") or e.get("name")
        if key is None:
            continue
        def px(attr):
            value = e.get(attr)
            return [float(v.replace("px", "")) / 1000 for v in value.split()] if value else None
        geometry[key] = {"size": px("size"), "position": px("position")}
    return ids, lists, geometry


GUI_FILES = ["gui/PalletDepotOverview.xml", "gui/PalletDepotSpawn.xml", "gui/PalletDepotSchedule.xml"]
_cache = {}


def _sources():
    if not _cache:
        _cache["env"] = read("tests/env.lua")
        _cache["scripts"] = [(rel, read(rel)) for rel in script_order()]
        _cache["texts"] = english_texts()
        _cache["gui"] = {rel: gui_spec(rel) for rel in GUI_FILES}
    return _cache


SCRIPT_OVERRIDE = {}    # rel -> source (mutation runs)


class Game:
    """A fresh game: env.lua, then `pre` (Lua run before the scripts), then the mod's scripts."""

    def __init__(self, pre=None, load_scripts=True):
        src = _sources()
        self.lua = lupa_rt.LuaRuntime(unpack_returned_tuples=True)
        self._load = self.lua.eval(
            "function(src, name) local f, err = (loadstring or load)(src, '@' .. name)"
            " if not f then error(err, 0) end return f() end")
        self._load(src["env"], "tests/env.lua")
        g = self.lua.globals()
        g.TEXTS = self.table(src["texts"])
        gui = self.lua.table()
        for rel, (ids, lists, geometry) in src["gui"].items():
            spec = self.lua.table()
            spec.ids = self.table(ids)
            spec.lists = self.lua.table()
            for list_id, names in lists.items():
                spec.lists[list_id] = self.table(names)
            spec.geometry = self.table({k: {kk: vv for kk, vv in v.items() if vv is not None} for k, v in geometry.items()})
            gui[rel] = spec
        g.GUI_SPEC = gui
        if pre:
            self.run(pre)
        if load_scripts:
            for rel, code in src["scripts"]:
                self._load(SCRIPT_OVERRIDE.get(rel, code), rel)

    @property
    def g(self):
        return self.lua.globals()

    def run(self, code):
        """runs a Lua chunk and returns what it returns"""
        return self._load(code, "test")

    def table(self, value):
        if isinstance(value, dict):
            t = self.lua.table()
            for k, v in value.items():
                t[k] = self.table(v)
            return t
        if isinstance(value, (list, tuple)):
            t = self.lua.table()
            for i, v in enumerate(value, 1):
                t[i] = self.table(v)
            return t
        return value

    def list(self, lua_table):
        """a Lua array as a Python list"""
        if lua_table is None:
            return []
        out = []
        i = 1
        while lua_table[i] is not None:
            out.append(lua_table[i])
            i += 1
        return out

    def dict(self, lua_table):
        return {} if lua_table is None else {k: lua_table[k] for k in lua_table.keys()}

    def notifications(self):
        return [(n.kind, n.text) for n in self.list(self.g.NOTIFICATIONS)]

    def log(self):
        return self.list(self.g.LOG)


def xml_values(text, root_key=None):
    """flattens an XML document to the keys the game's XML functions use: 'a.b(0).c#attr' -> value; every element
    also appears under its own key (value True)"""
    root = ET.fromstring(text)
    values = {}

    def walk(elem, key):
        values[key] = True
        for name, value in elem.attrib.items():
            values[key + "#" + name] = value
        counts = {}
        for child in elem:
            i = counts.get(child.tag, 0)
            counts[child.tag] = i + 1
            walk(child, "%s.%s(%d)" % (key, child.tag, i))

    walk(root, root_key or root.tag)
    return values


def strip_lua_comments(code):
    """Lua source without -- comments (strings kept), for scanning string literals"""
    return re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", code, flags=re.S)
