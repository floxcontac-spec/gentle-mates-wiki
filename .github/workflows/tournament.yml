#!/usr/bin/env python3
"""Importe UN tournoi depuis Liquipedia : crée une proposition (proposals/tournois/<slug>.json) et, avec --apply,
ajoute l'entrée dans data/games.json (titles si 1re place, sinon results). Dans le workflow, cela se passe dans une Pull Request :
rien n'est publié tant que vous ne l'avez pas relue et fusionnée. Sans doublon (même compétition et même date).

Une seule requête API (wikicode, 1 requête / 2 s autorisée par Liquipedia). Variable obligatoire : LIQUIPEDIA_USER_AGENT.
Usage : python3 scripts/fetch_tournament.py "https://liquipedia.net/valorant/VCT/2026/..." --team "Gentle Mates" --game valorant"""
import argparse, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from lib import ROOT, user_agent, http_json, norm, load, save

TIERS = {"1": "S-Tier", "2": "A-Tier", "3": "B-Tier", "4": "C-Tier", "5": "D-Tier", "s": "S-Tier", "a": "A-Tier", "b": "B-Tier", "c": "C-Tier"}

def parse_page(page):
    page = page.strip()
    m = re.match(r"https?://liquipedia\.net/([^/]+)/(.+?)(?:[?#].*)?$", page)
    if m: return m.group(1), urllib.parse.unquote(m.group(2))
    m = re.match(r"^([a-z0-9]+)/(.+)$", page, re.I)
    if m: return m.group(1), m.group(2)
    sys.exit("Page invalide : donner l'URL complète Liquipedia ou « jeu/Titre_de_la_page ».")

def fetch_wikitext(wiki, title, ua, get=http_json):
    q = urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "titles": title,
                                "redirects": "1", "format": "json", "formatversion": "2"})
    r = get(f"https://liquipedia.net/{wiki}/api.php?{q}", {"User-Agent": ua}, 2.1)
    pages = r.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing") or "revisions" not in pages[0]: sys.exit(f"Page introuvable : {wiki}/{title}")
    return pages[0]["title"], pages[0]["revisions"][0]["slots"]["main"]["content"]

def template_block(text, name_re):
    """Retourne le texte du premier modèle {{name ...}} (accolades équilibrées) ou ''."""
    m = re.search(r"\{\{\s*" + name_re, text, re.I)
    if not m: return ""
    depth, i = 0, m.start()
    while i < len(text) - 1:
        two = text[i:i + 2]
        if two == "{{": depth += 1; i += 2; continue
        if two == "}}":
            depth -= 1; i += 2
            if depth == 0: return text[m.start():i]
            continue
        i += 1
    return text[m.start():]

def field(block, *names):
    for n in names:
        m = re.search(r"\|\s*" + n + r"\s*=\s*([^\n|{}]*(?:\{\{[^{}]*\}\}[^\n|{}]*)*)", block, re.I)
        if m and m.group(1).strip(): return re.sub(r"\{\{[^|}]*\|?([^}]*)\}\}", r"\1", m.group(1)).strip()
    return ""

def iso(s):
    m = re.search(r"\d{4}-\d{2}-\d{2}", s or ""); return m.group(0) if m else ""

def ordinal(place):
    """Format du site : « 1er », « 2e », « 5e - 8e »."""
    nums = re.findall(r"\d+", place)
    fr = lambda n: "1er" if n == "1" else f"{n}e"
    return " - ".join(fr(n) for n in nums[:2]) if nums else place

def raw_place(place):
    """Format du site : « 1st », « 2nd », « 5th - 8th »."""
    def en(n):
        i = int(n); suf = "th" if 10 <= i % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(i % 10, "th"); return f"{i}{suf}"
    nums = re.findall(r"\d+", place)
    return " - ".join(en(n) for n in nums[:2]) if nums else place

def find_slot(text, team):
    """Cherche la ligne du prize pool qui contient l'équipe. Retourne (place, usdprize, extrait) ou None."""
    slots = re.split(r"(?i)\{\{\s*prize\s*pool\s*slot", text)[1:]
    for s in slots:
        s = re.split(r"(?i)\{\{\s*prize\s*pool\s*(?:end|start)", s)[0]
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(team) + r"(?![A-Za-z0-9])", s, re.I):
            return field(s, "place"), field(s, "usdprize", "prize"), s.strip()[:400]
    return None

def build(title, text, wiki, team, game, page_url):
    info = template_block(text, r"Infobox\s+league")
    name = field(info, "name") or title
    end = iso(field(info, "edate", "enddate", "date")); start = iso(field(info, "sdate", "startdate"))
    tier_raw = field(info, "liquipediatier").lower(); ttype = field(info, "liquipediatiertype").lower()
    tier = "Qualifier" if "qualifier" in ttype else TIERS.get(tier_raw, "")
    loc = ", ".join(x for x in (field(info, "city"), field(info, "country")) if x)
    prize = field(info, "prizepool")
    slot = find_slot(text, team)
    out = {"source": page_url, "wiki": wiki, "page_title": title, "team_searched": team, "game_slug": game,
           "tournament": {"name": name, "start": start, "end": end, "tier": tier, "location": loc, "prizepool": prize},
           "matched": bool(slot), "needs_review": True}
    if slot:
        place, usd, extract = slot
        out["placement"] = {"place_raw": place, "usd_prize": usd, "wikitext_extract": extract}
        pr = "" if not usd else (usd if usd.startswith("$") else f"${usd}")
        entry = {"d": end, "p": ordinal(place), "t": tier, "c": name, "u": page_url, "pl": "", "pr": pr, "s": "", "o": "", "tm": "", "raw": raw_place(place)}
        if loc: entry["loc"] = loc
        out["proposal"] = {"target": f"data/games.json > data.{game}." + ("titles" if entry["raw"] == "1st" else "results"), "entry": entry,
                           "to_complete": ["pl (joueurs)", "s et o (score et adversaire de la finale)", "vérifier d (date de fin) et p"]}
    else:
        out["message"] = (f"« {team} » introuvable dans le prize pool de cette page : l'équipe n'a peut-être pas participé, "
                          "ou la page n'a pas (encore) de prize pool au format attendu. Rien n'est proposé.")
    return out

def apply_entry(res, load_fn=load, save_fn=save):
    """Ajoute l'entrée proposée dans games.json. Retourne un message ; ne fait rien si doublon ou données manquantes."""
    if not res.get("matched"): return "équipe non trouvée : rien à ajouter"
    G = load_fn("games"); d = G["data"].get(res["game_slug"])
    if d is None: return f"jeu « {res['game_slug']} » inconnu dans games.json"
    e = res["proposal"]["entry"]
    if not e["d"] or not e["p"]: return "date ou placement manquant : rien ajouté (voir le fichier de proposition)"
    key = (norm(e["c"]), e["d"])
    if any((norm(r["c"]), r["d"]) == key for r in d["titles"] + d["results"]): return "déjà présent dans games.json : rien ajouté"
    lst = d["titles"] if e["raw"] == "1st" else d["results"]
    i = next((k for k, r in enumerate(lst) if r["d"] < e["d"]), len(lst))      # listes triées du plus récent au plus ancien
    lst.insert(i, e); save_fn("games", G)
    return f"ajouté à data.{res['game_slug']}.{'titles' if lst is d['titles'] else 'results'}"

def main(argv=None, get=http_json):
    ap = argparse.ArgumentParser(); ap.add_argument("page"); ap.add_argument("--team", default="Gentle Mates"); ap.add_argument("--game", default="valorant"); ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv); ua = user_agent(); wiki, title = parse_page(a.page)
    real_title, text = fetch_wikitext(wiki, title, ua, get)
    page_url = f"https://liquipedia.net/{wiki}/{urllib.parse.quote(real_title.replace(' ', '_'), safe='/:_')}"
    res = build(real_title, text, wiki, a.team, a.game, page_url)
    slug = re.sub(r"[^a-z0-9]+", "-", f"{wiki}-{real_title}".lower()).strip("-")[:80]
    d = os.path.join(ROOT, "proposals", "tournois"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, slug + ".json")
    with open(p, "w", encoding="utf-8") as f: json.dump(res, f, ensure_ascii=False, indent=2); f.write("\n")
    print(json.dumps({k: res[k] for k in ("tournament", "matched")}, ensure_ascii=False, indent=2))
    print("->", os.path.relpath(p, ROOT) if res["matched"] else "aucune entrée proposée (voir le message dans " + os.path.relpath(p, ROOT) + ")")
    if a.apply: print("games.json :", apply_entry(res))
    return res

if __name__ == "__main__": main()
