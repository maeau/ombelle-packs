"""Régénère index.json à partir de packs/*.json et de packs/meta.json (auteur, description).
Usage : python tools/make-index.py"""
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
    """Icône du pack : couleur + tracé SVG 24×24 (Simple Icons, CC0) ou 1 à 3 initiales."""
    assert HEX.match(icon.get("color", "")), f"{name} : couleur d'icône invalide"
    assert "ink" not in icon or HEX.match(icon["ink"]), f"{name} : couleur d'encre invalide"
    if "path" in icon:
        assert len(icon["path"]) <= 8000 and PATH.match(icon["path"]), f"{name} : tracé d'icône invalide"
    else:
        assert 1 <= len(icon.get("letters", "")) <= 3, f"{name} : initiales invalides"
    return icon

for f in sorted((root / "packs").glob("*.json")):
    if f.name == "meta.json":
        continue
    pid = f.stem
    assert SAFE.match(pid), f"nom de fichier invalide : {f.name}"
    data = f.read_bytes()
    pack = json.loads(data.decode("utf-8"))
    why = check(pack)
    assert why is None, f"{f.name} refusé : {why}"
    m = meta.get(pid, {})
    packs.append({
        "id": pid,
        "name": pack.get("name", pid),
        "author": m.get("author", ""),
        "description": m.get("description", ""),
        "processes": pack.get("processes", []),
        "file": f"packs/{f.name}",
        "sha256": hashlib.sha256(data).hexdigest(),
        "cells": len(pack.get("items", [])),
        "updated": m.get("updated", datetime.date.today().isoformat()),
        "official": not m.get("community", False),
        **({"icon": check_icon(m["icon"], f.name)} if "icon" in m else {}),
    })
(root / "index.json").write_text(json.dumps({"version": 1, "packs": packs}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{len(packs)} packs dans index.json")
