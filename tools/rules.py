"""Safety rules for packs (the same as in the app, GalleryRules in Gallery.cs).
Only shortcuts, short texts, safe built-in actions and subfolders."""
import re

ALLOWED = {"keys", "text", "builtin", "folder", "ring"}
# Allowed built-in actions. A new Ombelle action is added here by hand, once it's considered safe.
# Left out: recycle.empty, lock, sleep, restart, shutdown, screen.off, game.kill, files.send, window.close.
BUILTINS = set("""
volume.up volume.down volume.mute mic.toggle audio.output media.playpause media.next media.prev
window.nextmonitor window.maximize window.minimize window.topmost window.transparent window.center window.left window.right window.layouts window.focus
desktop.show taskview vdesk.new vdesk.next vdesk.prev capture.zone capture.record capture.full ocr color.pick magnifier nightlight
emoji clipboard clipboard.wheel osk theme.toggle quicksettings notifications explorer search settings taskmgr
text.upper text.lower text.title text.plain text.date text.search text.translate password
convert.any convert.size convert.mp3 convert.mp4
files.copy files.cut files.paste files.exif files.folder files.half files.ico files.jpg files.png files.newtxt files.path files.pdf files.rename files.resize files.rotate files.unzip files.zip
game.bar game.fps game.clip game.record game.shot game.stats game.dnd game.perf game.voice.down game.voice.up game.vol.down game.vol.up
tools.calc tools.note tools.notes tools.timer
""".split())
PROC = re.compile(r"[\w. \-]{1,60}", re.UNICODE)
GLYPH = re.compile(r"[0-9A-Fa-f]{4,5}")
COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
KEY = re.compile(r"[a-z][a-z0-9]{0,24}|[0-9]")
# Invisible or text-direction characters: they can disguise a name, or submit a typed line.
HIDDEN = re.compile("[\\x00-\\x1f\\x7f-\\x9f\\u061c\\u200e\\u200f\\u2028-\\u202e\\u2066-\\u2069]")
PACK_KEYS = {"name", "processes", "items", "mergeWithDefault", "color", "app"}
ITEM_KEYS = {"label", "icon", "action", "value", "items", "ring", "color"}


DROP_PACK = {"exe", "backImage", "galleryId", "galleryVersion", "art"}
DROP_ITEM = {"image", "iconFile", "loop", "speed"}


def keys_ok(value):
    """Safe shortcuts (same rule as GalleryRules.KeysOk). A cell can chain several of them: without these limits,
    a sequence could open the Start menu, type a program's name and press Enter."""
    if len(value) > 60:
        return False
    combos = [c.strip() for c in value.split(",") if c.strip()]
    if len(combos) > 4:
        return False
    for combo in combos:
        parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
        ctrl, alt, shift = "ctrl" in parts or "control" in parts, "alt" in parts, "shift" in parts or "maj" in parts
        names = [p for p in parts if p not in ("ctrl", "control", "alt", "shift", "maj")]
        # One key only, by name, never by number: "70" would mean the Windows key.
        if len(names) != 1 or not KEY.fullmatch(names[0]):
            return False
        key = names[0]
        if "win" in key or key == "sleep" or key.startswith(("launch", "select")):
            return False
        if (ctrl and key in ("esc", "escape")) or (alt and key == "f4"):
            return False
        # In a sequence: nothing that answers a dialog (Enter, Space), and no permanent deletion.
        if len(combos) > 1 and (key in ("enter", "return", "linefeed", "space") or (shift and key == "delete") or (ctrl and key in ("m", "j"))):
            return False
    return True


def clean(pack):
    """Removes what is specific to the author's PC (paths, images, origin) before the check."""
    if isinstance(pack, dict):
        for k in DROP_PACK:
            pack.pop(k, None)
        _clean_items(pack.get("items"))
    return pack


def _clean_items(items):
    for i in items if isinstance(items, list) else []:
        if isinstance(i, dict):
            for k in DROP_ITEM:
                i.pop(k, None)
            _clean_items(i.get("items"))
            _clean_items(i.get("ring"))


def check(pack):
    """Returns None if the pack is safe, otherwise the reason it was declined."""
    if not isinstance(pack, dict):
        return "the file isn't an Ombelle pack"
    extra = set(pack) - PACK_KEYS
    if extra:
        return "fields not allowed: " + ", ".join(sorted(extra))
    name = pack.get("name")
    if not isinstance(name, str) or not 0 < len(name) <= 60 or HIDDEN.search(name):
        return "pack name missing or too long"
    procs = pack.get("processes")
    if not isinstance(procs, list) or not 0 < len(procs) <= 10 or not all(isinstance(p, str) and PROC.fullmatch(p) for p in procs):
        return "invalid target programs"
    if "app" in pack and not (isinstance(pack["app"], str) and 0 < len(pack["app"]) <= 60 and not HIDDEN.search(pack["app"])):
        return "invalid app name"
    if "color" in pack and not (isinstance(pack["color"], str) and COLOR.fullmatch(pack["color"])):
        return "invalid color"
    if not isinstance(pack.get("mergeWithDefault", False), bool):
        return "invalid 'mergeWithDefault' setting"
    count = [0]
    return _items(pack.get("items"), 0, count)


def _items(items, depth, count):
    if items is None:
        return None
    if not isinstance(items, list):
        return "invalid cells"
    if depth > 3:
        return "too many subfolders"
    for i in items:
        count[0] += 1
        if count[0] > 200:
            return "too many cells"
        if not isinstance(i, dict):
            return "invalid cell"
        extra = set(i) - ITEM_KEYS
        if extra:
            return "fields not allowed in a cell: " + ", ".join(sorted(extra))
        action = str(i.get("action", "keys")).lower()
        value = i.get("value", "")
        if action not in ALLOWED:
            return f"action “{action[:40]}” not allowed"
        if not isinstance(value, str):
            return "invalid value"
        if not isinstance(i.get("label", ""), str) or len(i.get("label", "")) > 40 or HIDDEN.search(i.get("label", "")):
            return "cell name too long"
        if i.get("icon") and not (isinstance(i["icon"], str) and GLYPH.fullmatch(i["icon"])):
            return "invalid icon"
        if "color" in i and not (isinstance(i["color"], str) and COLOR.fullmatch(i["color"])):
            return "invalid color"
        if action == "keys" and not keys_ok(value):
            return f"shortcut “{value[:60]}” not allowed"
        if action == "text" and (len(value) > 200 or HIDDEN.search(value)):
            return "text too long or on several lines"
        if action == "builtin" and value and value.lower() not in BUILTINS:
            return f"action “{value[:40]}” not allowed"
        for sub in ("items", "ring"):
            r = _items(i.get(sub), depth + 1, count)
            if r:
                return r
    return None
