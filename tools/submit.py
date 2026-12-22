"""Robot de la galerie : lit une proposition (ticket GitHub), vérifie le pack et le publie.
Entrées (variables d'environnement, jamais interprétées par le shell) : ISSUE_BODY, ISSUE_USER, ISSUE_NUMBER.
Écrit result.json : {"ok": bool, "message": "..."} pour le commentaire du ticket."""
import datetime, json, os, pathlib, re, sys, unicodedata, urllib.request

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "tools"))
from rules import check, clean

MAX = 256 * 1024
PER_DAY = 3
ATTACH = re.compile(r"https://github\.com/user-attachments/files/\d+/[\w.\-]+\.json")


def done(ok, message):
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
    done(False, "Compte GitHub invalide.")

description = " ".join(section(body, "Description").split())[:200]
raw = section(body, "Pack")
m = ATTACH.search(raw)
if m:
    try:
        req = urllib.request.Request(m.group(0), headers={"User-Agent": "ombelle-packs"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = r.read(MAX + 1)
    except Exception:
        done(False, "Impossible de lire le fichier joint. Colle plutôt le contenu du fichier dans le formulaire.")
else:
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    data = raw.encode("utf-8")
if len(data) > MAX:
    done(False, "Le pack est trop gros.")
try:
    pack = json.loads(data.decode("utf-8-sig"))
except Exception:
    done(False, "Le contenu n'est pas un pack Ombelle (JSON illisible). Utilise le bouton « Exporter… » du pack dans Ombelle.")

why = check(clean(pack))
if why:
    done(False, f"Pack refusé par la vérification de sécurité : {why}. Les packs de la galerie ne peuvent contenir que des raccourcis, des textes courts, des actions intégrées et des sous-dossiers.")

meta_path = root / "packs" / "meta.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
today = datetime.date.today().isoformat()
pid = f"{slug(pack['name']) or 'pack'}-{slug(user)}"[:60].strip("-")
exists = (root / "packs" / f"{pid}.json").exists()
if exists and not meta.get(pid, {}).get("community"):
    done(False, "Ce nom de pack est réservé. Change le nom du pack et propose-le à nouveau.")
mine_today = sum(1 for k, v in meta.items() if v.get("community") and v.get("author") == user and v.get("updated") == today and k != pid)
if mine_today >= PER_DAY:
    done(False, f"Tu as déjà publié {PER_DAY} packs aujourd'hui. Réessaie demain.")

clean = {"name": pack["name"], "processes": pack["processes"], "items": pack.get("items", [])}
for k in ("mergeWithDefault", "color"):
    if k in pack:
        clean[k] = pack[k]
(root / "packs" / f"{pid}.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
meta[pid] = {"author": user, "description": description, "updated": today, "community": True}
meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
done(True, f"Merci ! Ton pack « {pack['name']} » {'est mis à jour' if exists else 'est publié'} dans la galerie. Il apparaîtra dans Ombelle d'ici quelques minutes.")
