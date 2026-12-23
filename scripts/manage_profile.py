#!/usr/bin/env python3
"""Opérations regroupées des formulaires « Profil · … » et « Palmarès · … ». Les valeurs viennent des variables IN_*.
Champ vide = inchangé ; « - » = effacer."""
import copy, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import lib, edit_person as ep, create_person as cp, import_liquipedia as imp

def env(n):
    v = os.environ.get("IN_" + n.upper(), "").strip()
    return "" if v == "auto" and n in ("game", "state") else v
def die(m): sys.exit("ERREUR : " + m)
def val(n): v = env(n); return "" if v == "-" else v
def check_date(v, what="date"):
    if v and v != "-" and not ep.DATE.match(v): die(f"{what} « {v} » : format AAAA-MM-JJ attendu")

def slug_for(G, p):
    s = env("game")
    if s and s != "-":
        if s not in G["data"]: die(f"jeu « {s} » inconnu : {', '.join(G['data'])}")
        return s
    names = {g[1]: g[0] for g in G["games"] + G["fighting_games_subgames"]}
    games = [names[g] for g in p["games"] if g in names]
    if len(games) != 1: die(f"préciser le jeu : {p['id']} est lié à {', '.join(games) or 'aucun jeu'}")
    return games[0]

def status_from_hist(p):
    want = "Actuel" if any(h[6] in ("current", "inactive") for h in p["hist"]) else "Ancien"
    if p["status"] == want: return []
    p["status"] = want; return [f"statut -> {want}"]

# ---------------------------------------------------------------- informations générales
def op_infos(P, G, flags):
    p = ep.person(P, env("person")); notes = []
    check_date(env("born"), "date de naissance")
    nat = val("nat")
    if nat and nat not in flags: die(f"nationalité « {nat} » absente de data/flags.json (noms anglais : France, Germany…)")
    for f in ("pseudo", "real", "nat", "born", "num", "bio"):
        if not env(f): continue
        v = val(f)
        if f == "pseudo" and not v: die("le pseudo ne peut pas être vide")
        if p.get(f, "") != v:
            notes.append(f"{f} : « {ep.short(p.get(f, ''), 60)} » -> « {ep.short(v, 60)} »"); p[f] = v
            p.get("sources", {}).pop(f, None)       # la valeur saisie à la main ne vient plus de la source notée
    if env("aliases"):
        v = [x.strip() for x in val("aliases").split(",") if x.strip()]
        if p.get("aliases", []) != v: p["aliases"] = v; notes.append(f"autres pseudos : {', '.join(v) or '(aucun)'}")
    if env("liquipedia"):
        url = env("liquipedia"); wiki = imp.lq.parse_url(url)[0]
        slug = env("game") or cp.WIKI2SLUG.get(wiki) or die("préciser le jeu du lien Liquipedia")
        gname = ep.game_name(G, slug); links = [l for l in p.setdefault("lq", []) if l[0] != gname] + [[gname, url]]
        if links != p["lq"]: p["lq"] = links; notes.append(f"lien Liquipedia {gname} : {url}")
    return notes

# ---------------------------------------------------------------- situation compétitive
def op_situation(P, G):
    pid = env("person"); p = ep.person(P, pid); action = env("action"); notes = []
    date, role, team = val("date"), val("role"), val("team")
    check_date(date)
    if action == "changer-de-categorie":
        return ep.op_category(P, G, pid, env("category"), role)
    if action == "quitter-le-club" and env("game") in ("", "tous"):
        os.environ["IN_GAME"] = ""; slug = ""
    else: slug = slug_for(G, p)
    gname = ep.game_name(G, slug) if slug else ""
    mine = [h for h in p["hist"] if (not gname or h[0] == gname) and h[6] in ("current", "inactive")]
    if action == "quitter-le-club":
        notes += ep.op_leave(P, G, pid, slug, date)
        if env("next_team"):
            for h in p["hist"]:
                if (not gname or h[0] == gname) and h[6] == "former" and (not date or h[5] == date): h[7] = val("next_team"); notes.append(f"{h[0]} : équipe suivante « {h[7]} »")
    elif action == "rejoindre-un-jeu":
        if mine: die(f"{pid} est déjà en activité sur {gname} : utiliser « changer-role-ou-equipe »")
        kind = env("category") if env("category") in ep.TYPES else p["type"]
        label = role or ep.default_label(kind, p.get("role", ""))
        p["hist"].append([gname, team, label, "", date, "", "current", ""]); notes.append(f"{gname} : nouvelle ligne « {label} »")
        if gname not in p["games"]: p["games"].append(gname); notes.append(f"jeu ajouté : {gname}")
        d = G["data"][slug]
        for l in ("former", "inactive"):
            if pid in d.get(l, []): d[l].remove(pid)
        if pid not in d.setdefault(ep.TYPES[kind], []): d[ep.TYPES[kind]].append(pid); notes.append(f"roster {slug}.{ep.TYPES[kind]} : + {pid}")
        if date and not p.get("join"): p["join"] = date
    elif action == "changer-role-ou-equipe":
        if not mine: die(f"{pid} n'a pas de ligne en cours sur {gname}")
        if not (role or env("team")): die("indiquer le nouveau rôle et/ou la nouvelle équipe")
        h = mine[-1]; new_role = role or h[2]; new_team = team if env("team") else h[1]
        if (new_role, new_team) != (h[2], h[1]):
            if date:     # datée : l'ancienne période reste dans l'historique
                p["hist"].append([gname, new_team, new_role, h[3], date, "", h[6], ""]); h[5] = date; h[6] = "former"
                notes.append(f"{gname} : ancienne période close au {date}, nouvelle « {new_role} {new_team} »".strip())
            else: h[2], h[1] = new_role, new_team; notes.append(f"{gname} : corrigé en « {new_role} {new_team} » (sans date : pas de nouvelle période)")
            p["role"] = new_role
    elif action == "mettre-inactif":
        for h in mine:
            if h[6] == "current": h[6] = "inactive"; h[3] = h[3] or "Inactive"; notes.append(f"{gname} : inactif")
    elif action == "reactiver":
        for h in mine:
            if h[6] == "inactive": h[6] = "current"; h[3] = "" if h[3] == "Inactive" else h[3]; notes.append(f"{gname} : de nouveau actif")
    else: die(f"action « {action} » inconnue")
    return notes + status_from_hist(p)

# ---------------------------------------------------------------- historique des équipes
COLS = ("game", "team", "role", "detail", "start", "end", "state", "next_team")
def show_history(G, p):
    L = [f"## Historique de {p['pseudo']}", "Liste « gentle-mates » :", ""]
    L += [f"{n}. {h[0]} — {h[1] or 'Gentle Mates'} — {h[2] or '?'} {h[3]} — {h[4] or '?'} → {h[5] or '…'} — {h[6]} — ensuite : {h[7] or '?'}" for n, h in enumerate(p["hist"], 1)]
    L += ["", "Liste « autres-equipes » :", ""]
    L += [f"{n}. {x['g']} — {x['team']} — {x.get('role') or '?'} — {x.get('start') or '?'} → {x.get('end') or '…'}" for n, x in enumerate(p.get("ext", []), 1)]
    imp.emit("\n".join(L))

def op_historique(P, G):
    pid = env("person"); p = ep.person(P, pid); action = env("action"); other = env("list") == "autres-equipes"
    for n in ("start", "end"): check_date(env(n), n)
    if action == "voir": show_history(G, p); return []
    L = p.setdefault("ext", []) if other else p["hist"]
    if action in ("modifier", "supprimer"):
        n = env("line")
        if not n.isdigit() or not 1 <= int(n) <= len(L): show_history(G, p); die(f"numéro de ligne « {n} » invalide (voir la liste ci-dessus)")
        i = int(n) - 1
    if action == "supprimer":
        gone = L.pop(i)
        if not other: imp.sync_roster(P, G, pid, gone[0])
        return [f"ligne retirée : {ep.short(gone, 120)}"]
    gname = ep.game_name(G, env("game")) if env("game") else ""
    given = {"g" if other else 0: gname} if gname else {}
    keys = {"team": "team", "role": "role", "start": "start", "end": "end"}
    if other:
        given.update({k: val(n) for n, k in keys.items() if env(n)})
        if action == "ajouter":
            if not (gname and given.get("team")): die("ajouter : jeu et équipe obligatoires")
            L.append({"g": gname, "team": given["team"], "role": given.get("role", ""), "start": given.get("start", ""), "end": given.get("end", "")})
            return [f"ancienne équipe ajoutée : {given['team']}"]
        notes = [f"ligne {i + 1} : {k} = « {v} »" for k, v in given.items() if L[i].get(k, "") != v]
        if notes: L[i].update(given); L[i].pop("src", None); L[i].pop("ret", None)
        return notes
    given.update({c: val(n) for c, n in enumerate(COLS) if c and env(n)})
    if action == "ajouter":
        if not gname: die("ajouter : préciser le jeu")
        row = [given.get(c, "") for c in range(8)]; row[2] = row[2] or "Joueur"
        row[6] = row[6] or ("former" if row[5] else "current")
        L.append(row); notes = [f"ligne ajoutée : {ep.short(row, 120)}"]
    else:
        row = L[i]; notes = [f"ligne {i + 1} : {COLS[c]} = « {v} »" for c, v in given.items() if row[c] != v]
        old_key = f"hist:{row[0]}:{row[4]}"
        for c, v in given.items(): row[c] = v
        if 5 in given and 6 not in given: row[6] = "former" if row[5] else "current"
        if notes: p.get("sources", {}).pop(old_key, None)
    if notes:
        before = p["status"]; imp.sync_roster(P, G, pid, (L[-1] if action == "ajouter" else L[i])[0])
        notes.append("rosters de games.json alignés sur l'historique")
        if p["status"] != before: notes.append(f"statut -> {p['status']}")
    return notes

# ---------------------------------------------------------------- palmarès saisi à la main
def ref_of(e): return hashlib.sha1(f"{e.get('d')}|{e.get('c')}|{e.get('p')}|{e.get('a')}|{e.get('pl')}".encode()).hexdigest()[:6]

def op_palmares(P, G):
    action, kind = env("action"), env("list") or "results"
    pid, slug = env("person"), env("game")
    if pid:
        p = ep.person(P, pid); L = p.setdefault("career", [])
        belongs = lambda e: e.get("k") == kind and (not slug or e.get("g") == ep.game_name(G, slug))
    else:
        if slug not in G["data"]: die(f"préciser le jeu ({', '.join(G['data'])}) ou un profil")
        L = G["data"][slug].setdefault(kind, []); belongs = lambda e: True
    if action == "voir":
        imp.emit("\n".join([f"## {kind} — codes à utiliser dans « ref »", ""] + [f"- `{ref_of(e)}` {e.get('d')} · {e.get('c')} · {e.get('p') or e.get('a')} {e.get('pr', '')}" for e in L if belongs(e)]))
        return []
    check_date(env("date"))
    given = {k: val(n) for n, k in (("date", "d"), ("competition", "c"), ("place", "p"), ("tier", "t"), ("prize", "pr"), ("players", "pl"), ("link", "u")) if env(n)}
    if kind == "awards" and "p" in given: given["a"] = given.pop("p"); given.pop("pr", None)
    for part in env("match").split(";"):
        if "=" in part:
            k, v = [x.strip() for x in part.split("=", 1)]
            if k not in ("s", "o", "tm", "loc"): die("« match » : s=score ; o=adversaire ; tm=équipe ; loc=lieu")
            given[k] = v
    if "p" in given:
        place = given["p"]
        if not re.search(r"\d", place): die("place : un nombre attendu (1, 2, 5-8…)")
        given["p"], given["raw"] = imp.lq.ordinal(place), imp.lq.raw_place(place)
    if action == "ajouter":
        if not (given.get("c") and (given.get("a") if kind == "awards" else given.get("p"))): die("ajouter : compétition et place (ou distinction) obligatoires")
        e = {**{k: "" for k in (("d", "t", "c", "a", "pl", "u") if kind == "awards" else ("d", "p", "t", "c", "u", "pl", "pr", "s", "o", "tm", "raw"))}, **given}
        if pid: e.update(k=kind, g=ep.game_name(G, slug_for(G, p)))
        if any(imp.same_event(e, x) and x.get("p") == e.get("p") and x.get("a") == e.get("a") for x in L if belongs(x)): die("ce résultat est déjà enregistré : utiliser « modifier »")
        imp.insert(L, e); return [f"ajouté : {e['d']} · {e['c']}"]
    hits = [x for x in L if belongs(x) and ref_of(x) == env("ref")]
    if len(hits) != 1: die(f"code « {env('ref')} » introuvable : lancer l'action « voir »")
    e = hits[0]
    if action == "supprimer": L.remove(e); return [f"supprimé : {e.get('d')} · {e.get('c')}"]
    notes = [f"{e.get('c')} : {k} = « {v} »" for k, v in given.items() if e.get(k, "") != v]
    e.update(given)
    if kind != "awards" and "raw" in given:
        imp.rehome(P, G, "career" if pid else "games", pid or slug)
        notes.append("classé dans " + ("titles" if e["raw"] == "1st" else "results"))
    return notes

def run(form):
    P, G, flags = lib.load("persons"), lib.load("games"), lib.load("flags")["svg"]
    before = copy.deepcopy((P, G))
    if form == "infos": notes = op_infos(P, G, flags)
    elif form == "situation": notes = op_situation(P, G)
    elif form == "historique":
        if env("action").startswith("liquipedia-"):
            mode = "apercu" if env("action") == "liquipedia-apercu" else "importer"
            if env("dry_run") == "true": mode = "apercu"
            imp.run("profil", env("person"), mode, env("selection"), env("replace"), env("game"), env("page"), cats=("equipes",)); return []
        notes = op_historique(P, G)
    elif form == "palmares": notes = op_palmares(P, G)
    else: die("formulaire : infos | situation | historique | palmares")
    for p in P.values():
        for k in ("ext", "career", "sources", "aliases"):
            if k in p and not p[k]: del p[k]
    for pid, p in P.items():
        if before[0].get(pid) != p: ep.check_person(p)
    for d in G["data"].values():
        d.setdefault("titles", []); d.setdefault("results", [])
    changed = (P, G) != before
    imp.emit("\n".join([f"## {form}"] + [f"- {n}" for n in notes] + ([] if changed else ["Aucun changement."])
             + (["(essai à blanc : rien n'est écrit)"] if env("dry_run") == "true" else [])))
    if changed and env("dry_run") != "true":
        if P != before[0]: lib.save("persons", P)
        if G != before[1]: lib.save("games", G)
    return notes

if __name__ == "__main__": run(sys.argv[1] if len(sys.argv) > 1 else "")
