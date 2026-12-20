#!/usr/bin/env python3
"""Photos des joueurs depuis Liquipedia (liens déjà présents dans persons.json -> champ « lq »).

Règles de sécurité (voir CLAUDE.md) :
  * ne télécharge automatiquement QUE si la licence du fichier est dans photos.allowed_licenses (data/sources.json) ;
  * sinon la photo est seulement proposée dans data/photo-candidates.json (lien vers la page du fichier) ;
  * une fiche qui a déjà une photo n'est jamais modifiée (sauf --force) ;
  * --accept id1,id2 : télécharge un candidat après vérification HUMAINE des droits ;
  * tout passe par une Pull Request (workflow fetch-photos.yml) : rien n'est publié sans validation.
Variables d'environnement : LIQUIPEDIA_USER_AGENT (obligatoire). Aucune clé API n'est nécessaire."""
import argparse, io, os, re, sys, urllib.parse, datetime
sys.path.insert(0, os.path.dirname(__file__))
from lib import ROOT, load, save, user_agent, http_json, http_get, link_local_photos, print_unlinked as lib_print_unlinked

def parse_lq(url):
    m = re.match(r"https://liquipedia\.net/([^/]+)/(.+)$", url)
    return (m.group(1), urllib.parse.unquote(m.group(2))) if m else (None, None)

def api(wiki, ua, **params):
    q = urllib.parse.urlencode({"format": "json", "formatversion": "2", "redirects": "1", **params})
    return http_json(f"https://liquipedia.net/{wiki}/api.php?{q}", {"User-Agent": ua}, gap=2.1)

def find_image(wiki, title, ua):
    """Retourne (nom_fichier, url_originale, licence, auteur, page_fichier) ou None."""
    r = api(wiki, ua, action="query", titles=title, prop="pageimages", piprop="original|name")
    pages = r.get("query", {}).get("pages", [])
    if not pages or "pageimage" not in pages[0]: return None
    name = pages[0]["pageimage"]; src = pages[0].get("original", {}).get("source")
    r2 = api(wiki, ua, action="query", titles="File:" + name, prop="imageinfo", iiprop="url|extmetadata")
    ii = (r2.get("query", {}).get("pages", [{}])[0].get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata", {})
    lic = (meta.get("LicenseShortName", {}) or {}).get("value", "")
    author = re.sub(r"<[^>]+>", "", (meta.get("Artist", {}) or {}).get("value", ""))
    return name, ii.get("url") or src, lic, author, f"https://liquipedia.net/{wiki}/File:{urllib.parse.quote(name)}"

def to_webp(raw, maxw, q):
    from PIL import Image
    im = Image.open(io.BytesIO(raw)); im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
    if im.width > maxw: im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "WEBP", quality=q, method=6); return b.getvalue()

def run(args, ua, find=find_image, get=http_get):
    persons = load("persons"); cfg = load("sources")["photos"]; allowed = {x.lower() for x in cfg["allowed_licenses"]}
    cand = load("photo-candidates") if os.path.exists(os.path.join(ROOT, "data/photo-candidates.json")) else {}
    cred = load("photo-credits") if os.path.exists(os.path.join(ROOT, "data/photo-credits.json")) else {}
    accept = set(filter(None, (args.accept or "").split(",")))
    only = set(filter(None, (args.only or "").split(",")))
    linked = link_local_photos(persons, only or None)
    for pid in linked: print(f"  {pid} : photo déjà présente dans le dépôt -> {persons[pid]['photo']} (liée, rien téléchargé)")
    lib_print_unlinked(persons)
    targets = [p for p in persons.values() if (not p.get("photo") or args.force) and p.get("lq") and (not args.only or p["id"] in args.only.split(","))]
    n = 0; today = datetime.date.today().isoformat()
    for p in targets:
        if n >= args.limit: break
        if p["id"] in cand and p["id"] not in accept and not args.retry: continue
        if p.get("photo") and os.path.exists(os.path.join(ROOT, p["photo"])) and not args.force: continue
        n += 1; found = None
        for _, url in p["lq"]:
            wiki, title = parse_lq(url)
            if wiki:
                try: found = find(wiki, title, ua)
                except Exception as e: print(f"  {p['id']} : erreur API ({e})"); continue
                if found: break
        if not found: print(f"  {p['id']} : aucune image sur la page"); continue
        name, furl, lic, author, page = found
        ok = lic.lower() in allowed or p["id"] in accept
        if not ok:
            cand[p["id"]] = {"file": name, "file_page": page, "license": lic or "non renseignée", "author": author, "found": today, "status": "à vérifier"}
            print(f"  {p['id']} : candidat « {name} » — licence « {lic or 'non renseignée'} » -> à valider à la main"); continue
        dest = f"images/players/{p['id']}.webp"; full = os.path.join(ROOT, dest)
        if os.path.exists(full) and not args.force: print(f"  {p['id']} : {dest} existe déjà, ignoré"); continue
        raw = get(furl, {"User-Agent": ua}, 2.1)
        with open(full, "wb") as f: f.write(to_webp(raw, cfg["max_width"], cfg["webp_quality"]))
        persons[p["id"]]["photo"] = dest; cred[p["id"]] = {"source": page, "license": lic or "validée manuellement", "author": author, "retrieved": today}
        cand.pop(p["id"], None); print(f"  {p['id']} : {dest} ✔ ({lic or 'validée manuellement'})")
    save("persons", persons); save("photo-candidates", cand); save("photo-credits", cred)
    print(f"{n} fiche(s) examinée(s)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=15, help="fiches examinées par exécution (respect des limites d'API)")
    ap.add_argument("--only"); ap.add_argument("--accept"); ap.add_argument("--force", action="store_true"); ap.add_argument("--retry", action="store_true")
    a = ap.parse_args(); run(a, user_agent())
