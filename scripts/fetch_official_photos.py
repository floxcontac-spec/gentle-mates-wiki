#!/usr/bin/env python3
"""Photos des joueurs depuis le site officiel Gentle Mates (pages rendues en JavaScript : lues avec Chromium / Playwright).

Principe : pour chaque page du site officiel, le script liste toutes les images avec leur texte voisin, associe chaque image
à une fiche de data/persons.json (pseudo ou nom exact) et, avec --download, enregistre images/players/<id>.webp.
  * sans --download : rapport seul (proposals/officiel/report.json), aucune image enregistrée ;
  * une fiche qui a déjà une photo n'est jamais modifiée (sauf --force) ;
  * association « sûre » seulement si le pseudo apparaît tel quel (texte de la carte, alt, lien) ; les cas douteux restent dans le rapport ;
  * respecte robots.txt, une page toutes les 3 s, User-Agent identifié.
Les photos du site officiel appartiennent à l'organisation : voir la note de droits dans CLAUDE.md."""
import argparse, datetime, io, json, os, re, sys, time, urllib.parse, urllib.request, urllib.robotparser
sys.path.insert(0, os.path.dirname(__file__))
import lib
from lib import ROOT, load, save, norm, link_local_photos
from fetch_photos import to_webp

BASE = "https://www.gentlemates.com/esports"
GAMES = ["valorant", "call-of-duty", "call-of-duty-academy", "fortnite", "warzone", "teamfight-tactics", "valorant-game-changers", "fighting-games"]
UA = os.environ.get("LIQUIPEDIA_USER_AGENT") or "GentleMatesWikiBot/1.0 (projet de fans)"
LICENSE = "Site officiel Gentle Mates — droits réservés (autorisation de l'organisation à confirmer)"

JS = """() => {
  const abs = u => { try { return new URL(u, location.href).href } catch (e) { return "" } };
  const best = img => {
    const ss = img.getAttribute("srcset") || "";
    if (ss) { const c = ss.split(",").map(s => s.trim().split(/\\s+/)).map(a => [a[0], parseFloat(a[1]) || 1]).sort((a, b) => b[1] - a[1]); if (c.length && c[0][0]) return abs(c[0][0]); }
    return img.currentSrc || img.src;
  };
  const text = el => { let n = el; for (let i = 0; i < 5 && n; i++, n = n.parentElement) { const t = (n.innerText || "").trim(); if (t && t.length < 200) return t; } return ""; };
  const out = [];
  document.querySelectorAll("img").forEach(i => out.push({src: abs(best(i)), alt: i.alt || "", w: i.naturalWidth, h: i.naturalHeight, text: text(i), href: (i.closest("a") || {}).href || ""}));
  document.querySelectorAll("*").forEach(el => { const m = (getComputedStyle(el).backgroundImage || "").match(/url\\("?([^")]+)"?\\)/);
    if (m) out.push({src: abs(m[1]), alt: el.getAttribute("aria-label") || "", w: el.clientWidth, h: el.clientHeight, text: text(el), href: (el.closest("a") || {}).href || ""}); });
  return out;
}"""

def robots_ok(url):
    root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
    try:
        txt = urllib.request.urlopen(urllib.request.Request(root + "/robots.txt", headers={"User-Agent": UA}), timeout=20).read().decode("utf-8", "replace")
    except Exception: return True
    rp = urllib.robotparser.RobotFileParser(); rp.parse(txt.splitlines()); return rp.can_fetch(UA, url)

def usable(c):
    s = c["src"]
    if not s.startswith("http") or s.lower().split("?")[0].endswith((".svg", ".gif")) or "logo" in s.lower(): return False
    return not ((c["w"] and c["w"] < 150) or (c["h"] and c["h"] < 150))

def match(cands, persons):
    """Retourne (sûrs, douteux) : sûrs = {id: candidat}, douteux = liste de {id, raison, candidat}."""
    idx = {}
    for p in persons.values():
        for k in {norm(p.get("pseudo")), norm(p.get("real"))} | {norm(x) for x in p.get("aliases", [])}:
            if len(k) >= 2: idx.setdefault(k, set()).add(p["id"])
    sure, doubt = {}, []
    for c in filter(usable, cands):
        lines = {norm(l) for l in c["text"].split("\n") if l.strip()}
        hslug = norm(urllib.parse.urlparse(c["href"]).path.rstrip("/").split("/")[-1]) if c["href"] else ""
        strong = {pid for k, ids in idx.items() if k in lines or k == norm(c["alt"]) or (hslug and k == hslug) for pid in ids}
        if len(strong) == 1:
            pid = next(iter(strong)); size = (c["w"] or 0) * (c["h"] or 0)
            if pid not in sure or size > (sure[pid]["w"] or 0) * (sure[pid]["h"] or 0): sure[pid] = c
        elif len(strong) > 1: doubt.append({"ids": sorted(strong), "raison": "plusieurs joueurs sur la même carte", "candidat": c})
        else:
            fn = norm(os.path.basename(urllib.parse.urlparse(c["src"]).path))
            weak = {pid for k, ids in idx.items() if len(k) >= 4 and k in fn for pid in ids}
            if len(weak) == 1: doubt.append({"ids": sorted(weak), "raison": "pseudo seulement dans le nom du fichier", "candidat": c})
    return sure, doubt

def scan(games, base, on_ready):
    """Ouvre Chromium, lit chaque page, puis appelle on_ready(pages, candidats, fetch) tant que le navigateur est ouvert."""
    from playwright.sync_api import sync_playwright
    pages, allc = {}, []
    with sync_playwright() as pw:
        br = pw.chromium.launch(); ctx = br.new_context(user_agent=UA, viewport={"width": 1440, "height": 1000}); page = ctx.new_page()
        for g in games:
            url = f"{base}?game={g}"
            if not robots_ok(url): pages[g] = {"url": url, "status": "interdit par robots.txt"}; continue
            try:
                try: page.goto(url, wait_until="networkidle", timeout=60000)
                except Exception: page.wait_for_timeout(5000)
                for _ in range(8): page.evaluate("window.scrollBy(0, window.innerHeight)"); page.wait_for_timeout(400)
                page.wait_for_timeout(1500)
                cs = page.evaluate(JS)
                for c in cs: c["page"] = url
                allc += cs; pages[g] = {"url": url, "status": "ok", "images": len(cs)}
            except Exception as e: pages[g] = {"url": url, "status": f"erreur : {str(e)[:120]}"}
            time.sleep(3)
        on_ready(pages, allc, lambda u: ctx.request.get(u, headers={"Referer": base}, timeout=30000))
        br.close()

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--download", action="store_true"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--only"); ap.add_argument("--base", default=BASE); ap.add_argument("--games", default=",".join(GAMES))
    a = ap.parse_args(argv)
    persons = load("persons"); cfg = load("sources")["photos"]; today = datetime.date.today().isoformat()
    cred = load("photo-credits") if os.path.exists(os.path.join(ROOT, "data/photo-credits.json")) else {}
    only = set(filter(None, (a.only or "").split(","))) or None
    for pid in link_local_photos(persons, only):
        print(f"photo déjà présente dans le dépôt : {pid} -> {persons[pid]['photo']} (liée" + ("" if a.download else ", rapport seul : non enregistrée") + ")")
    lib.print_unlinked(persons)
    state = {}
    def hook(pages, allc, fetch):
        sure, doubt = match(allc, persons)
        rep = {"generated": today, "download": a.download, "pages": pages, "images_found": len(allc), "matched": [], "doubtful": doubt, "unmatched_sample": []}
        for pid, c in sorted(sure.items()):
            p = persons[pid]; row = {"id": pid, "pseudo": p["pseudo"], "src": c["src"], "page": c["page"], "had_photo": bool(p.get("photo")), "downloaded": False}
            if a.only and pid not in a.only.split(","): row["skipped"] = "hors --only"
            elif p.get("photo") and not a.force: row["skipped"] = "photo déjà présente (conservée)"
            elif a.download:
                try:
                    r = fetch(c["src"])
                    if r.status != 200 or "image" not in r.headers.get("content-type", ""): raise RuntimeError(f"HTTP {r.status}")
                    dest = f"images/players/{pid}.webp"
                    with open(os.path.join(ROOT, dest), "wb") as f: f.write(to_webp(r.body(), cfg["max_width"], cfg["webp_quality"]))
                    persons[pid]["photo"] = dest; cred[pid] = {"source": c["page"], "license": LICENSE, "author": "Gentle Mates", "retrieved": today}; row["downloaded"] = True
                except Exception as e: row["error"] = str(e)[:120]
            rep["matched"].append(row)
        matched_src = {c["src"] for c in sure.values()}
        rep["unmatched_sample"] = [{k: c[k] for k in ("src", "alt", "text", "href", "w", "h")} for c in allc if usable(c) and c["src"] not in matched_src][:40]
        state["rep"] = rep
    scan([g for g in a.games.split(",") if g], a.base, hook)
    rep = state["rep"]
    if a.download: save("persons", persons); save("photo-credits", cred)
    d = os.path.join(ROOT, "proposals", "officiel"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "report.json"), "w", encoding="utf-8") as f: json.dump(rep, f, ensure_ascii=False, indent=2); f.write("\n")
    ok = sum(1 for r in rep["matched"] if r["downloaded"])
    print(f"pages : {json.dumps({g: v['status'] for g, v in rep['pages'].items()}, ensure_ascii=False)}")
    print(f"{rep['images_found']} image(s) vue(s), {len(rep['matched'])} joueur(s) reconnu(s) sûrement, {len(rep['doubtful'])} cas douteux, {ok} photo(s) enregistrée(s)")
    return rep

if __name__ == "__main__": main()
