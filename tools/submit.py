"""Gallery bot: reads a request (GitHub issue) and publishes, updates or removes a pack.
Only the GitHub account that published a pack can update or remove it.
Inputs (environment variables, never interpreted by the shell): ISSUE_BODY, ISSUE_USER, ISSUE_USER_ID.
Writes result.json: {"ok": bool, "message": "..."} for the reply on the issue."""
import datetime, json, os, pathlib, re, sys, unicodedata, urllib.request

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "tools"))
from rules import HIDDEN, check, clean

MAX = 256 * 1024
PER_DAY = 3
PER_ACCOUNT = 30
MAX_INDEX = 1_800_000  # Ombelle rejects an index over 2 MB
ATTACH = re.compile(r"https://github\.com/user-attachments/files/\d+/[\w.\-]+\.json")


def done(ok, message):
    # The message repeats words from the pack: no mentions, links or formatting in the bot's reply.
    message = re.sub(r"[\[\]<>`*]", "", HIDDEN.sub(" ", message)).replace("@", "@\u200b").replace("://", ": //")
    (root / "result.json").write_text(json.dumps({"ok": ok, "message": message}, ensure_ascii=False), encoding="utf-8")
    print(message)
    sys.exit(0)


def section(body, title):
    m = re.search(r"### " + re.escape(title) + r"\s*\n(.*?)(?=\n### |\Z)", body, re.S)
    v = (m.group(1).strip() if m else "")
    return "" if v == "_No response_" else v


def slug(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:30]


body = os.environ.get("ISSUE_BODY", "")
user = os.environ.get("ISSUE_USER", "")
if not re.fullmatch(r"[A-Za-z0-9\-]{1,39}", user):
    done(False, "Invalid GitHub account.")

user_id = os.environ.get("ISSUE_USER_ID", "")
if user_id in map(str, json.loads((root / "blocked.json").read_text(encoding="utf-8"))):
    done(False, "This account can no longer publish in the gallery, because it broke the content rules.")
meta_path = root / "packs" / "meta.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
today = datetime.date.today().isoformat()


def save_meta():
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def is_mine(pid):
    """The account number never changes; the name can be taken over by someone else."""
    m = meta.get(pid, {})
    if not m.get("community"):
        return False
    if "authorId" in m:
        return str(m["authorId"]) == user_id
    return m.get("author", "").lower() == user.lower()


# "Update" and "remove" forms: they name a pack that is already published.
target = section(body, "Pack ID")
if target:
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,60}", target) or not (root / "packs" / f"{target}.json").exists():
        done(False, "This pack isn't in the gallery. Open this form from Ombelle (Gallery, pencil button on the pack) so the ID is right.")
    if not is_mine(target):
        done(False, "Only the GitHub account that published this pack can update or remove it.")
    if section(body, "Confirmation"):
        if not re.search(r"^- \[[xX]\]", section(body, "Confirmation"), re.M):
            done(False, "The confirmation box isn't ticked: the pack stays in the gallery.")
        (root / "packs" / f"{target}.json").unlink()
        del meta[target]
        save_meta()
        done(True, "Your pack has been removed from the gallery. It will disappear from Ombelle within a few minutes; people who already installed it keep it.")

description = " ".join(HIDDEN.sub(" ", section(body, "Description")).split())[:200]
raw = section(body, "Pack")
m = ATTACH.search(raw)
if m:
    try:
        req = urllib.request.Request(m.group(0), headers={"User-Agent": "ombelle-packs"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = r.read(MAX + 1)
    except Exception:
        done(False, "Couldn't read the attached file. Paste the file's content into the form instead.")
else:
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    data = raw.encode("utf-8")
if len(data) > MAX:
    done(False, "The pack is too large.")
try:
    pack = json.loads(data.decode("utf-8-sig"))
except Exception:
    done(False, "This isn't an Ombelle pack (unreadable JSON). Use the pack's “Export…” button in Ombelle.")

color = section(body, "Color").upper()
if color and isinstance(pack, dict):
    if not re.fullmatch(r"#?[0-9A-F]{6}", color):
        done(False, "The color must be written like #F5792A.")
    pack["color"] = "#" + color.lstrip("#")

why = check(clean(pack))
if why:
    done(False, f"Pack declined by the safety check: {why}. Gallery packs can only contain shortcuts, short texts, built-in actions and subfolders.")

pid = target or f"{slug(pack['name']) or 'pack'}-{slug(user)}"[:60].strip("-")
exists = (root / "packs" / f"{pid}.json").exists()
if exists and not is_mine(pid):
    done(False, "This pack name is taken. Rename the pack and share it again.")
mine_today = sum(1 for k, v in meta.items() if v.get("community") and v.get("author", "").lower() == user.lower() and v.get("updated") == today and k != pid)
if mine_today >= PER_DAY:
    done(False, f"You already published {PER_DAY} packs today. Try again tomorrow.")

if not exists:
    if sum(1 for v in meta.values() if v.get("community") and str(v.get("authorId", "")) == user_id) >= PER_ACCOUNT:
        done(False, f"You already have {PER_ACCOUNT} packs in the gallery. Remove one before sharing another.")
    if (root / "index.json").stat().st_size > MAX_INDEX:
        done(False, "The gallery is full right now. Try again later.")

clean = {"name": pack["name"], "processes": pack["processes"], "items": pack.get("items", [])}
for k in ("app", "mergeWithDefault", "color"):
    if k in pack:
        clean[k] = pack[k]
(root / "packs" / f"{pid}.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
description = description or meta.get(pid, {}).get("description", "")
meta[pid] = {"author": user, **({"authorId": int(user_id)} if user_id.isdigit() else {}), "description": description, "updated": today, "community": True}
save_meta()
done(True, f"Thank you! Your pack “{pack['name']}” has been {'updated' if exists else 'published'} in the gallery. It will show up in Ombelle within a few minutes.")
