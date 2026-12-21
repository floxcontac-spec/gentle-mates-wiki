#!/usr/bin/env python3
"""Ajoute une actualité sur la page d'accueil (data/news.json) avec sa page article (#actu/<id>).

Usage : add_news.py --title "Titre" --image fichier.png --article "Texte…" [--date AAAA-MM-JJ] [--dry-run]

  --image    nom d'un fichier déjà déposé dans images/news/ (png, jpg ou webp). Il est converti en webp léger
             (largeur max 1600 px) et l'original est supprimé ; le ratio de l'image n'est jamais modifié.
  --article  soit le texte lui-même (paragraphes séparés par || ou par \\n), soit le nom d'un fichier .txt / .md
             déposé dans images/news/ (paragraphes séparés par une ligne vide). Le fichier est supprimé après lecture.
  --date     facultative ; par défaut la date du jour (Europe/Paris).

Ne modifie ni ne supprime jamais une actualité existante. Refuse un titre déjà utilisé."""
import argparse, datetime, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
import lib

IMG_EXT = (".webp", ".png", ".jpg", ".jpeg")
TXT_EXT = (".txt", ".md")
MAXW, QUALITY, LIGHT = 1600, 85, 300_000

def die(msg): sys.exit("ERREUR : " + msg)

def slug(t):
    s = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-")

def folder(): return os.path.join(lib.ROOT, "images", "news")

def find(name, exts, what):
    d = folder()
    if not os.path.isdir(d): die("le dossier images/news/ n'existe pas : ajoute-y ton fichier (Add file → Upload files)")
    base = os.path.basename(name.strip().replace("\\", "/"))
    files = [f for f in os.listdir(d) if f.lower().endswith(exts)]
    hit = next((f for f in files if f == base), None) or next((f for f in files if f.lower() == base.lower()), None)
    if not hit: die(f"{what} « {base} » introuvable dans images/news/. Fichiers présents : " + (", ".join(sorted(files)) or "aucun"))
    return hit

def paragraphs(article):
    a = article.strip()
    if a.lower().endswith(TXT_EXT) and "\n" not in a and len(a) < 200:
        f = find(a, TXT_EXT, "fichier d'article")
        raw = open(os.path.join(folder(), f), encoding="utf-8-sig").read().replace("\r\n", "\n")
        paras = [re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", raw)]; src = f
    else:
        paras = [p.strip() for p in re.split(r"\s*(?:\|\||\\n|\n)\s*", a)]; src = None
    paras = [p for p in paras if p]
    if not paras: die("l'article est vide")
    return paras, src

def prepare_image(name, dry):
    """Retourne (chemin relatif final, largeur, hauteur, original à supprimer)."""
    from PIL import Image
    f = find(name, IMG_EXT, "image"); p = os.path.join(folder(), f)
    with Image.open(p) as im:
        w, h = im.size; stem = os.path.splitext(f)[0]
        heavy = os.path.getsize(p) > LIGHT or w > MAXW or not f.lower().endswith(".webp")
        if not heavy: return f"images/news/{f}", w, h, None
        out_name = stem + ".webp"; out = os.path.join(folder(), out_name)
        if out_name != f and os.path.exists(out): die(f"images/news/{out_name} existe déjà : renomme ton image")
        nw, nh = (MAXW, round(h * MAXW / w)) if w > MAXW else (w, h)
        if not dry:
            im2 = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
            if (nw, nh) != (w, h): im2 = im2.resize((nw, nh), Image.LANCZOS)
            tmp = out + ".tmp"; im2.save(tmp, "WEBP", quality=QUALITY, method=6); os.replace(tmp, out)
    return f"images/news/{out_name}", nw, nh, (p if out_name != f else None)

def run(a):
    title = " ".join((a.title or "").split())
    if not title: die("le titre est obligatoire")
    if not a.image: die("l'image est obligatoire")
    if not a.article: die("l'article est obligatoire")
    try: date = a.date.strip() if a.date else datetime.datetime.now(__import__("zoneinfo").ZoneInfo("Europe/Paris")).date().isoformat()
    except Exception: date = datetime.date.today().isoformat()
    try: datetime.date.fromisoformat(date)
    except ValueError: die(f"date « {date} » invalide : format AAAA-MM-JJ attendu")
    nid = slug(title)
    if not nid: die("le titre doit contenir des lettres ou des chiffres")
    N = lib.load("news")
    if any(n.get("id") == nid or n.get("title", "").casefold() == title.casefold() for n in N): die(f"une actualité « {title} » existe déjà (id {nid}). Rien n'est modifié.")
    paras, txt = paragraphs(a.article)
    img, w, h, orig = prepare_image(a.image, a.dry_run)
    N.insert(0, {"id": nid, "title": title, "date": date, "added": date, "img": img, "w": w, "h": h, "text": paras})
    mode = "paysage" if w > h * 1.15 else "portrait" if h > w * 1.15 else "carré"
    print(f"{'(essai à blanc) ' if a.dry_run else ''}✔ « {title} » -> #actu/{nid}\n  date {date} · image {img} ({w}×{h}, {mode}) · {len(paras)} paragraphe(s), {sum(map(len, paras))} caractères")
    if a.dry_run: return
    lib.save("news", N)
    for f in (orig, os.path.join(folder(), txt) if txt else None):
        if f and os.path.exists(f): os.remove(f); print("  fichier source supprimé :", os.path.relpath(f, lib.ROOT))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title"); ap.add_argument("--image"); ap.add_argument("--article"); ap.add_argument("--date"); ap.add_argument("--dry-run", action="store_true")
    run(ap.parse_args())
