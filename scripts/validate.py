#!/usr/bin/env python3
"""Valide les données du site. Code de sortie 1 s'il y a une erreur (utilisé par la CI avant toute publication)."""
import json, os, re, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(__file__))
from lib import ROOT, DATA, load, norm
errors, warns = [], []
E = lambda m: errors.append(m); W = lambda m: warns.append(m)
FILES = ["site","persons","games","matches","news","videos","media","club","sponsors","logos","flags","timeline"]
D = {}
for f in FILES:
    p = os.path.join(DATA, f + ".json")
    try:
        with open(p, encoding="utf-8") as fh: D[f] = json.load(fh)
    except Exception as e: E(f"data/{f}.json illisible : {e}")
for f in sorted(os.listdir(DATA)):
    if f.endswith(".json") and f[:-5] not in FILES:
        try: json.load(open(os.path.join(DATA, f), encoding="utf-8"))
        except Exception as e: E(f"data/{f} illisible : {e}")
if errors: print("\n".join("ERREUR " + e for e in errors)); sys.exit(1)

# 0. aucune image embarquée dans les données
for f, v in D.items():
    if re.search(r"data:[a-z]+/[a-z0-9.+-]+;base64|[A-Za-z0-9+/]{400,}", json.dumps(v)): E(f"data/{f}.json contient une image/ressource Base64 (interdit : utiliser un fichier dans images/)")

exists = lambda p: bool(p) and os.path.isfile(os.path.join(ROOT, p))
def chk_path(p, where, prefix):
    if not p: return
    if not p.startswith(prefix): E(f"{where} : chemin « {p} » doit commencer par {prefix}")
    elif ".." in p: E(f"{where} : chemin interdit « {p} »")
    elif not exists(p): E(f"{where} : fichier introuvable « {p} »")

# 1. personnes
P = D["persons"]; seen = {}
for k, p in P.items():
    if p.get("id") != k: E(f"persons[{k}] : id « {p.get('id')} » différent de la clé")
    for f in ("pseudo","type","status","games","hist"):
        if f not in p: E(f"persons[{k}] : champ « {f} » manquant")
    if p.get("type") not in ("player","coach","staff"): E(f"persons[{k}] : type « {p.get('type')} » invalide (player|coach|staff)")
    if p.get("status") not in ("Actuel","Ancien"): E(f"persons[{k}] : status « {p.get('status')} » invalide (Actuel|Ancien)")
    if p.get("join") and not re.match(r"^\d{4}(-\d\d(-\d\d)?)?$", p["join"]): W(f"persons[{k}] : date d'arrivée « {p['join']} » non ISO")
    for h in p.get("hist", []):
        if len(h) == 8 and h[6] not in ("current","former","inactive"): E(f"persons[{k}] : hist[6] « {h[6]} » invalide (current|former|inactive)")
        if len(h) != 8: E(f"persons[{k}] : entrée hist de longueur {len(h)} (attendu 8)")
        for d in (h[4], h[5]) if len(h) == 8 else []:
            if d and not re.match(r"^\d{4}(-\d\d(-\d\d)?)?$", d): W(f"persons[{k}] : date hist « {d} » non ISO")
    for lq in p.get("lq", []):
        if not str(lq[1]).startswith("https://liquipedia.net/"): W(f"persons[{k}] : lien Liquipedia suspect « {lq[1]} »")
    for c in p.get("career", []):
        if not (c.get("k") in ("titles","results","awards") and c.get("g") and c.get("c")): E(f"persons[{k}] : ligne « career » invalide")
    ks = [(c.get("g"), c.get("k"), c.get("d"), c.get("c"), c.get("p"), c.get("a")) for c in p.get("career", [])]
    if len(ks) != len(set(ks)): E(f"persons[{k}] : doublon dans « career »")
    for x in p.get("ext", []):
        if not (x.get("g") and x.get("team")): E(f"persons[{k}] : ligne « ext » invalide")
    chk_path(p.get("photo", ""), f"persons[{k}].photo", "images/players/")
    key = norm(p.get("pseudo")) + "|" + norm(p.get("real"))
    if key in seen: E(f"doublon probable : {k} et {seen[key]} (même pseudo et même nom)")
    seen[key] = k
if not re.match(r"^[a-z0-9-]+$", "".join(P)) and any(not re.match(r"^[a-z0-9-]+$", k) for k in P): W("ids de personnes : privilégier [a-z0-9-]")

# 2. jeux
G = D["games"]; slugs = {g[0] for g in G["games"]} | {g[0] for g in G["fighting_games_subgames"]} | {G["fighting_games_category"][0]}
for s, d in G["data"].items():
    if s not in slugs: E(f"games.data[{s}] : jeu absent de la liste « games »")
    for lst in ("players","inactive","coaches","staff","former"):
        for pid in d.get(lst, []):
            if pid not in P: E(f"games.data[{s}].{lst} : personne inconnue « {pid} »")
    for kind in ("titles","results","awards"):
        for i, r in enumerate(d.get(kind, [])):
            if kind != "awards" and r.get("d") and not re.match(r"^\d{4}(-\d\d(-\d\d)?)?$", r["d"]): W(f"games.data[{s}].{kind}[{i}] : date « {r['d']} » non ISO")
        for r in d.get(kind, []):
            for pid in r.get("ids", []):
                if pid not in P: E(f"games.data[{s}].{kind} : personne inconnue « {pid} »")
        ks = [(r.get("d"), r.get("c"), r.get("a"), r.get("p"), r.get("pl")) for r in d.get(kind, [])]
        if len(ks) != len(set(map(str, ks))): W(f"games.data[{s}].{kind} : doublons (date, compétition, placement)")
for s in [g[0] for g in G["games"]]:
    if s not in G["data"]: W(f"jeu « {s} » sans entrée dans games.data")

# 3. logos
for k, p in D["logos"]["games"].items(): chk_path(p, f"logos.games[{k}]", "images/logos/games/")
for k, v in D["logos"]["sponsors"].items(): chk_path(v.get("file"), f"logos.sponsors[{k}]", "images/logos/sponsors/")
for k, p in D["site"]["assets"].items(): chk_path(p, f"site.assets[{k}]", "images/other/")
for k, p in D["site"]["hero"]["layers"].items(): chk_path(p, f"site.hero.layers[{k}]", "images/other/")
for k, pid in D["site"]["hero"]["ids"].items():
    if pid not in P: E(f"site.hero.ids[{k}] : personne inconnue « {pid} »")

# 4. matchs / actualités / vidéos / médias
M = D["matches"]; ids = set()
for lst in ("manual","auto"):
    for i, m in enumerate(M[lst]):
        mid = m.get("id") or f"{lst}-{m.get('start')}-{'-'.join(m.get('teams', []))}"
        if mid in ids: E(f"matches.{lst}[{i}] : doublon « {mid} »")
        ids.add(mid)
        try: datetime.fromisoformat(m["start"].replace("Z", "+00:00"))
        except Exception: E(f"matches.{lst}[{i}] : « start » invalide (ISO 8601 avec fuseau, ex. 2026-11-05T18:00:00+01:00)")
        if lst == "auto" and not (m.get("id") and m.get("source")): E(f"matches.auto[{i}] : « id » et « source » obligatoires")
        if not m.get("teams") or len(m["teams"]) < 2: W(f"matches.{lst}[{i}] : adversaire à confirmer")
for name, key in (("news","url"),("news","id"),("videos","id")):
    vals = [x.get(key) for x in D[name] if x.get(key)]
    if len(vals) != len(set(vals)): E(f"data/{name}.json : doublons sur « {key} »")
    for i, x in enumerate(D[name]):
        if not x.get("title"): E(f"{name}[{i}] : « title » manquant")
        if x.get("img"): chk_path(x["img"], f"{name}[{i}].img", "images/")
        if name == "news" and x.get("text"):
            if not x.get("id") or not re.fullmatch(r"[a-z0-9-]+", x["id"]): E(f"news[{i}] : « id » obligatoire (lettres minuscules, chiffres, tirets) pour une actualité avec article")
            if not x.get("img"): W(f"news[{i}] : pas d'image")
            if not (isinstance(x["text"], list) and all(isinstance(t, str) and t.strip() for t in x["text"])): E(f"news[{i}].text : liste de paragraphes (texte non vide) attendue")
for i, x in enumerate(D["media"]): chk_path(x.get("src"), f"media[{i}].src", "images/")

# 5. images : poids
for f in os.listdir(os.path.join(ROOT, "images/players")):
    p = os.path.join(ROOT, "images/players", f)
    if os.path.getsize(p) > 300_000: W(f"images/players/{f} : {os.path.getsize(p)//1024} Ko (> 300 Ko, lancer scripts/optimize_images.py)")
    if f.endswith(".webp") and f[:-5] not in P and f != ".gitkeep" and not any(q.get("photo") == f"images/players/{f}" for q in P.values()): W(f"images/players/{f} : aucune fiche correspondante")

print(f"{len(P)} personnes · {len([k for k in G['data']])} jeux · {len(M['manual'])+len(M['auto'])} matchs · {len(D['news'])} actus · {len(D['videos'])} vidéos")
for w in warns: print("AVERTISSEMENT", w)
for e in errors: print("ERREUR", e)
print("OK" if not errors else f"{len(errors)} erreur(s)"); sys.exit(1 if errors else 0)
