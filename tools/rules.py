"""Règles de sécurité des packs (les mêmes que dans l'app, GalleryRules dans Gallery.cs).
Seulement des raccourcis, des textes courts, des actions intégrées sans risque et des sous-dossiers."""
import re

ALLOWED = {"keys", "text", "builtin", "folder", "ring"}
# Actions intégrées permises. Une nouvelle action d'Ombelle s'ajoute ici à la main, une fois jugée sans risque.
# Exclues : recycle.empty, lock, sleep, restart, shutdown, screen.off, game.kill, files.send, window.close.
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
# Caractères invisibles ou qui inversent l'écriture : ils peuvent déguiser un nom, ou valider une ligne tapée.
HIDDEN = re.compile("[\\x00-\\x1f\\x7f-\\x9f\\u061c\\u200e\\u200f\\u2028-\\u202e\\u2066-\\u2069]")
PACK_KEYS = {"name", "processes", "items", "mergeWithDefault", "color"}
ITEM_KEYS = {"label", "icon", "action", "value", "items", "ring", "color"}


DROP_PACK = {"exe", "backImage", "galleryId", "galleryVersion", "art"}
DROP_ITEM = {"image", "iconFile", "loop", "speed"}


def keys_ok(value):
    """Raccourcis sans danger (même règle que GalleryRules.KeysOk). Une case peut en enchaîner plusieurs : sans ces limites,
    une suite pourrait ouvrir le menu Démarrer, taper le nom d'un programme et valider."""
    if len(value) > 60:
        return False
    combos = [c.strip() for c in value.split(",") if c.strip()]
    if len(combos) > 4:
        return False
    for combo in combos:
        parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
        ctrl, alt = "ctrl" in parts or "control" in parts, "alt" in parts
        names = [p for p in parts if p not in ("ctrl", "control", "alt", "shift", "maj")]
        # Une seule touche, par son nom, jamais par un numéro : « 70 » désignerait la touche Windows.
        if len(names) != 1 or not KEY.fullmatch(names[0]):
            return False
        key = names[0]
        if "win" in key or key == "sleep" or key.startswith(("launch", "select")):
            return False
        if (ctrl and key in ("esc", "escape")) or (alt and key == "f4"):
            return False
        if len(combos) > 1 and (key in ("enter", "return", "linefeed") or (ctrl and key in ("m", "j"))):
            return False
    return True


def clean(pack):
    """Retire ce qui est propre au PC de l'auteur (chemins, images, origine) avant la vérification."""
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
    """Renvoie None si le pack est sûr, sinon la raison du refus (en français)."""
    if not isinstance(pack, dict):
        return "le fichier n'est pas un pack Ombelle"
    extra = set(pack) - PACK_KEYS
    if extra:
        return "champs interdits : " + ", ".join(sorted(extra))
    name = pack.get("name")
    if not isinstance(name, str) or not 0 < len(name) <= 60 or HIDDEN.search(name):
        return "nom du pack manquant ou trop long"
    procs = pack.get("processes")
    if not isinstance(procs, list) or not 0 < len(procs) <= 10 or not all(isinstance(p, str) and PROC.fullmatch(p) for p in procs):
        return "programmes visés invalides"
    if "color" in pack and not (isinstance(pack["color"], str) and COLOR.fullmatch(pack["color"])):
        return "couleur invalide"
    if not isinstance(pack.get("mergeWithDefault", False), bool):
        return "réglage « mergeWithDefault » invalide"
    count = [0]
    return _items(pack.get("items"), 0, count)


def _items(items, depth, count):
    if items is None:
        return None
    if not isinstance(items, list):
        return "cases invalides"
    if depth > 3:
        return "trop de sous-dossiers"
    for i in items:
        count[0] += 1
        if count[0] > 200:
            return "trop de cases"
        if not isinstance(i, dict):
            return "case invalide"
        extra = set(i) - ITEM_KEYS
        if extra:
            return "champs interdits dans une case : " + ", ".join(sorted(extra))
        action = str(i.get("action", "keys")).lower()
        value = i.get("value", "")
        if action not in ALLOWED:
            return f"action « {action[:40]} » interdite"
        if not isinstance(value, str):
            return "valeur invalide"
        if not isinstance(i.get("label", ""), str) or len(i.get("label", "")) > 40 or HIDDEN.search(i.get("label", "")):
            return "nom de case trop long"
        if i.get("icon") and not (isinstance(i["icon"], str) and GLYPH.fullmatch(i["icon"])):
            return "icône invalide"
        if "color" in i and not (isinstance(i["color"], str) and COLOR.fullmatch(i["color"])):
            return "couleur invalide"
        if action == "keys" and not keys_ok(value):
            return f"raccourci « {value[:60]} » interdit"
        if action == "text" and (len(value) > 200 or HIDDEN.search(value)):
            return "texte trop long ou sur plusieurs lignes"
        if action == "builtin" and value and value.lower() not in BUILTINS:
            return f"action « {value[:40]} » interdite"
        for sub in ("items", "ring"):
            r = _items(i.get(sub), depth + 1, count)
            if r:
                return r
    return None
