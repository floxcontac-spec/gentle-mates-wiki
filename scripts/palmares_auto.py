#!/usr/bin/env python3
"""Mise à jour quotidienne du palmarès de chaque jeu depuis Liquipedia.

  palmares_auto.py [--jeux "valorant, fortnite"] [--depuis AAAA-MM-JJ|tout] [--douteux] [--essai]

Sans --douteux : applique les éléments SÛRS (nouveaux, ou qui complètent un champ vide).
Avec --douteux : applique les éléments DOUTEUX (conflit, incertitude, date future), destinés à une Pull Request.
--jeux         : un ou plusieurs jeux séparés par des virgules (vide = tous).
--essai        : montre le résultat sans rien écrire."""
import argparse, hashlib, json, os, sys
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
import lib, liquipedia as lq, import_liquipedia as il

def since_of(arg, default):
    v = (arg or "").strip().lower()
    if v == "tout": return ""
    v = v or (default or "").strip()
    if v:
        try: date.fromisoformat(v)
        except ValueError: il.die(f"date « {v} » invalide (AAAA-MM-JJ, « tout » ou vide)")
    return v

ALIAS = {"cs": "counter-strike", "cs2": "counter-strike", "lol": "league-of-legends", "tft": "teamfight-tactics", "rl": "rocket-league",
         "cod": "call-of-duty", "warzone": "call-of-duty-warzone", "academy": "call-of-duty-academy", "gc": "valorant-game-changers", "aoe": "age-of-empires-iv",
         "fg": "fighting-games", "2xko": "fighting-games"}

def games_of(text, G):
    """« valorant, Rocket League, cod » → slugs. Vide ou « tous » → [] (= tous les jeux)."""
    names = {lib.norm(s): s for s in G["data"]}
    names.update({lib.norm(g[1]): g[0] for g in G["games"] if g[0] in G["data"]})
    names.update({k: v for k, v in ALIAS.items() if v in G["data"]})
    out, bad = [], []
    for word in (x.strip() for x in (text or "").split(",")):
        if not word or word.lower() == "tous": continue
        slug = names.get(lib.norm(word))
        if not slug: bad.append(word)
        elif slug not in out: out.append(slug)
    if bad: il.die(f"jeu(x) inconnu(s) : {', '.join(bad)}. Choix possibles : {', '.join(G['data'])}")
    return out

def row_of(it):
    """(jeu, ligne) concernés par un élément."""
    op = it["op"]
    return (op["target"][1], op["entry"]) if op["do"] == "add" else (op["ref"][1], op["ref"][4])

def code(it):
    """Code stable d'un tournoi, à copier dans « ignorer » pour le refuser définitivement."""
    slug, r = row_of(it)
    k = [slug, it["cat"], r.get("d"), r.get("c"), r.get("p"), r.get("a")]
    return hashlib.sha1(json.dumps(k, ensure_ascii=False).encode()).hexdigest()[:8]

def split(items, ignored=(), today=None):
    today = today or date.today().isoformat()
    safe, doubt = [], []
    for it in items:
        if it["status"] == "doublon" or code(it) in ignored: continue
        future = str(row_of(it)[1].get("d") or "") > today
        (doubt if future or it["status"] in ("conflit", "incertain") else safe).append(it)
    return safe, doubt

def collect(client, G, slugs, since):
    items, warn = [], []
    for slug in slugs:
        try: found, w = il.collect_game(client, G, slug, since=since)
        except (lq.LqError, SystemExit) as e: warn.append(f"{slug} : {e}"); continue
        items += il.unique(found); warn += [f"{slug} : {x}" for x in w]
    return items, warn

def report(chosen, warn, since, doubtful, dry, waiting=0):
    head = "Cas douteux à vérifier" if doubtful else ("Essai à blanc" if dry else "Publication automatique")
    L = [f"## Palmarès — {head}", f"Tournois lus : {'depuis le ' + since if since else 'tous'}. {len(chosen)} élément(s)."]
    if doubtful:
        L.append("**Fusionner accepte TOUTES les lignes ci-dessous.** Pour en refuser une, ajouter son code dans "
                 "`data/sources.json > palmares > ignorer` (sur `main`), puis relancer le workflow.")
    if waiting: L.append(f"{waiting} cas douteux non publié(s) (voir la Pull Request).")
    if chosen:
        L += ["", "| Code | Jeu | État | Information | Source |", "|---|---|---|---|---|"]
        L += [f"| `{code(i)}` | {row_of(i)[0]} | {il.MARK[i['status']]} | {i['label'].replace('|', '/')} | [page]({i['source']}) |" for i in chosen]
    if warn: L += ["", "### Introuvable ou à vérifier"] + [f"- {w}" for w in dict.fromkeys(warn)]
    L += ["", "Source : Liquipedia (CC BY-SA 3.0)."]
    return "\n".join(L)

def main(argv=None, client=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jeux", default=""); ap.add_argument("--depuis", default="")
    ap.add_argument("--douteux", action="store_true"); ap.add_argument("--essai", action="store_true")
    a = ap.parse_args(argv)
    conf = lib.load("sources").get("palmares", {})
    since = since_of(a.depuis, conf.get("depuis", ""))
    P, G = lib.load("persons"), lib.load("games")
    chosen_games = games_of(a.jeux, G)
    slugs = chosen_games or [s for s, d in G["data"].items() if d.get("src")]
    if os.environ.get("GITHUB_OUTPUT"):          # nom de la branche des cas douteux
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"branche={'-'.join(chosen_games) or 'tous'}\n")
    client = client or lq.Client()
    read, html = [], client.html
    def counted(*args):
        r = html(*args); read.append(1); return r
    client.html = counted
    items, warn = collect(client, G, slugs, since)
    if not read:
        il.die("aucune page Liquipedia lue : rien n'est modifié.\n- " + "\n- ".join(warn))
    safe, doubt = split(items, set(conf.get("ignorer", [])))
    chosen = doubt if a.douteux else safe
    text = report(chosen, warn, since, a.douteux, a.essai, 0 if a.douteux else len(doubt))
    if a.essai and doubt and not a.douteux:
        text += "\n\n" + report(doubt, [], since, True, True)
    if not a.essai:
        before = json.dumps(G, sort_keys=True)
        il.apply(chosen, P, G)          # les éléments de jeu ne modifient que games.json
        if json.dumps(G, sort_keys=True) != before: lib.save("games", G)
    il.emit(text)
    return safe, doubt

if __name__ == "__main__": main()
