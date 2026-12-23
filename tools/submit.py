"""Robot de la galerie : lit une demande (ticket GitHub) et publie, met à jour ou supprime un pack.
Seul le compte GitHub qui a publié un pack peut le mettre à jour ou le supprimer.
Entrées (variables d'environnement, jamais interprétées par le shell) : ISSUE_BODY, ISSUE_USER, ISSUE_USER_ID.
Écrit result.json : {"ok": bool, "message": "..."} pour le commentaire du ticket."""
import datetime, json, os, pathlib, re, sys, unicodedata, urllib.request

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "tools"))
from rules import HIDDEN, check, clean

MAX = 256 * 1024
PER_DAY = 3
PER_ACCOUNT = 30
MAX_INDEX = 1_800_000  # Ombelle refuse un index de plus de 2 Mo
ATTACH = re.compile(r"https://github\.com/user-attachments/files/\d+/[\w.\-]+\.json")


def done(ok, message):
    # Le message reprend des mots du pack : ni mention, ni lien, ni mise en forme dans la réponse du robot.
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
    done(False, "Compte GitHub invalide.")

user_id = os.environ.get("ISSUE_USER_ID", "")
meta_path = root / "packs" / "meta.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
today = datetime.date.today().isoformat()


def save_meta():
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def is_mine(pid):
    """Le numéro de compte ne change jamais ; le nom, lui, peut être repris par quelqu'un d'autre."""
    m = meta.get(pid, {})
    if not m.get("community"):
        return False
    if "authorId" in m:
        return str(m["authorId"]) == user_id
    return m.get("author", "").lower() == user.lower()


# Formulaires « mettre à jour » et « supprimer » : ils nomment un pack déjà publié.
target = section(body, "Identifiant du pack")
if target:
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,60}", target) or not (root / "packs" / f"{target}.json").exists():
        done(False, "Ce pack n'existe pas dans la galerie. Ouvre ce formulaire depuis Ombelle (Galerie, bouton crayon du pack) pour que l'identifiant soit le bon.")
    if not is_mine(target):
        done(False, "Seul le compte GitHub qui a publié ce pack peut le modifier ou le supprimer.")
    if section(body, "Confirmation"):
        if not re.search(r"^- \[[xX]\]", section(body, "Confirmation"), re.M):
            done(False, "La case de confirmation n'est pas cochée : le pack reste dans la galerie.")
        (root / "packs" / f"{target}.json").unlink()
        del meta[target]
        save_meta()
        done(True, "Ton pack est retiré de la galerie. Il disparaîtra d'Ombelle d'ici quelques minutes ; les personnes qui l'ont déjà installé le gardent.")

description = " ".join(HIDDEN.sub(" ", section(body, "Description")).split())[:200]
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

color = section(body, "Couleur").upper()
if color and isinstance(pack, dict):
    if not re.fullmatch(r"#?[0-9A-F]{6}", color):
        done(False, "La couleur doit être écrite comme #F5792A.")
    pack["color"] = "#" + color.lstrip("#")

why = check(clean(pack))
if why:
    done(False, f"Pack refusé par la vérification de sécurité : {why}. Les packs de la galerie ne peuvent contenir que des raccourcis, des textes courts, des actions intégrées et des sous-dossiers.")

pid = target or f"{slug(pack['name']) or 'pack'}-{slug(user)}"[:60].strip("-")
exists = (root / "packs" / f"{pid}.json").exists()
if exists and not is_mine(pid):
    done(False, "Ce nom de pack est réservé. Change le nom du pack et propose-le à nouveau.")
mine_today = sum(1 for k, v in meta.items() if v.get("community") and v.get("author", "").lower() == user.lower() and v.get("updated") == today and k != pid)
if mine_today >= PER_DAY:
    done(False, f"Tu as déjà publié {PER_DAY} packs aujourd'hui. Réessaie demain.")

if not exists:
    if sum(1 for v in meta.values() if v.get("community") and str(v.get("authorId", "")) == user_id) >= PER_ACCOUNT:
        done(False, f"Tu as déjà {PER_ACCOUNT} packs dans la galerie. Supprimes-en un avant d'en proposer un autre.")
    if (root / "index.json").stat().st_size > MAX_INDEX:
        done(False, "La galerie est pleine pour le moment. Réessaie plus tard.")

clean = {"name": pack["name"], "processes": pack["processes"], "items": pack.get("items", [])}
for k in ("mergeWithDefault", "color"):
    if k in pack:
        clean[k] = pack[k]
(root / "packs" / f"{pid}.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
description = description or meta.get(pid, {}).get("description", "")
meta[pid] = {"author": user, **({"authorId": int(user_id)} if user_id.isdigit() else {}), "description": description, "updated": today, "community": True}
save_meta()
done(True, f"Merci ! Ton pack « {pack['name']} » {'est mis à jour' if exists else 'est publié'} dans la galerie. Il apparaîtra dans Ombelle d'ici quelques minutes.")
