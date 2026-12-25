"""Maintainers only: takes a pack out of the gallery, and can stop its author from publishing again.
Inputs (environment variables, never interpreted by the shell): PACK_ID, BLOCK_AUTHOR ("true" or "false")."""
import json, os, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
pid = os.environ.get("PACK_ID", "").strip()
path = root / "packs" / f"{pid}.json"
if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,60}", pid) or pid == "meta" or not path.exists():
    sys.exit("This pack isn't in the gallery. Copy the pack ID from the report.")

meta_path = root / "packs" / "meta.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
entry = meta.get(pid, {})
if os.environ.get("BLOCK_AUTHOR") == "true":
    if not entry.get("community") or "authorId" not in entry:
        sys.exit("This pack has no GitHub account number, so its author can't be blocked. Nothing was changed.")
    blocked_path = root / "blocked.json"
    blocked = set(json.loads(blocked_path.read_text(encoding="utf-8"))) | {entry["authorId"]}
    blocked_path.write_text(json.dumps(sorted(blocked)) + "\n", encoding="utf-8")

path.unlink()
meta.pop(pid, None)
meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{pid} removed.")
