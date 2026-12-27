#!/usr/bin/env python3
"""Tournois à venir ou en cours (jeux absents de PandaScore) -> data/matches.json > auto.
Méthode, API MediaWiki uniquement : pages qui citent nos joueurs / équipes (backlinks), puis lecture de
leur wikicode ; on ne garde que les tournois non terminés où le nom apparaît hors de l'infobox.
Réglage : data/sources.json > matches.liquipedia. Une section illisible garde ses anciennes entrées."""
import os, re, sys, datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from lib import load, save
import liquipedia as lq
from fetch_tournament import template_block, field

PARIS = ZoneInfo("Europe/Paris")

def targets(slug, G, P):
    """(wiki, {titre de page: nom affiché})"""
    d = G["data"][slug]; wiki = None; out = {}
    for label, url in d.get("src", []):
        try: w, title = lq.parse_url(url)
        except lq.LqError: continue
        wiki = wiki or w
        if w == wiki: out[title.replace("_", " ")] = re.sub(r"^Liquipedia — .*", "Gentle Mates", label)
    for pid in d.get("players", []):
        links = []
        for _, url in P.get(pid, {}).get("lq", []):
            try: links.append(lq.parse_url(url))
            except lq.LqError: pass
        title = next((t for w, t in links if w == wiki), None)
        if title: out[title.replace("_", " ")] = P[pid]["pseudo"]
        else: print(f"  {slug} : pas de lien Liquipedia pour « {pid} »")
    return wiki, out

def backlinks(client, wiki, title):
    found, cont = [], {}
    while True:
        r, _ = client.api(wiki, {"action": "query", "list": "backlinks", "bltitle": title, "blnamespace": "0",
                                 "bllimit": "250", "blredirect": "1", **cont}, 2.1)
        for b in r.get("query", {}).get("backlinks", []):
            found += [b["title"]] + [x["title"] for x in b.get("redirlinks", [])]
        cont = r.get("continue")
        if not cont: return found

def entry(wiki, title, text, names, slug, game, today):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    t = lq.parse_tournament(text)
    end = t.get("end") or t.get("start"); start = t.get("start") or end
    if not end or end < today: return None
    ib = template_block(text, r"Infobox\s+league"); body = text.replace(ib, "")
    here = sorted({n for page, n in names.items()
                   if re.search(r"[|=\[]\s*" + re.escape(page).replace(r"\ ", "[ _]") + r"\s*(?=[|}\]\n])", body, re.I)})
    if not here: return None
    iso = lambda day, h, m: datetime.datetime.fromisoformat(day).replace(hour=h, minute=m, tzinfo=PARIS).isoformat()
    return {"id": f"liquipedia:{slug}:{title}", "source": "liquipedia", "game": game, "slug": slug, "teams": here,
            "start": iso(start, 0, 0), "end": iso(end, 23, 59), "allday": True,
            "comp": lq.clean(field(ib, "name")) or title, "url": lq.page_url(wiki, title)}

def run(client, today=None):
    cfg = load("sources")["matches"].get("liquipedia", {})
    if not cfg.get("enabled"): print("Calendrier Liquipedia désactivé"); return False
    today = today or datetime.datetime.now(PARIS).date().isoformat()
    G, P, M = load("games"), load("persons"), load("matches")
    games = {g[0]: g[1] for g in G["games"]}; fresh, done, failed = [], set(), 0
    for slug in cfg["jeux"]:
        try:
            wiki, names = targets(slug, G, P)
            titles = [x for page in names for x in backlinks(client, wiki, page)]
            texts = client.wikitexts(wiki, titles) if titles else {}
            found = [e for title, text in texts.items() if (e := entry(wiki, title, text, names, slug, games[slug], today))]
        except lq.LqError as err:
            print(f"  {slug} : {err}"); failed += 1; continue
        print(f"  {slug} : {len(found)} tournoi(s)"); fresh += found; done.add(slug)
    if cfg["jeux"] and failed == len(cfg["jeux"]): sys.exit("Aucune section lue : calendrier inchangé.")
    keep = [m for m in M["auto"] if not (m.get("source") == "liquipedia" and m.get("slug") in done)]
    M["auto"] = sorted(keep + fresh, key=lambda m: m["start"])
    return save("matches", M)

if __name__ == "__main__":
    print("modifié" if run(lq.Client()) else "aucun changement")
