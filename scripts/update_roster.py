#!/usr/bin/env python3
"""Met à jour le roster d'UN jeu d'après la page d'équipe Liquipedia (source unique).

  1. lit la page d'équipe (ex. https://liquipedia.net/valorant/Gentle_Mates) : action=parse, 1 requête (limite Liquipedia : 1 / 30 s) ;
  2. extrait les membres ACTUELS (tableaux « roster-card » hors sections anciens / inactifs) : pseudo, page, rôle, date d'arrivée ;
  3. compare avec data/games.json > data[jeu] (players, coaches, staff) ;
  4. rapport (toujours) -> affiché dans le journal et écrit dans proposals/roster/<jeu>.json ;
  5. avec --apply :
       * arrivée : crée la fiche (scripts/create_person.py) ou rattache une fiche existante, puis l'ajoute au roster ;
       * départ  : SEULEMENT avec --departures. Le joueur / coach passe dans « former », sa ligne d'historique du jeu devient
         « former » (date de fin = --leave-date, sinon vide : rien n'est inventé). Le staff n'est jamais retiré (Liquipedia
         ne le liste pas toujours).
Garde-fou : si moins de 1 joueur est lu sur la page, rien n'est modifié (page mal comprise)."""
import argparse, json, os, re, sys, urllib.parse
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(__file__))
import lib, create_person as cp
from fetch_tournament import fetch_wikitext

SKIP_SECTION = re.compile(r"former|alumni|inactive|history|transfer|results|achievement", re.I)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")

class RosterHTML(HTMLParser):
    """Extrait les lignes des tableaux de roster : anciens « roster-card » et nouveaux « table2__table » (ActiveSquadAuto…).
    Retient pour chaque ligne le dernier titre (h2-h4 ou bloc table2__title) et les en-têtes de colonnes de son tableau."""
    def __init__(self):
        super().__init__(); self.section = ""; self.rows = []; self.in_head = False; self.in_title = False; self.head = ""
        self.stack = []; self.row = None; self.cell = None; self.cur_a = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs); cls = a.get("class", "") or ""
        if tag in ("h2", "h3", "h4"): self.in_head = True; self.head = ""
        elif tag == "div" and "table2__title" in cls: self.in_title = True; self.head = ""
        elif tag == "table":
            legacy = "roster-card" in cls
            self.stack.append({"ok": legacy or "table2__table" in cls, "legacy": legacy, "headers": [], "section": self.section})
        elif tag == "tr" and self.stack and self.stack[-1]["ok"]: self.row = {"cells": [], "table": self.stack[-1]}
        elif tag in ("td", "th") and self.row is not None: self.cell = {"cls": cls, "text": "", "href": "", "a_text": "", "th": tag == "th"}
        elif tag == "a" and self.cell is not None and not self.cell["href"]:
            h = a.get("href", "") or ""
            if h.startswith("/") and ":" not in h.split("/")[-1] and "redlink" not in h: self.cell["href"] = h; self.cur_a = self.cell
    def handle_endtag(self, tag):
        if tag in ("h2", "h3", "h4") and self.in_head: self.in_head = False; self.section = re.sub(r"\s+", " ", self.head.replace("[edit]", "")).strip()
        elif tag == "div" and self.in_title: self.in_title = False; self.section = re.sub(r"\s+", " ", self.head).strip()
        elif tag == "a": self.cur_a = None
        elif tag in ("td", "th") and self.cell is not None and self.row is not None: self.row["cells"].append(self.cell); self.cell = None
        elif tag == "tr" and self.row is not None:
            cells, tb = self.row["cells"], self.row["table"]
            if cells and all(c["th"] for c in cells): tb["headers"] = [re.sub(r"\s+", " ", c["text"]).strip().lower() for c in cells]
            elif cells: self.rows.append({"cells": cells, "table": tb, "section": tb["section"]})
            self.row = None
        elif tag == "table" and self.stack: self.stack.pop()
    def handle_data(self, d):
        if self.in_head or self.in_title: self.head += d
        if self.cell is not None: self.cell["text"] += d
        if self.cur_a is not None: self.cur_a["a_text"] += d

def _col(headers, pattern):
    return next((i for i, h in enumerate(headers) if re.search(pattern, h)), None)

def parse_members(html):
    """Retourne la liste des membres actuels lus sur la page : {pseudo, path, position, join, section}.
    Ignorés : sections « anciens / inactifs », tableaux avec une colonne « Leave Date », tableaux qui ne sont pas des rosters."""
    p = RosterHTML(); p.feed(html); out = []
    for r in p.rows:
        tb = r["table"]; h = tb["headers"]; cells = r["cells"]
        if r["section"] and SKIP_SECTION.search(r["section"]): continue
        if any("leave" in x or "left" == x for x in h): continue
        if not tb["legacy"]:
            if not any(re.search(r"join|position|role", x) or x in ("id", "player", "name") for x in h): continue
            if any(re.search(r"tournament|place|prize|opponent|score|result", x) for x in h): continue
        idc = next((c for c in cells if re.search(r"\bID\b", c["cls"]) and c["href"]), None) or next((c for c in cells if c["href"]), None)
        if not idc: continue
        pseudo = re.sub(r"\s+", " ", idc["a_text"] or idc["text"]).strip()
        if not pseudo: continue
        ip, ij = _col(h, r"position|role"), _col(h, r"join")
        pos = ""
        if ip is not None and ip < len(cells): pos = re.sub(r"\s+", " ", cells[ip]["text"]).strip()
        else: pos = next((re.sub(r"\s+", " ", c["text"]).strip() for c in cells if "Position" in c["cls"]), "")
        pos = re.sub(r"(?i)^position:\s*", "", pos)
        if ij is not None and ij < len(cells): d = (DATE.search(cells[ij]["text"]) or [""])[0] if DATE.search(cells[ij]["text"]) else ""
        else: d = next((DATE.search(c["text"]).group(0) for c in cells if DATE.search(c["text"]) and "leave" not in c["cls"].lower()), "")
        out.append({"pseudo": pseudo, "path": idc["href"], "position": pos, "join": d, "section": r["section"]})
    return out

def kind_of(m):
    k = cp.guess_type(m["position"])
    if k == "player" and re.search(r"coach", m["section"] or "", re.I): return "coach"
    if k == "player" and re.search(r"staff|management|organi[sz]ation", m["section"] or "", re.I): return "staff"
    return k

def fetch_team_html(wiki, title, ua, get):
    q = urllib.parse.urlencode({"action": "parse", "page": title, "prop": "text", "redirects": "1", "format": "json", "formatversion": "2"})
    r = get(f"https://liquipedia.net/{wiki}/api.php?{q}", {"User-Agent": ua}, 30.5)
    if "parse" not in r: sys.exit(f"Page introuvable : {wiki}/{title}")
    return r["parse"]["title"], r["parse"]["text"]

def diagnose(html, wiki, title, slug, ua, get):
    """Appelée quand aucun joueur n'est lu : affiche la structure de la page pour pouvoir adapter la lecture, et garde le HTML brut."""
    import collections
    d = os.path.join(lib.ROOT, "proposals", "roster"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"debug-{slug}.html"), "w", encoding="utf-8") as f: f.write(html)
    print("\n--- DIAGNOSTIC (structure de la page, pour adapter la lecture) ---")
    print("taille du HTML :", len(html), "caractères")
    print("titres :", " | ".join(re.sub(r"<[^>]+>|\[edit\]", "", h).strip() for h in re.findall(r"<h[1-4][^>]*>(.*?)</h[1-4]>", html, re.S))[:25] or "aucun")
    tc = collections.Counter(c for cl in re.findall(r"<table[^>]*class=\"([^\"]*)\"", html) for c in [cl.strip()])
    print("tableaux (classes) :", dict(tc.most_common(8)) or "aucun")
    dc = collections.Counter(t for cl in re.findall(r"<div[^>]*class=\"([^\"]*)\"", html) for t in cl.split() if re.search(r"roster|table2|player|member|team-card|card", t, re.I))
    print("blocs div (classes utiles) :", dict(dc.most_common(12)) or "aucun")
    links = re.findall(r'href="(/%s/[^":#?]+)"' % re.escape(wiki), html)
    print(f"liens internes /{wiki}/… : {len(links)} ; exemples :", ", ".join(dict.fromkeys(links[:30]))[:400])
    try:
        _, text = fetch_wikitext(wiki, title, ua, get)
        tpl = collections.Counter(m.strip() for m in re.findall(r"\{\{\s*([^|{}\n]{2,40})", text))
        print("modèles du wikicode :", dict(tpl.most_common(15)))
    except BaseException as e: print("wikicode non lu :", str(e)[:100])
    print("--- fin du diagnostic ---")

SITE_GAME = {"valorant": "valorant", "call-of-duty": "call-of-duty", "fortnite": "fortnite", "call-of-duty-warzone": "warzone",
             "teamfight-tactics": "teamfight-tactics", "valorant-game-changers": "valorant-game-changers", "fighting-games": "fighting-games"}

def official_members(slug, scan_fn=None):
    """Membres affichés sur gentlemates.com pour ce jeu, ou None si le site n'a pas de page pour ce jeu / lecture impossible."""
    g = SITE_GAME.get(slug)
    if not g: return None
    if scan_fn is None:
        from check_official_rosters import scan as scan_fn
    r = scan_fn([g]).get(g, {})
    if r.get("status") != "ok" or not r.get("members"): print(f"Site officiel : lecture impossible ({r.get('status')}) -> Liquipedia seule"); return None
    out = []
    for m in r["members"]:
        ctx = " ".join([m.get("kind", ""), m.get("section", "")] + m.get("text", []))
        k = "coach" if re.search(r"coach", ctx, re.I) else ("staff" if re.search(r"staff|manager|management|analyst|director", ctx, re.I) else "player")
        out.append({"pseudo": cp_pseudo(m), "path": "", "position": "", "join": "", "section": m.get("section", ""), "kind": k})
    return out

def cp_pseudo(m):
    a = (m.get("alt") or "").strip()
    return a if a and lib.norm(a) else m["slug"]

def align_official(lp, off):
    """Rapproche les pseudos du site officiel de ceux de Liquipedia quand ils ne diffèrent que par un suffixe
    (« Double » / « Double61 »). Un seul rapprochement possible par membre, 4 caractères minimum. Retourne (off, notes)."""
    if not off: return off, []
    lpn = {lib.norm(m["pseudo"]): m["pseudo"] for m in lp}; out, notes = [], []
    for m in off:
        n = lib.norm(m["pseudo"])
        if n in lpn: out.append(m); continue
        cand = [v for k, v in lpn.items() if min(len(k), len(n)) >= 4 and (k.startswith(n) or n.startswith(k))]
        if len(cand) == 1: notes.append(f"« {m['pseudo']} » (site officiel) rapproché de « {cand[0]} » (Liquipedia)"); out.append({**m, "pseudo": cand[0]})
        else: out.append(m)
    return out, notes

def compare(lp, off, persons, games, slug, accept=()):
    """lp / off : listes de membres (off = None si le site officiel n'est pas disponible).
    Retourne arrivals (à appliquer), pending (une seule source sur deux : à valider), departures, conflicts, unchecked."""
    d = games["data"][slug]; lists = {"player": "players", "coach": "coaches", "staff": "staff"}
    wiki_ids = {k: list(d.get(v, [])) for k, v in lists.items()}; all_wiki = {i for v in wiki_ids.values() for i in v}
    by_norm = {lib.norm(p["pseudo"]): p["id"] for p in persons.values()}
    for p in persons.values():
        for x in p.get("aliases", []): by_norm.setdefault(lib.norm(x), p["id"])   # autres noms d'un profil fusionné
    accept = {lib.norm(x) for x in accept if x}
    seen = {}
    for src, ms in (("liquipedia", lp), ("officiel", off or [])):
        for m in ms:
            e = seen.setdefault(lib.norm(m["pseudo"]), {**m, "kind": kind_of(m) if src == "liquipedia" else m["kind"], "sources": []}); e["sources"].append(src)
            if src == "liquipedia": e.update(path=m["path"], position=m["position"], join=m["join"], kind=kind_of(m))
    both = off is not None; arrivals, pending = [], []
    for n, e in seen.items():
        pid = by_norm.get(n)
        if pid and pid in wiki_ids[e["kind"]]: continue
        e["existing_id"] = pid or ""
        ok = (not both) or len(e["sources"]) == 2 or n in accept
        (arrivals if ok else pending).append(e)
    in_lp = {by_norm.get(lib.norm(m["pseudo"])) for m in lp}; in_off = {by_norm.get(lib.norm(m["pseudo"])) for m in (off or [])}
    departures, conflicts = [], []
    for k in ("player", "coach"):
        for pid in wiki_ids[k]:
            if pid not in persons: continue
            x = {"id": pid, "pseudo": persons[pid]["pseudo"], "kind": k}
            if pid not in in_lp and (not both or pid not in in_off): departures.append(x)
            elif both and ((pid in in_lp) != (pid in in_off)): conflicts.append({**x, "liquipedia": pid in in_lp, "officiel": pid in in_off})
    unchecked = [persons[i]["pseudo"] for i in wiki_ids["staff"] if i in persons and i not in in_lp and (not both or i not in in_off)]
    return arrivals, pending, departures, conflicts, unchecked

def depart(pid, slug, gname, kind, leave, persons, games):
    p = persons[pid]; d = games["data"][slug]
    for h in p["hist"]:
        if h[0] == gname and h[6] == "current": h[5] = leave or h[5]; h[6] = "former"
    if not any(h[6] == "current" for h in p["hist"]): p["status"] = "Ancien"
    lst = d.get(cp.LIST_OF[kind], [])
    if pid in lst: lst.remove(pid)
    fm = d.setdefault("former", [])
    if pid not in fm: fm.append(pid)

def run(a, get=lib.http_json, scan_fn=None):
    ua = lib.user_agent() if get is lib.http_json else "test"
    m = re.match(r"https?://liquipedia\.net/([^/]+)/(.+?)(?:[?#].*)?$", a.team_url.strip())
    if not m: sys.exit("Adresse invalide : https://liquipedia.net/<wiki>/<Page_de_l_équipe> attendu.")
    wiki, title = m.group(1), urllib.parse.unquote(m.group(2))
    persons, games = lib.load("persons"), lib.load("games")
    slug = a.game if a.game != "auto" else cp.WIKI2SLUG.get(wiki)
    if not slug or slug not in games["data"]: sys.exit(f"jeu inconnu pour le wiki « {wiki} » : préciser --game")
    gname = next(g[1] for g in games["games"] if g[0] == slug)
    real_title, html = fetch_team_html(wiki, title, ua, get)
    lp = parse_members(html)
    print(f"Liquipedia — {real_title} : {len(lp)} membre(s) actuel(s) :")
    for x in lp: print(f"   · {x['pseudo']:<18} {x['position'] or '?':<16} arrivée {x['join'] or '?':<11} [{kind_of(x)}] section « {x['section']} »")
    if not any(kind_of(x) == "player" for x in lp): diagnose(html, wiki, title, slug, ua, get); sys.exit("Aucun joueur lu sur la page Liquipedia : rien n'est modifié (structure non comprise). Envoyer l'adresse pour adaptation.")
    off = official_members(slug, scan_fn) if a.official else None
    if off is not None:
        print(f"Site officiel : {len(off)} membre(s) :")
        for x in off: print(f"   · {x['pseudo']:<18} [{x['kind']}] {x['section']}")
    elif a.official and slug not in SITE_GAME: print("Site officiel : pas de page pour ce jeu -> Liquipedia seule")
    off, notes = align_official(lp, off)
    for n in notes: print("Rapprochement :", n)
    arrivals, pending, departures, conflicts, unchecked = compare(lp, off, persons, games, slug, a.accept.split(","))
    tag = lambda x: f"{x['pseudo']} [{x['kind']}{', fiche existante' if x['existing_id'] else ''}; {'+'.join(x['sources'])}]"
    print(f"\n== {gname} ==\nArrivées confirmées ({len(arrivals)}) : " + (", ".join(map(tag, arrivals)) or "aucune"))
    if pending: print(f"À valider — vu sur une seule source ({len(pending)}) : " + ", ".join(map(tag, pending)) + "  (les ajouter via « accept_pseudos »)")
    print(f"Départs probables ({len(departures)}) : " + (", ".join(f"{x['pseudo']} [{x['kind']}]" for x in departures) or "aucun"))
    if conflicts: print("Sources en désaccord, rien n'est changé : " + ", ".join(f"{x['pseudo']} (Liquipedia {'oui' if x['liquipedia'] else 'non'}, officiel {'oui' if x['officiel'] else 'non'})" for x in conflicts))
    if unchecked: print("Staff du wiki non listé (non touché) : " + ", ".join(unchecked))
    d = os.path.join(lib.ROOT, "proposals", "roster"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, slug + ".json"), "w", encoding="utf-8") as f:
        json.dump({"page": real_title, "game": slug, "liquipedia": lp, "officiel": off, "arrivals": arrivals, "pending": pending, "departures": departures, "conflicts": conflicts, "staff_non_verifie": unchecked}, f, ensure_ascii=False, indent=2); f.write("\n")
    created = []
    if a.apply:
        for x in arrivals:
            url = f"https://liquipedia.net{x['path']}" if x.get("path") else f"https://liquipedia.net/{wiki}/{urllib.parse.quote(x['pseudo'].replace(' ', '_'))}"
            args = argparse.Namespace(urls=url, game=slug, type=x["kind"], role=cp.default_label(x["kind"], x.get("position", "")), team="", join=x.get("join", ""), attach=True)
            pers, gms, flags = lib.load("persons"), lib.load("games"), lib.load("flags")["svg"]
            try: r = cp.add_one(url, args, pers, gms, flags, get)
            except SystemExit as e: r = {"ok": False, "msg": str(e)}
            if r["ok"]: lib.save("persons", pers); lib.save("games", gms); created.append(r["id"]); print("✔ arrivée :", r["pseudo"], f"({r['id']})", "".join("\n    ⚠ " + w for w in r.get("warn", [])))
            else: print("✘ arrivée", x["pseudo"], ":", r["msg"])
        if a.departures and departures:
            persons, games = lib.load("persons"), lib.load("games")
            for x in departures: depart(x["id"], slug, gname, x["kind"], a.leave_date, persons, games); print("✔ départ :", x["pseudo"], "-> anciens", f"(fin {a.leave_date})" if a.leave_date else "(date de fin vide)")
            lib.save("persons", persons); lib.save("games", games)
        elif departures: print("Départs NON appliqués (case « departures » décochée).")
    else: print("\nMode rapport : aucune donnée modifiée.")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f: f.write(f"ids={','.join(created)}\n")
    return {"arrivals": arrivals, "pending": pending, "departures": departures, "conflicts": conflicts, "created": created}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("team_url"); ap.add_argument("--game", default="auto")
    ap.add_argument("--official", action="store_true", help="croiser avec gentlemates.com (Chromium requis)")
    ap.add_argument("--accept", default="", help="pseudos vus sur une seule source à ajouter quand même (séparés par des virgules)")
    ap.add_argument("--apply", action="store_true"); ap.add_argument("--departures", action="store_true"); ap.add_argument("--leave-date", default="")
    a = ap.parse_args()
    if a.leave_date and not re.match(r"^\d{4}-\d{2}-\d{2}$", a.leave_date): sys.exit("--leave-date : AAAA-MM-JJ attendu")
    run(a)
