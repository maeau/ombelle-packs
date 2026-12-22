"""Règles de sécurité des packs (les mêmes que dans l'app, GalleryRules dans Gallery.cs).
Seulement des raccourcis, des textes courts, des actions intégrées sans risque et des sous-dossiers."""
import re

ALLOWED = {"keys", "text", "builtin", "folder", "ring"}
RISKY = {"recycle.empty", "lock", "sleep", "restart", "shutdown", "screen.off", "game.kill", "files.send", "window.close"}
PROC = re.compile(r"^[\w. \-]{1,60}$", re.UNICODE)
GLYPH = re.compile(r"^[0-9A-Fa-f]{4,5}$")
COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
PACK_KEYS = {"name", "processes", "items", "mergeWithDefault", "color"}
ITEM_KEYS = {"label", "icon", "action", "value", "valueFr", "items", "ring", "color"}


DROP_PACK = {"exe", "backImage", "galleryId", "galleryVersion", "art"}
DROP_ITEM = {"image", "iconFile", "loop", "speed"}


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
    if not isinstance(name, str) or not 0 < len(name) <= 60:
        return "nom du pack manquant ou trop long"
    procs = pack.get("processes")
    if not isinstance(procs, list) or not 0 < len(procs) <= 10 or not all(isinstance(p, str) and PROC.match(p) for p in procs):
        return "programmes visés invalides"
    if "color" in pack and not (isinstance(pack["color"], str) and COLOR.match(pack["color"])):
        return "couleur invalide"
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
            return f"action « {action} » interdite"
        if not isinstance(value, str):
            return "valeur invalide"
        if not isinstance(i.get("label", ""), str) or len(i.get("label", "")) > 40:
            return "nom de case trop long"
        if i.get("icon") and not GLYPH.match(str(i["icon"])):
            return "icône invalide"
        if "color" in i and not (isinstance(i["color"], str) and COLOR.match(i["color"])):
            return "couleur invalide"
        for v in (value, i.get("valueFr") or ""):
            if action == "keys" and (len(v) > 60 or "win" in v.lower() or "alt+f4" in v.lower()):
                return f"raccourci « {v} » interdit"
        if action == "text" and (len(value) > 200 or any(c in value for c in "\r\n\t")):
            return "texte trop long ou sur plusieurs lignes"
        if action == "builtin" and value.lower() in RISKY:
            return f"action « {value} » interdite"
        for sub in ("items", "ring"):
            r = _items(i.get(sub), depth + 1, count)
            if r:
                return r
    return None
