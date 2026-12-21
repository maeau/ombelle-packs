"""Régénère index.json à partir de packs/*.json et de packs/meta.json (auteur, description).
Usage : python tools/make-index.py"""
import hashlib, json, pathlib, re, datetime
root = pathlib.Path(__file__).resolve().parent.parent
meta = json.loads((root / "packs" / "meta.json").read_text(encoding="utf-8"))
SAFE = re.compile(r"^[a-z0-9][a-z0-9\-]{0,60}$")
packs = []
for f in sorted((root / "packs").glob("*.json")):
    if f.name == "meta.json":
        continue
    pid = f.stem
    assert SAFE.match(pid), f"nom de fichier invalide : {f.name}"
    data = f.read_bytes()
    pack = json.loads(data.decode("utf-8"))
    def count_steps(steps):
        # Lancer un programme, un script ou appeler un lien : jamais dans la galerie.
        return sum((s.get("type", "").lower() in ("run", "script", "web")) + count_steps(s.get("steps")) for s in steps or [])

    def count_runs(items):
        n = 0
        for i in items or []:
            n += i.get("action", "").lower() == "run"
            n += count_steps(i.get("steps"))
            n += count_runs(i.get("items")) + count_runs(i.get("ring"))
        return n
    assert count_runs(pack.get("items")) == 0, f"{f.name} lance des programmes, des scripts ou des liens : refusé dans la galerie"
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
    })
(root / "index.json").write_text(json.dumps({"version": 1, "packs": packs}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{len(packs)} packs dans index.json")
