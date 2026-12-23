"""Rebuilds index.json from packs/*.json and packs/meta.json (author, description).
Usage: python tools/make-index.py"""
import hashlib, json, pathlib, re, datetime, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rules import check
root = pathlib.Path(__file__).resolve().parent.parent
meta = json.loads((root / "packs" / "meta.json").read_text(encoding="utf-8"))
SAFE = re.compile(r"^[a-z0-9][a-z0-9\-]{0,60}$")
packs = []
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
PATH = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9eE\s.,\-]+$")

def check_icon(icon, name):
    """Pack icon: color + 24×24 SVG path (Simple Icons, CC0) or 1 to 3 initials."""
    assert HEX.match(icon.get("color", "")), f"{name}: invalid icon color"
    assert "ink" not in icon or HEX.match(icon["ink"]), f"{name}: invalid ink color"
    if "path" in icon:
        assert len(icon["path"]) <= 8000 and PATH.match(icon["path"]), f"{name}: invalid icon path"
    else:
        assert 1 <= len(icon.get("letters", "")) <= 3, f"{name}: invalid initials"
    return icon

def initials(name):
    """"Apple Music" gives "AM", "Notion" gives "N"."""
    words = re.findall(r"[^\W_]+", name)
    return "".join(w[0] for w in words[:2]).upper()

def icon_for(m, pack, name):
    """Icon from meta.json, otherwise a badge in the pack's color with its initials."""
    if "icon" in m:
        return check_icon(m["icon"], name)
    if "color" not in pack or not initials(pack["name"]):
        return None
    r, g, b = (int(pack["color"][i:i + 2], 16) for i in (1, 3, 5))
    light = 0.2126 * r + 0.7152 * g + 0.0722 * b > 150
    return {"color": pack["color"], "letters": initials(pack["name"]), **({"ink": "#1A1A1A"} if light else {})}

for f in sorted((root / "packs").glob("*.json")):
    if f.name == "meta.json":
        continue
    pid = f.stem
    assert SAFE.match(pid), f"invalid file name: {f.name}"
    data = f.read_bytes()
    pack = json.loads(data.decode("utf-8"))
    why = check(pack)
    assert why is None, f"{f.name} declined: {why}"
    m = meta.get(pid, {})
    icon = icon_for(m, pack, f.name)
    packs.append({
        "id": pid,
        "name": pack.get("name", pid),
        "author": m.get("author", ""),
        **({"authorId": m["authorId"]} if "authorId" in m else {}),
        "description": m.get("description", ""),
        **({"descriptionFr": m["descriptionFr"]} if "descriptionFr" in m else {}),
        "processes": pack.get("processes", []),
        **({"app": pack["app"]} if "app" in pack else {}),
        "file": f"packs/{f.name}",
        "sha256": hashlib.sha256(data).hexdigest(),
        "cells": len(pack.get("items", [])),
        "updated": m.get("updated", datetime.date.today().isoformat()),
        "official": not m.get("community", False),
        **({"color": pack["color"]} if "color" in pack else {}),
        **({"icon": icon} if icon else {}),
    })
(root / "index.json").write_text(json.dumps({"version": 1, "packs": packs}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{len(packs)} packs in index.json")
