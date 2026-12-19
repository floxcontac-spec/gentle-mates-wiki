#!/usr/bin/env python3
"""Crée la fiche d'une ou plusieurs personnes (joueur, coach, staff) depuis leur page Liquipedia.

Pour chaque URL :
  * lit le wikicode de la page (1 requête / 2 s, gzip, User-Agent identifié : LIQUIPEDIA_USER_AGENT obligatoire) ;
  * extrait pseudo, vrai nom, nationalité, rôle depuis l'Infobox ;
  * ajoute la fiche dans data/persons.json (statut « Actuel », ligne d'historique « current », lien Liquipedia) ;
  * ajoute l'id au roster du jeu dans data/games.json (players / coaches / staff) ;
  * photo : lie images/players/<id>.webp SI ce fichier existe déjà dans le dépôt ; sinon la fiche est créée sans photo
    (la photo du site officiel est alors récupérée par le workflow « Photos du site officiel », qui associe par pseudo).
Jamais : écraser une fiche existante, créer un doublon, copier une image de Liquipedia (droits inconnus).
Une personne déjà présente est signalée et ignorée ; avec --attach, elle est seulement rattachée au jeu demandé.

Usage : python3 scripts/create_person.py "https://liquipedia.net/valorant/Boaster" --game valorant [--type player] [--role "Joueur"] [--join 2026-11-27]"""
import argparse, json, os, re, sys, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
import lib
from fetch_tournament import fetch_wikitext, template_block, field

# wiki Liquipedia -> slug du jeu dans games.json (valorant-game-changers et call-of-duty-warzone : à préciser avec --game)
WIKI2SLUG = {"valorant": "valorant", "callofduty": "call-of-duty", "rocketleague": "rocket-league", "fortnite": "fortnite",
             "teamfighttactics": "teamfight-tactics", "ageofempires": "age-of-empires-iv", "counterstrike": "counter-strike",
             "leagueoflegends": "league-of-legends", "fighters": "fighting-games", "warzone": "call-of-duty-warzone"}
LIST_OF = {"player": "players", "coach": "coaches", "staff": "staff"}

def parse_url(u):
    u = u.strip()
    m = re.match(r"https?://liquipedia\.net/([^/]+)/(.+?)(?:[?#].*)?$", u)
    if not m: sys.exit(f"Adresse invalide : « {u} » (attendu : https://liquipedia.net/<wiki>/<Page>).")
    return m.group(1), urllib.parse.unquote(m.group(2))

def make_id(pseudo):
    s = unicodedata.normalize("NFKD", pseudo).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9-]+", "", s.replace(" ", "-")).strip("-")
    return s or "joueur"

def guess_type(role):
    r = (role or "").lower()
    if "coach" in r: return "coach"
    if re.search(r"manager|analyst|director|staff|head of|creator|streamer", r): return "staff"
    return "player"

def default_label(kind, role):
    if kind == "player": return "Joueur"
    r = (role or "").lower()
    if kind == "coach": return "Head Coach" if "head" in r else ("Assistant Coach" if "assist" in r else "Coach")
    return re.sub(r"\s+", " ", (role or "").strip()).title() or "Staff"

def read_infobox(text):
    ib = template_block(text, r"Infobox\s+(?:player|person)")
    if not ib: return None
    return {"pseudo": field(ib, "id"), "real": field(ib, "romanized_name", "name"), "country": field(ib, "country", "nationality"),
            "role": field(ib, "role", "role2"), "status": field(ib, "status")}

def nationality(country, flags):
    c = (country or "").strip()
    if c in flags: return c, ""
    if c in ("Great Britain", "Northern Ireland", "Wales") and "United Kingdom" in flags: return "United Kingdom", ""
    return c, (f"nationalité « {c} » absente de data/flags.json : le drapeau ne s'affichera pas (à ajouter)" if c else "nationalité non trouvée")

def find_photo(pid, pseudo=""):
    """Photo déjà présente dans images/players/ : nom exact <id>.webp en priorité, sinon même nom sans tenir compte des
    majuscules, du pseudo ou de l'extension (webp, png, jpg). Rien n'est renommé : le chemin réel du fichier est repris."""
    d = os.path.join(lib.ROOT, "images/players")
    if not os.path.isdir(d): return ""
    keys = {lib.norm(pid), lib.norm(pseudo)} - {""}; best = None
    for f in sorted(os.listdir(d)):
        stem, ext = os.path.splitext(f); ext = ext.lower()
        if ext not in (".webp", ".png", ".jpg", ".jpeg") or lib.norm(stem) not in keys: continue
        rank = (f != f"{pid}.webp", ext != ".webp", f)
        if best is None or rank < best[0]: best = (rank, f)
    return f"images/players/{best[1]}" if best else ""

def add_one(url, a, persons, games, flags, get):
    wiki, title = parse_url(url); ua = lib.user_agent() if get is lib.http_json else "test"
    real_title, text = fetch_wikitext(wiki, title, ua, get)
    page_url = f"https://liquipedia.net/{wiki}/{urllib.parse.quote(real_title.replace(' ', '_'), safe='/:_')}"
    info = read_infobox(text)
    if not info or not info["pseudo"]: return {"url": url, "ok": False, "msg": "Infobox joueur introuvable sur cette page (page d'équipe ? voir l'URL d'une personne)"}
    slug = a.game if a.game != "auto" else WIKI2SLUG.get(wiki)
    if not slug or slug not in games["data"]:
        return {"url": url, "ok": False, "msg": f"jeu inconnu pour le wiki « {wiki} » : préciser --game parmi {', '.join(games['data'])}"}
    gname = next((g[1] for g in games["games"] if g[0] == slug), slug)
    kind = a.type if a.type != "auto" else guess_type(info["role"])
    label = a.role or default_label(kind, info["role"])
    pseudo = info["pseudo"]; pid = make_id(pseudo); warn = []
    dup = next((p for p in persons.values() if p["id"] == pid or lib.norm(p["pseudo"]) == lib.norm(pseudo)), None)
    if dup:
        same = not info["real"] or not dup.get("real") or lib.norm(dup["real"]) == lib.norm(info["real"])
        if same:
            if not a.attach: return {"url": url, "ok": False, "id": dup["id"], "msg": f"fiche déjà existante ({dup['id']}) : rien modifié (--attach pour la rattacher au jeu)"}
            return attach(dup, slug, gname, kind, label, a, persons, games)
        pid = f"{pid}-{slug}"; warn.append(f"id « {make_id(pseudo)} » déjà pris par une autre personne : id « {pid} » utilisé")
        if pid in persons: return {"url": url, "ok": False, "msg": f"id « {pid} » déjà pris"}
    nat, w = nationality(info["country"], flags)
    if w: warn.append(w)
    photo = find_photo(pid, pseudo)
    persons[pid] = {"id": pid, "pseudo": pseudo, "real": info["real"], "nat": nat, "type": kind, "status": "Actuel", "join": a.join or "",
                    "games": [gname], "role": label, "hist": [[gname, a.team or "", label, "", a.join or "", "", "current", ""]],
                    "lq": [[gname, page_url]], "bio": "", "stats": [], "photo": photo, "num": ""}
    roster = games["data"][slug].setdefault(LIST_OF[kind], [])
    if pid not in roster: roster.append(pid)
    if not photo: warn.append("pas de photo : lancer « Photos du site officiel » (ou ajouter images/players/%s.webp)" % pid)
    return {"url": url, "ok": True, "id": pid, "pseudo": pseudo, "game": gname, "type": kind, "role": label, "photo": photo, "warn": warn}

def attach(p, slug, gname, kind, label, a, persons, games):
    if gname in p["games"] and p["id"] in games["data"][slug].get(LIST_OF[kind], []):
        return {"url": "", "ok": False, "id": p["id"], "msg": f"déjà dans le roster {gname} : rien modifié"}
    if gname not in p["games"]: p["games"].append(gname)
    p["hist"].append([gname, a.team or "", label, "", a.join or "", "", "current", ""])
    p["status"] = "Actuel"
    d = games["data"][slug]
    if p["id"] in d.get("former", []): d["former"].remove(p["id"])
    roster = d.setdefault(LIST_OF[kind], [])
    if p["id"] not in roster: roster.append(p["id"])
    return {"url": "", "ok": True, "id": p["id"], "pseudo": p["pseudo"], "game": gname, "type": kind, "role": label, "photo": p.get("photo", ""), "warn": ["fiche existante rattachée au jeu"]}

def run(a, get=lib.http_json):
    urls = [u for u in re.split(r"[\s,]+", a.urls) if u]
    if not urls: sys.exit("Aucune adresse fournie.")
    persons, games, flags = lib.load("persons"), lib.load("games"), lib.load("flags")["svg"]
    res = []
    for u in urls:
        try: r = add_one(u, a, persons, games, flags, get)
        except SystemExit as e: r = {"url": u, "ok": False, "msg": str(e)}
        res.append(r)
        print(("✔ " + f"{r['pseudo']} ({r['id']}) -> {r['game']} / {r['type']} / {r['role']}" + (" · photo liée" if r["photo"] else " · sans photo")) if r["ok"]
              else f"✘ {u} : {r['msg']}")
        for w in r.get("warn", []): print("    ⚠", w)
    if any(r["ok"] for r in res): lib.save("persons", persons); lib.save("games", games)
    ids = [r["id"] for r in res if r["ok"]]
    print("ids créés :", ",".join(ids) if ids else "(aucun)")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f: f.write(f"ids={','.join(ids)}\n")
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", help="une ou plusieurs adresses Liquipedia séparées par espaces, virgules ou retours à la ligne")
    ap.add_argument("--game", default="auto", help="slug du jeu dans games.json (auto = d'après le wiki ; obligatoire pour valorant-game-changers et warzone)")
    ap.add_argument("--type", default="auto", choices=["auto", "player", "coach", "staff"])
    ap.add_argument("--role", default="", help="libellé affiché (ex. Joueur, Head Coach). Défaut selon le type.")
    ap.add_argument("--team", default="", help="sous-équipe (ex. Paris Gentle Mates), souvent vide")
    ap.add_argument("--join", default="", help="date d'arrivée AAAA-MM-JJ (vide si inconnue)")
    ap.add_argument("--attach", action="store_true", help="si la fiche existe déjà : la rattacher au jeu (sans rien écraser)")
    a = ap.parse_args()
    if a.join and not re.match(r"^\d{4}-\d{2}-\d{2}$", a.join): sys.exit("--join : format AAAA-MM-JJ attendu")
    run(a)
