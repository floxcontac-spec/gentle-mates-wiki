#!/usr/bin/env python3
"""Importe identité, parcours, palmarès et résultats depuis Liquipedia, avec APERÇU puis sélection.

  import_liquipedia.py profil ID  [--mode apercu|importer] [--selection …] [--remplacer …] [--jeu SLUG] [--page URL]
  import_liquipedia.py jeu SLUG   [--mode …]

--selection : « nouveau » (tout ce qui est nouveau ou complète un vide), des catégories
              (identite, equipes, titres, resultats, distinctions) et/ou des codes de l'aperçu.
--remplacer : codes des CONFLITS à écraser. Sans ce code, une valeur existante n'est jamais modifiée."""
import argparse, copy, hashlib, json, os, re, sys, urllib.parse
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
import lib, regles, edit_person as ep, create_person as cp, liquipedia as lq

CATS = ("identite", "equipes", "titres", "resultats", "distinctions")
MARK = {"nouveau": "🆕 nouveau", "completer": "➕ complète un vide", "conflit": "⚠️ conflit", "incertain": "❓ incertain", "doublon": "✔ déjà présent"}
GM = re.compile(r"gentle\s*mates|(?<![a-z0-9])m8(?![a-z0-9])", re.I)
MAX_TEAMS = 6

def die(m): sys.exit("ERREUR : " + m)

def game_name(G, slug): return ep.game_name(G, slug)

def url_key(u): return urllib.parse.unquote(u or "").lower().rstrip("/").replace(" ", "_")

def day_gap(a, b):
    try: return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)
    except ValueError: return 0 if a == b else 999

def same_event(a, b):
    """Même tournoi : même page ou même nom, ET dates à 3 jours près (une page peut couvrir plusieurs épreuves)."""
    x, y = lq.academy_team(a.get("tm")), lq.academy_team(b.get("tm"))
    if x and y and x != y: return False          # Green et Pink au même tournoi : deux résultats distincts
    named = lib._k(a.get("c")) == lib._k(b.get("c"))
    paged = a.get("u") and url_key(a.get("u")) == url_key(b.get("u"))
    return bool(named or paged) and day_gap(a.get("d", ""), b.get("d", "")) <= 3

def item(cat, status, label, op, source, ret):
    key = cat[0] + hashlib.sha1(json.dumps(op, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:6]
    return {"key": key, "cat": cat, "status": status, "label": label, "op": op, "source": source, "ret": ret}

# ---------------------------------------------------------------- comparaison avec la base
def diff_entry(new, old, pid):
    """Champs vides complétables et champs différents, entre une ligne lue et une ligne enregistrée."""
    fill, conflict = {}, {}
    for f in ("p", "raw", "t", "u", "pr", "s", "o", "a", "pl"):
        a, b = new.get(f, ""), old.get(f, "")
        if a and not b: fill[f] = a
        elif a and b and f in ("p", "pr", "s") and lib.norm(a) != lib.norm(b): conflict[f] = a
    if "to" in new and "to" not in old: fill["to"] = new["to"]
    if pid and pid not in old.get("ids", []): fill["ids"] = old.get("ids", []) + [pid]
    return fill, conflict

def event_item(e, cat, target, existing, source, ret, pid=""):
    """target = ["games", slug, liste] ou ["career", pid]. existing = [(liste, index, ligne)]."""
    aw = cat == "distinctions"
    head = f"{e['d']} · {e['c']} · " + (e["a"] if aw else f"{e['p']}" + (f" · {e['pr']} (gain de l’inscription)" if e.get("pr") else "") + (f" · {e['tm']}" if e.get("tm") else ""))
    same = [x for x in existing if same_event(e, x[2]) and (not aw or lib.norm(x[2].get("a")) == lib.norm(e["a"]))]
    exact = [x for x in same if aw or lib.norm(x[2].get("p")) == lib.norm(e["p"])]
    # une autre place sur une ligne liée à d'autres joueurs = autre inscription, pas une correction
    fix = len(same) == 1 and (target[0] == "career" or not (same[0][2].get("pl") or e.get("tm")))
    probable = [] if same else [x for x in existing if x[2].get("d", "")[:4] == e["d"][:4] and lib.norm(x[2].get("p")) == lib.norm(e.get("p"))
                and (lib._k(x[2].get("c")) == lib._k(e["c"]) or (e.get("u") and url_key(x[2].get("u")) == url_key(e["u"]) and day_gap(x[2].get("d", ""), e["d"]) <= 45))
                and (not aw or lib.norm(x[2].get("a")) == lib.norm(e["a"]))]
    if exact or fix:
        lst, i, old = (exact or same)[0]
        fill, conflict = diff_entry(e, old, pid if target[0] == "games" else "")
        ref = [target[0], target[1], lst, i, {k: old.get(k) for k in ("d", "c", "p", "a")}]
        if conflict:
            txt = ", ".join(f"{k} : « {old.get(k)} » → « {v} »" for k, v in conflict.items())
            return item(cat, "conflit", f"{head} — {txt}", {"do": "patch", "ref": ref, "set": {**fill, **conflict}}, source, ret)
        if fill: return item(cat, "completer", f"{head} — ajoute : {', '.join(fill)}", {"do": "patch", "ref": ref, "set": fill}, source, ret)
        return item(cat, "doublon", head, {"do": "none", "ref": ref}, source, ret)
    status = "incertain" if e.get("incertain") or same or probable else "nouveau"
    if probable: head += f" — doublon possible avec « {probable[0][2].get('c')} » du {probable[0][2].get('d')}"
    if same: head += f" — une autre place ({same[0][2].get('p')}) est déjà enregistrée pour ce tournoi"
    entry = {k: v for k, v in e.items() if k != "incertain"}
    if pid and target[0] == "games": entry["ids"] = [pid]
    return item(cat, status, head, {"do": "add", "target": target, "entry": entry}, source, ret)

def build_entry(r, cat, tm=""):
    if cat == "distinctions": return {k: r.get(k, "") for k in ("d", "t", "c", "a", "u")} | {"pl": ""}
    e = {"d": r["d"], "p": r["p"], "t": r["t"], "c": r["c"], "u": r["u"], "pl": r.get("pl", ""), "pr": r["pr"], "s": r["s"], "o": r["o"], "tm": tm, "raw": r["raw"]}
    for k in ("incertain", "to"):
        if k in r: e[k] = r[k]
    return e

def cat_of(r): return "titres" if r["raw"] == "1st" else "resultats"

def add_details(client, wiki, rows, known, warn):
    """Organisateur, dates, dotation totale : seulement pour les tournois pas encore détaillés (50 pages par requête)."""
    want = {}
    for r in rows:
        if r["u"] and url_key(r["u"]) not in known:
            try: want.setdefault(lq.parse_url(r["u"])[1].split("#")[0], []).append(r)
            except lq.LqError: pass
    if not want: return
    try: texts = client.wikitexts(wiki, list(want))
    except lq.LqError as e: warn.append(f"détails des tournois non lus : {e}"); return
    for title, rs in want.items():
        d = lq.parse_tournament(texts.get(title, ""))
        for r in rs:
            # une page de série couvre plusieurs épreuves : ne reprendre ses détails que si les dates concordent
            if d and (not d.get("end") or day_gap(d["end"], r["d"]) <= 3): r["to"] = d

def add_players(client, wiki, rows, known, team, warn):
    """Joueurs lus sur la page du tournoi, pour les lignes qui n'en ont pas encore."""
    want = {}
    for r in rows:
        if r.get("pl") or not r["u"] or any(e.get("pl") and same_event(r, e) for e in known): continue
        try: w, title = lq.parse_url(r["u"])
        except lq.LqError: continue
        if w == wiki: want.setdefault(title.split("#")[0], []).append(r)
    if not want: return
    try: texts = client.wikitexts(wiki, list(want))
    except lq.LqError as e: warn.append(f"joueurs des tournois non lus : {e}"); return
    for title, rs in want.items():
        text = texts.get(title, ""); pl = lq.parse_lineup(text, team); end = lq.parse_tournament(text).get("end")
        for r in rs:
            if pl and (not end or day_gap(end, r["d"]) <= 3): r["pl"] = pl

def merge_players(rows):
    """Page « Player_Results » : une ligne par joueur pour un même résultat, à réunir."""
    out = {}
    for r in rows:
        k = (r["d"], r["c"], r["p"], r["u"])
        if k not in out: out[k] = dict(r); continue
        names = [n for x in (out[k], r) for n in x.get("pl", "").split(", ") if n]
        if names: out[k]["pl"] = ", ".join(dict.fromkeys(names))
    return list(out.values())

def after(r, since):
    """Date du tournoi à partir de « since » (dates partielles comparées sur leur longueur). '' = tout."""
    return not since or r["d"] >= since[:len(r["d"])]

# ---------------------------------------------------------------- collecte
def read_page(client, wiki, title, warn, results_page=True):
    """(résultats, distinctions, source, date) depuis <page>/Results, sinon la page elle-même."""
    subpages = (["/Player_Results"] if wiki == "fortnite" else []) + ["/Results"]
    for t in ([title + s for s in subpages] if results_page else []) + [title]:
        try: real, html, ret = client.html(wiki, t)
        except lq.LqError as e:
            if t == title: warn.append(f"{title} : {e}")
            continue
        res, aw = lq.parse_results(html, wiki)
        if res or aw: return res, aw, lq.page_url(wiki, real), ret
    return [], [], lq.page_url(wiki, title), date.today().isoformat()

def collect_profile(client, P, G, flags, pid, slug="", page="", cats=CATS):
    p = ep.person(P, pid); warn, items = [], []
    links = [l for l in p.get("lq", []) if not slug or l[0] == game_name(G, slug)]
    if page: links = [[game_name(G, slug) if slug else (p["games"] or [""])[0], page]]
    if not links: die(f"{pid} n'a pas de lien Liquipedia" + (f" pour {slug}" if slug else "") + " : indiquer l'adresse dans « page »")
    names = {g[1]: g[0] for g in G["games"] + G["fighting_games_subgames"]}
    for gname, url in links:
        gslug = slug or names.get(gname) or cp.WIKI2SLUG.get(lq.parse_url(url)[0])
        if gslug not in G["data"]: warn.append(f"{gname} : jeu inconnu, lien ignoré"); continue
        wiki, title = lq.parse_url(url)
        real, html, ret = client.html(wiki, title)
        src = lq.page_url(wiki, real)
        text = client.wikitexts(wiki, [real]).get(real, "")
        ident = lq.parse_identity(text)
        if not ident: warn.append(f"{src} : pas une page de personne (infobox absente) — ignorée"); continue
        known = {lib.norm(x) for x in [p["pseudo"], pid] + p.get("aliases", [])}
        if lib.norm(ident["pseudo"]) not in known and not (p.get("real") and lib._k(p["real"]) == lib._k(ident["real"])):
            die(f"la page {src} décrit « {ident['pseudo']} » ({ident['real'] or 'nom inconnu'}), pas « {p['pseudo']} » : rien n'est importé")
        if p.get("real") and ident["real"] and lib._k(p["real"]) != lib._k(ident["real"]):
            warn.append(f"nom réel différent (fiche « {p['real']} », Liquipedia « {ident['real']} ») : vérifier qu'il s'agit de la bonne personne")
        if "identite" in cats:
            nat = cp.nationality(ident["country"], flags)[0]
            for f, label, v in (("real", "nom réel", ident["real"]), ("born", "date de naissance", ident["born"]), ("nat", "nationalité", nat if nat in flags else "")):
                if not v: warn.append(f"{label} : non trouvé sur la page"); continue
                old = p.get(f, "")
                st = "nouveau" if not old else ("doublon" if lib._k(old) == lib._k(v) else "conflit")
                items.append(item("identite", st, f"{label} : " + (f"« {old} » → « {v} »" if st == "conflit" else v), {"do": "field", "pid": pid, "field": f, "value": v}, src, ret))
        hist = lq.parse_history(html, text)
        if "equipes" in cats:
            if not hist: warn.append(f"{gname} : aucun historique d'équipes lisible sur la page")
            items += team_items(p, gname, hist, src, ret)
        if not {"titres", "resultats", "distinctions"} & set(cats): continue
        res, aw, rsrc, rret = read_page(client, wiki, real, warn)
        _, main_aw = lq.parse_results(html, wiki)
        aw += [a for a in main_aw if a not in aw]
        if not res: warn.append(f"{gname} : aucun tableau de résultats lisible (cela ne veut PAS dire qu'il n'y en a pas)")
        # résultats d'équipe pour les passages chez Gentle Mates sans ligne au nom de la personne (coachs surtout)
        team_rows = []
        if p["type"] == "coach":
            for h in [x for x in hist if x["start"]][-MAX_TEAMS:]:
                t_res, _, t_src, t_ret = read_page(client, wiki, h["team"], warn)
                for r in t_res:
                    if h["start"] <= r["d"] and (not h["end"] or r["d"] <= h["end"]) and not any(same_event(r, x) for x in res):
                        team_rows.append({**r, "tm": h["team"], "via": "equipe", "src": t_src, "ret": t_ret})
        dates = {x["d"] for x in res}
        add_details(client, wiki, res + team_rows, {url_key(e.get("u")) for k in ("titles", "results") for e in G["data"][gslug].get(k, []) if "to" in e}, warn)
        for r in res + team_rows:
            cat = cat_of(r)
            if cat not in cats: continue
            source, when = r.get("src", rsrc), r.get("ret", rret)
            ac = lq.academy_team(r.get("tm", ""), p["pseudo"], r.get("d", ""))
            ours = bool(ac or GM.search(r.get("tm", "")))
            if ours:   # résultat d'équipe Gentle Mates : palmarès du jeu (jamais recopié dans la fiche)
                slug = lq.ACADEMY_SLUG if ac else gslug
                if ac: r = dict(r, tm=ac)
                d = G["data"][slug]; kind = "titles" if cat == "titres" else "results"
                ex = [(k, i, e) for k in ("titles", "results") for i, e in enumerate(d.get(k, []))]
                sub = next((t["name"] for t in d.get("teams", []) if lib.norm(t["name"]) == lib.norm(r["tm"])), r["tm"])
                new = build_entry(r, cat, sub)
                if ac and r.get("d", "") < lq.ACADEMY_ANNOUNCED: new["avant"] = True
                it = event_item(new, cat, ["games", slug, kind], ex, source, when, "" if r.get("via") else pid)
            else:
                e = build_entry(r, cat, r.get("tm", "")); e.update(k="titles" if cat == "titres" else "results", g=gname)
                if r.get("via"): e["via"] = "equipe"
                ex = [("career", i, x) for i, x in enumerate(p.get("career", [])) if x.get("g") == gname and x.get("k") != "awards"]
                it = event_item(e, cat, ["career", pid], ex, source, when)
            if r.get("via"): it["label"] += " — résultat de l'ÉQUIPE pendant sa présence, participation non vérifiée"
            items.append(it)
        if "distinctions" in cats:
            for a in aw:
                e = build_entry(a, "distinctions"); e.update(k="awards", g=gname)
                if a.get("incertain"): e["incertain"] = True
                ex = [("career", i, x) for i, x in enumerate(p.get("career", [])) if x.get("g") == gname and x.get("k") == "awards"]
                ex += [("awards", i, x) for i, x in enumerate(G["data"][gslug].get("awards", [])) if lib.norm(x.get("pl")) == lib.norm(p["pseudo"])]
                it = event_item(e, "distinctions", ["career", pid], ex, rsrc, rret)
                ref = it["op"].get("ref")
                # distinction déjà dans games.json : la correction doit viser cette ligne, pas « career » de la fiche
                if ref and ref[2] == "awards": ref[0], ref[1] = "games", gslug
                items.append(it)
    return regles.filtrer(items), warn

def team_items(p, gname, hist, src, ret):
    out = []
    for h in hist:
        role = h["role"]; detail = ""
        m = re.search(r"inactive|loan|stand-?in|substitute|trial", role, re.I)
        if m: detail = {"inactive": "Inactive", "loan": "Loan"}.get(m.group(0).lower(), "Substitute" if "stand" in m.group(0).lower() else m.group(0).title())
        job = role if re.search(r"coach|manager|analyst", role, re.I) else ""
        span = f"{h['start'] or '?'} → {h['end'] or 'présent'}"
        label = f"{h['team']} ({gname}{', ' + role if role else ''}) {span}"
        unsure = h["incertain"] or not h["start"]
        game, ac = gname, lq.academy_team(h["team"])
        if not ac and lq.academy_team(h["team"], p["pseudo"], "2026-11-01"): continue   # nom provisoire : pas une autre équipe
        if ac: game = lq.ACADEMY_GAME
        if ac or GM.search(h["team"]):
            sub = ac or ("" if lib.norm(h["team"]) == "gentlemates" else h["team"])
            rows = [(i, x) for i, x in enumerate(p["hist"]) if x[0] == game and ((not x[4] and (x[6] == "former") == bool(h["end"])) or (x[4] and not h["start"]) or day_gap(x[4], h["start"]) <= 14 or (x[4] and x[4] <= (h["end"] or "9999") and h["start"] <= (x[5] or "9999")))]
            if rows:
                i, old = min(rows, key=lambda r: day_gap(r[1][4], h["start"]) if r[1][4] else 500)
                fill, conflict = {}, {}
                for col, v, nom in ((4, h["start"], "début"), (5, h["end"], "fin"), (2, job, "rôle")):
                    if not v: continue
                    if not old[col]: fill[str(col)] = v
                    elif old[col] != v: conflict[str(col)] = v
                if "5" in fill: fill["6"] = "former"
                ref = [p["id"], i, old[:]]
                if conflict:
                    names = {"4": "début", "5": "fin", "2": "rôle"}
                    txt = ", ".join(f"{names[c]} : « {old[int(c)]} » → « {v} »" for c, v in conflict.items())
                    out.append(item("equipes", "conflit", f"{label} — {txt}", {"do": "hist_patch", "ref": ref, "set": {**fill, **conflict}}, src, ret))
                elif fill: out.append(item("equipes", "incertain" if unsure else "completer", f"{label} — complète la ligne existante", {"do": "hist_patch", "ref": ref, "set": fill}, src, ret))
                else: out.append(item("equipes", "doublon", label, {"do": "none", "ref": ref}, src, ret))
            else:
                row = [game, sub, job, detail, h["start"], h["end"], "former" if h["end"] else ("inactive" if detail == "Inactive" else "current"), ""]
                note = "" if job else " — rôle non précisé par Liquipedia : à compléter après import"
                out.append(item("equipes", "incertain" if unsure else "nouveau", label + note, {"do": "hist_add", "pid": p["id"], "row": row}, src, ret))
        else:
            new = {"g": gname, "team": h["team"], "role": role, "start": h["start"], "end": h["end"]}
            found = next(((i, x) for i, x in enumerate(p.get("ext", [])) if x["g"] == gname and lib.norm(x["team"]) == lib.norm(h["team"]) and (x["start"] == h["start"] or not x["start"])), None)
            if not found: out.append(item("equipes", "incertain" if unsure else "nouveau", label, {"do": "ext_add", "pid": p["id"], "row": new}, src, ret))
            else:
                i, old = found
                diff = {k: v for k, v in new.items() if v and old.get(k) != v}
                st = "doublon" if not diff else ("completer" if all(not old.get(k) for k in diff) else "conflit")
                out.append(item("equipes", st, label, {"do": "none" if not diff else "ext_patch", "ref": [p["id"], i, dict(old)], "set": diff}, src, ret))
    return out

def collect_game(client, G, slug, page="", cats=CATS, since=""):
    if slug not in G["data"]: die(f"jeu « {slug} » inconnu : {', '.join(G['data'])}")
    d = G["data"][slug]; warn, items = [], []
    pages = [page] if page else [x[1] for x in d.get("src", []) if "Championship" not in x[1]]
    if not pages: die(f"aucune page d'équipe Liquipedia connue pour {slug} : indiquer « page »")
    for url in pages:
        wiki, title = lq.parse_url(url)
        res, aw, src, ret = read_page(client, wiki, title, warn)
        if not res: warn.append(f"{title} : aucun tableau de résultats lisible (cela ne veut PAS dire qu'il n'y en a pas)")
        sub = next((t["name"] for t in d.get("teams", []) if lib.norm(t["name"]) == lib.norm(title)), "")
        res = merge_players([r for r in res if after(r, since)]); aw = [a for a in aw if after(a, since)]
        add_details(client, wiki, res, {url_key(e.get("u")) for k in ("titles", "results") for e in d.get(k, []) if "to" in e}, warn)
        add_players(client, wiki, res, d.get("titles", []) + d.get("results", []), sub, warn)
        for r in res:
            cat = cat_of(r)
            if cat not in cats: continue
            ex = [(k, i, e) for k in ("titles", "results") for i, e in enumerate(d.get(k, []))]
            items.append(event_item(build_entry(r, cat, sub), cat, ["games", slug, "titles" if cat == "titres" else "results"], ex, src, ret))
        if "distinctions" in cats:
            for a in aw:
                ex = [("awards", i, e) for i, e in enumerate(d.get("awards", []))]
                items.append(event_item(build_entry(a, "distinctions"), "distinctions", ["games", slug, "awards"], ex, src, ret))
    return regles.filtrer(items), warn

def unique(items):
    """Une même donnée lue sur deux pages n'est proposée (et ajoutée) qu'une fois."""
    out, keys, added = [], set(), []
    for it in items:
        if it["key"] in keys: continue
        if it["op"]["do"] == "add":
            e, t = it["op"]["entry"], it["op"]["target"][:2]
            if any(t == t2 and same_event(e, e2) and e.get("p") == e2.get("p") and e.get("a") == e2.get("a") for t2, e2 in added): continue
            added.append((t, e))
        keys.add(it["key"]); out.append(it)
    return out

# ---------------------------------------------------------------- sélection et écriture
def select(items, selection, replace):
    words = {w for w in re.split(r"[\s,;]+", (selection or "").strip().lower()) if w}
    force = {w for w in re.split(r"[\s,;]+", (replace or "").strip().lower()) if w}
    known = {i["key"] for i in items}
    unknown = sorted((words - known - set(CATS) - {"nouveau"}) | (force - known))
    if unknown: die(f"code(s) inconnu(s) : {', '.join(unknown)}. La page a peut-être changé depuis l'aperçu : relancer l'aperçu.")
    chosen = []
    for i in items:
        if i["status"] == "doublon": continue
        if i["key"] in force: chosen.append(i)
        elif i["status"] == "conflit": continue
        elif i["key"] in words or (i["status"] != "incertain" and ("nouveau" in words or i["cat"] in words)): chosen.append(i)
    return chosen

def insert(lst, e):
    lst.insert(next((k for k, r in enumerate(lst) if r.get("d", "") < e.get("d", "")), len(lst)), e)

def rehome(P, G, ref_kind, name):
    """Une place corrigée déplace la ligne entre titres et résultats."""
    if ref_kind == "career":
        for e in P[name].get("career", []):
            if e.get("k") != "awards": e["k"] = "titles" if e.get("raw") == "1st" else "results"
        return
    d = G["data"][name]
    for src, dst, first in (("results", "titles", True), ("titles", "results", False)):
        for e in [x for x in d.get(src, []) if x.get("raw") and (x["raw"] == "1st") == first]:
            d[src].remove(e); insert(d.setdefault(dst, []), e)

def sync_roster(P, G, pid, gname):
    """Aligne les listes de games.json sur l'historique d'un jeu."""
    p = P[pid]
    slug = next((g[0] for g in G["games"] + G["fighting_games_subgames"] if g[1] == gname), "")
    if slug not in G["data"]: return
    d = G["data"][slug]; active = any(h[0] == gname and h[6] in ("current", "inactive") for h in p["hist"])
    current = [l for l in ep.CURRENT_LISTS if pid in d.get(l, [])]
    if active:
        if pid in d.get("former", []): d["former"].remove(pid)
        if not current: d.setdefault(ep.TYPES[p["type"]], []).append(pid)
        if gname not in p["games"]: p["games"].append(gname)
    elif any(h[0] == gname for h in p["hist"]):
        for l in current: d[l].remove(pid)
        if pid not in d.setdefault("former", []): d["former"].append(pid)
    want = "Actuel" if any(h[6] in ("current", "inactive") for h in p["hist"]) else "Ancien"
    p["status"] = want

def apply(chosen, P, G):
    done, moved, synced = [], set(), set()
    # les modifications de lignes existantes (repérées par leur position) passent avant les ajouts
    for i in sorted(chosen, key=lambda i: i["op"]["do"] in ("add", "hist_add", "ext_add")):
        op = i["op"]; do = op["do"]; prov = {"src": i["source"], "ret": i["ret"]}
        if do == "field":
            p = P[op["pid"]]; p[op["field"]] = op["value"]
            p.setdefault("sources", {})[op["field"]] = {"u": i["source"], "ret": i["ret"]}
        elif do == "patch":
            kind, name, lst, idx, _ = op["ref"]
            row = P[name]["career"][idx] if kind == "career" else G["data"][name][lst][idx]
            row.update(copy.deepcopy(op["set"])); row.update(prov)
            if "raw" in op["set"] or "p" in op["set"]:
                if "p" in op["set"]: row["raw"] = lq.raw_place(row["p"])
                moved.add((kind, name))
        elif do == "add":
            t = op["target"]; e = {**copy.deepcopy(op["entry"]), **prov}
            insert(P[t[1]].setdefault("career", []) if t[0] == "career" else G["data"][t[1]].setdefault(t[2], []), e)
        elif do in ("hist_patch", "hist_add"):
            p = P[op["ref"][0] if do == "hist_patch" else op["pid"]]
            if do == "hist_patch":
                row = p["hist"][op["ref"][1]]
                for c, v in op["set"].items(): row[int(c)] = v
            else: row = list(op["row"]); p["hist"].append(row)
            synced.add((p["id"], row[0]))
            if row[4] and not p.get("join"): p["join"] = row[4]      # date d'arrivée vide : reprise de la période importée
            p.setdefault("sources", {})[f"hist:{row[0]}:{row[4]}"] = {"u": i["source"], "ret": i["ret"]}
        elif do == "ext_add": P[op["pid"]].setdefault("ext", []).append({**op["row"], **prov})
        elif do == "ext_patch": P[op["ref"][0]]["ext"][op["ref"][1]].update({**op["set"], **prov})
        done.append(f"{i['key']} [{i['cat']}] {i['label']}")
    for kind, name in moved: rehome(P, G, kind, name)    # après les ajouts : les positions ne sont plus utilisées
    for pid, gname in synced: sync_roster(P, G, pid, gname)
    return done

def report(items, warn, chosen=None):
    L = ["## Import Liquipedia — " + ("APERÇU (rien n'est modifié)" if chosen is None else f"{len(chosen)} élément(s) importé(s)")]
    if chosen is None:
        L.append("Pour importer : relancer avec mode « importer ». Sélection « nouveau » = tout ce qui est 🆕 ou ➕. "
                 "Les ❓ se choisissent par leur code ; les ⚠️ uniquement via « remplacer ».")
    for c in CATS:
        rows = [i for i in (items if chosen is None else chosen) if i["cat"] == c]
        show = [i for i in rows if i["status"] != "doublon"]
        dup = len(rows) - len(show)
        if not rows: continue
        L.append(f"\n### {c} — {len(show)} à examiner" + (f", {dup} déjà présent(s)" if dup else ""))
        if show:
            L += ["| Code | État | Information | Source |", "|---|---|---|---|"]
            L += [f"| `{i['key']}` | {MARK[i['status']]} | {i['label'].replace('|', '/')} | [page]({i['source']}) ({i['ret']}) |" for i in show]
    if not items: L.append("\nAucune information exploitable trouvée.")
    if warn: L += ["\n### Introuvable ou à vérifier"] + [f"- {w}" for w in dict.fromkeys(warn)]
    L.append("\nSource : Liquipedia (CC BY-SA 3.0).")
    return "\n".join(L)

SUMMARY_MAX = 900_000          # GitHub refuse un résumé d'étape de plus de 1024 Ko
PR_MAX = 60_000                # et un texte de Pull Request de plus de 65 536 caractères

def cut(text, size, note):
    """Tronque à « size » octets, à la fin d'une ligne, en le signalant."""
    raw = text.encode("utf-8")
    if len(raw) <= size: return text
    keep = raw[:max(0, size - len(note.encode("utf-8")))].decode("utf-8", "ignore")
    return keep[:keep.rfind("\n") + 1] + note

def emit(text):
    print(text)                # le journal d'exécution garde toujours le texte complet
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        room = SUMMARY_MAX - (os.path.getsize(path) if os.path.exists(path) else 0)
        if room > 500:
            with open(path, "a", encoding="utf-8") as f:
                f.write(cut(text + "\n", room, "\n**Résumé tronqué** : la suite est dans le journal d'exécution.\n"))
    if os.environ.get("REPORT_FILE"):
        with open(os.environ["REPORT_FILE"], "w", encoding="utf-8") as f:
            f.write(cut(text + "\n", PR_MAX, "\n**Liste tronquée** : lire la liste complète dans le journal d'exécution AVANT de fusionner.\n"))

def run(target, ident, mode="apercu", selection="", replace="", slug="", page="", cats=CATS, client=None):
    if mode == "importer" and not (selection.strip() or replace.strip()): die("rien de sélectionné : remplir « selection » et/ou « remplacer » (voir l'aperçu)")
    P, G, flags = lib.load("persons"), lib.load("games"), lib.load("flags")["svg"]
    client = client or lq.Client()
    try:
        if target == "profil": items, warn = collect_profile(client, P, G, flags, ident, slug, page, cats)
        else: items, warn = collect_game(client, G, ident, page, cats)
    except lq.LqError as e: die(f"{e}. Aucune donnée modifiée.")
    items = unique(items)
    if mode != "importer": emit(report(items, warn)); return items, []
    chosen = select(items, selection, replace)
    before = copy.deepcopy((P, G)); apply(chosen, P, G)
    for pid, p in P.items():
        if before[0].get(pid) != p: ep.check_person(p)
    if P != before[0]: lib.save("persons", P)
    if G != before[1]: lib.save("games", G)
    emit(report(items, warn, chosen)); return items, chosen

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", choices=["profil", "jeu"]); ap.add_argument("ident")
    ap.add_argument("--mode", default="apercu", choices=["apercu", "importer"]); ap.add_argument("--selection", default="")
    ap.add_argument("--remplacer", default=""); ap.add_argument("--jeu", default=""); ap.add_argument("--page", default="")
    a = ap.parse_args()
    run(a.target, a.ident.strip(), a.mode, a.selection, a.remplacer, a.jeu.strip(), a.page.strip())
