#!/usr/bin/env python3
"""Modifie un profil (joueur / coach / staff) dans data/persons.json et garde tout le reste cohérent.

Opérations :
  set      ID CHAMP VALEUR     modifier un champ (ou un sous-élément : hist.0.4, lq.0.1, stats.1.1) ; VALEUR peut être du JSON ([..], {..}, null)
  append   ID CHAMP JSON       ajouter un élément à une liste (hist, lq, stats, games)
  remove   ID CHAMP INDEX      retirer l'élément n° INDEX (à partir de 0) d'une liste
  category ID TYPE [--role X]  passer en player | coach | staff : type, libellés de rôle des lignes « current » et rosters de games.json
  merge    GARDER ABSORBER     fusionner deux profils de la même personne : champs vides complétés, jeux / historique / liens réunis,
                               toutes les références (rosters, awards, hero du site, crédits photo) pointent vers GARDER, ABSORBER est supprimé
  rename   ID NOUVEL_ID        changer l'id (références réécrites)
  leave    ID [JEU] [DATE]    départ du club : statut Ancien, lignes « current » -> « former » (date de fin optionnelle), retiré des rosters actuels et placé dans « former »
  cleanup  ID|all              nettoyer : même personne listée dans plusieurs listes d'un roster (joueur + coach + staff), lignes « current » en double
  roster   ID JEU LISTE add|remove   ajouter / retirer l'id d'une liste d'un jeu (players, coaches, staff, former, inactive)
--dry-run : affiche ce qui changerait sans rien écrire. Rien n'est jamais supprimé en dehors de l'opération demandée."""
import argparse, copy, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import lib

TYPES = {"player": "players", "coach": "coaches", "staff": "staff"}
LISTS = ("players", "coaches", "staff", "former", "inactive")
CURRENT_LISTS = ("players", "coaches", "staff")
FIELDS = {"id", "pseudo", "real", "nat", "type", "status", "join", "games", "role", "hist", "lq", "bio", "stats", "photo", "num", "born", "earn", "aliases", "career", "ext", "sources"}
STATUS = ("Actuel", "Ancien")
DATE = re.compile(r"^\d{4}(-\d\d(-\d\d)?)?$")

def die(msg): sys.exit("ERREUR : " + msg)

def short(v, n=90):
    t = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return t if len(t) <= n else t[:n] + "…"

def parse_value(v):
    v = v.strip() if v is not None else ""
    if v[:1] in "[{" and v[:1] != "" or v == "null":
        try: return json.loads(v)
        except Exception as e: die(f"JSON invalide : {e}")
    return v

def person(P, pid):
    if pid not in P: die(f"profil « {pid} » introuvable (l'id est visible dans l'adresse #joueur/<id> ou dans data/persons.json)")
    return P[pid]

def check_person(p):
    """Mêmes règles que scripts/validate.py : une modification invalide est refusée avant d'être écrite."""
    if p.get("type") not in TYPES: die(f"type « {p.get('type')} » invalide (player | coach | staff)")
    if p.get("status") not in STATUS: die(f"statut « {p.get('status')} » invalide (Actuel | Ancien)")
    if p.get("join") and not DATE.match(p["join"]): die(f"date d'arrivée « {p['join']} » : format AAAA-MM-JJ attendu")
    if not isinstance(p.get("games"), list): die("« games » doit être une liste")
    if "aliases" in p and not (isinstance(p["aliases"], list) and all(isinstance(x, str) for x in p["aliases"])): die("« aliases » doit être une liste de textes")
    for h in p.get("hist", []):
        if not isinstance(h, list) or len(h) != 8: die(f"ligne d'historique invalide (8 éléments attendus) : {short(h)}")
        if h[6] not in ("current", "former", "inactive"): die(f"hist : état « {h[6]} » invalide (current | former | inactive)")
        for d in (h[4], h[5]):
            if d and not DATE.match(d): die(f"hist : date « {d} » : format AAAA-MM-JJ attendu")
    for c in p.get("career", []):
        if not (isinstance(c, dict) and c.get("k") in ("titles", "results", "awards") and c.get("g") and c.get("c")): die(f"career : ligne invalide {short(c)}")
    for x in p.get("ext", []):
        if not (isinstance(x, dict) and x.get("g") and x.get("team")): die(f"ext : ligne invalide {short(x)}")
    for l in p.get("lq", []):
        if not (isinstance(l, list) and len(l) == 2): die(f"lq : [jeu, url] attendu, reçu {short(l)}")
    for s in p.get("stats", []):
        if not (isinstance(s, list) and len(s) == 2): die(f"stats : [libellé, valeur] attendu, reçu {short(s)}")
    if p.get("photo") and not os.path.isfile(os.path.join(lib.ROOT, p["photo"])): die(f"photo « {p['photo']} » : fichier introuvable dans le dépôt")

def walk_set(obj, tokens, value):
    for i, t in enumerate(tokens):
        last = i == len(tokens) - 1
        if isinstance(obj, list):
            if not t.isdigit() or int(t) >= len(obj): die(f"indice « {t} » hors liste (la liste a {len(obj)} élément(s), départ à 0)")
            if last: obj[int(t)] = value
            else: obj = obj[int(t)]
        elif isinstance(obj, dict):
            if last: obj[t] = value
            elif t not in obj: die(f"chemin « {'.'.join(tokens[:i + 1])} » introuvable")
            else: obj = obj[t]
        else: die(f"chemin « {'.'.join(tokens[:i])} » : pas de sous-élément")

def op_set(P, pid, path, raw):
    p = person(P, pid); tokens = path.split("."); top = tokens[0]
    if top not in FIELDS: die(f"champ « {top} » inconnu. Champs : {', '.join(sorted(FIELDS - {'id'}))}")
    if top == "id": die("l'id se change avec l'opération « rename »")
    if top == "type" and len(tokens) == 1: die("la catégorie se change avec l'opération « category » (met aussi à jour les rosters et les rôles)")
    v = parse_value(raw)
    if top in ("games", "aliases") and len(tokens) == 1 and isinstance(v, str): v = [x.strip() for x in v.split(",") if x.strip()]
    if top in ("hist", "lq", "stats", "games", "aliases") and len(tokens) == 1 and not isinstance(v, list): die(f"« {top} » attend une liste JSON")
    walk_set(p, tokens, v); return [f"{pid}.{path} = {short(v)}"]

def op_append(P, pid, field, raw):
    p = person(P, pid)
    if field not in ("hist", "lq", "stats", "games"): die("append : champ parmi hist, lq, stats, games")
    v = parse_value(raw)
    if field == "games" and isinstance(v, str): v = v.strip()
    if field != "games" and not isinstance(v, list): die(f"{field} : un élément JSON de type liste est attendu, ex. " + ('["VALORANT","","Joueur","","2026-11-27","","current",""]' if field == "hist" else '["VALORANT","https://liquipedia.net/valorant/X"]' if field == "lq" else '["Gains","12 000 €"]'))
    p[field].append(v); return [f"{pid}.{field} : ajout de {short(v)}"]

def op_remove(P, pid, field, idx):
    p = person(P, pid)
    if field not in ("hist", "lq", "stats", "games"): die("remove : champ parmi hist, lq, stats, games")
    if not str(idx).isdigit() or int(idx) >= len(p[field]): die(f"indice « {idx} » invalide : {field} a {len(p[field])} élément(s) (départ à 0)")
    v = p[field].pop(int(idx)); return [f"{pid}.{field} : retrait de l'élément {idx} ({short(v)})"]

def default_label(t, old_role):
    if t == "player": return "Joueur"
    if t == "coach": return old_role if re.search(r"coach", old_role or "", re.I) else "Coach"
    return old_role if old_role and not re.search(r"coach|^joueur$", old_role, re.I) else "Staff"

def op_category(P, G, pid, new_type, role):
    p = person(P, pid)
    if new_type not in TYPES: die("catégorie : player | coach | staff")
    notes = []; old = p["type"]
    label = role or default_label(new_type, p.get("role", ""))
    if new_type == "coach" and not re.search("coach", label, re.I): die("pour un coach, le rôle doit contenir « coach » (le site s'en sert pour l'affichage)")
    if old == new_type and not role: return [f"{pid} est déjà « {new_type} » : rien à faire"]
    p["type"] = new_type; p["role"] = label; notes.append(f"{pid} : type {old} -> {new_type}, rôle « {label} »")
    for h in p["hist"]:
        if h[6] == "current": h[2] = label
    for slug, d in G["data"].items():
        where = [l for l in CURRENT_LISTS if pid in d.get(l, [])]
        if not where: continue
        target = TYPES[new_type]
        if where == [target]: continue
        for l in where:
            while pid in d[l]: d[l].remove(pid)
        d.setdefault(target, []).append(pid); notes.append(f"roster {slug} : {' + '.join(where)} -> {target}")
    notes += tidy_hist(p)
    return notes

def tidy_hist(p):
    """Supprime les lignes « current » en double : même jeu, équipe, rôle ; la ligne datée l'emporte sur celle sans date."""
    out, notes = [], []
    for h in p["hist"]:
        dup = next((o for o in out if o[6] == "current" == h[6] and o[0] == h[0] and o[1] == h[1] and o[2] == h[2] and o[3] == h[3] and (not o[4] or not h[4] or o[4] == h[4])), None)
        if dup is None: out.append(h); continue
        if not dup[4] and h[4]: dup[4] = h[4]
        notes.append(f"{p['id']} : ligne d'historique en double retirée ({short(h, 70)})")
    p["hist"][:] = out; return notes

def game_name(G, slug):
    for g in G["games"] + G["fighting_games_subgames"] + [G["fighting_games_category"]]:
        if g[0] == slug: return g[1]
    die(f"jeu « {slug} » inconnu : {', '.join(g[0] for g in G['games'])}")

def op_leave(P, G, pid, slug, date):
    p = person(P, pid); notes = []
    if date and not DATE.match(date): die(f"date de départ « {date} » : format AAAA-MM-JJ attendu")
    slugs = [slug] if slug else [s for s, d in G["data"].items() if any(pid in d.get(l, []) for l in CURRENT_LISTS + ("inactive",))]
    if slug and slug not in G["data"]: die(f"jeu « {slug} » inconnu : {', '.join(G['data'])}")
    for s in slugs:
        d = G["data"][s]; name = game_name(G, s) if s in {g[0] for g in G["games"] + G["fighting_games_subgames"] + [G["fighting_games_category"]]} else s
        for l in CURRENT_LISTS + ("inactive",):
            while pid in d.get(l, []): d[l].remove(pid); notes.append(f"roster {s}.{l} : - {pid}")
        if pid not in d.setdefault("former", []): d["former"].append(pid); notes.append(f"roster {s}.former : + {pid}")
        for h in p["hist"]:
            if h[0] == name and h[6] in ("current", "inactive"):
                h[6] = "former"
                if date and not h[5]: h[5] = date
                notes.append(f"{pid} : « {h[0]} / {h[2]} » -> former" + (f" (fin {h[5]})" if h[5] else " (date de fin vide : à renseigner avec « modifier » hist.N.5)"))
    if not any(h[6] == "current" for h in p["hist"]) and p["status"] != "Ancien": p["status"] = "Ancien"; notes.append(f"{pid} : statut -> Ancien")
    if not notes: notes.append(f"{pid} n'est dans aucun roster actuel" + (f" de {slug}" if slug else "") + " : rien à faire")
    return notes

def op_cleanup(P, G, target):
    ids = list(P) if target == "all" else [target]
    if target != "all": person(P, target)
    notes = []
    for pid in ids:
        p = P[pid]; want = TYPES.get(p.get("type"))
        for slug, d in G["data"].items():
            for l in LISTS:
                lst = d.get(l, [])
                if lst.count(pid) > 1:
                    seen = []; d[l] = [x for x in lst if not (x == pid and (pid in seen or seen.append(pid)))]; notes.append(f"roster {slug}.{l} : {pid} en double -> 1 seule fois")
            where = [l for l in CURRENT_LISTS if pid in d.get(l, [])]
            if len(where) > 1:
                keep = want if want in where else where[0]
                for l in where:
                    if l != keep: d[l].remove(pid)
                notes.append(f"roster {slug} : {pid} listé dans {' + '.join(where)} -> {keep} seulement (catégorie « {p['type']} »)")
        notes += tidy_hist(p)
    return notes or ["Rien à nettoyer."]

def repoint(old, new, G, site, credits, club):
    """Réécrit toutes les références à l'id `old` vers `new`. Retourne les notes et les références non réécrites (à vérifier)."""
    notes = []
    for slug, d in G["data"].items():
        for l in LISTS:
            if old in d.get(l, []):
                lst = d[l]; i = lst.index(old)
                if new in lst: lst.pop(i)
                else: lst[i] = new
                notes.append(f"roster {slug}.{l}")
        for a in d.get("awards", []):
            if a.get("pl") == old: a["pl"] = new; notes.append(f"{slug}.awards")
        for l in ("titles", "results", "awards"):
            for e in d.get(l, []):
                if old in e.get("ids", []): e["ids"] = list(dict.fromkeys(new if x == old else x for x in e["ids"])); notes.append(f"{slug}.{l}.ids")
        cur = {x for l in CURRENT_LISTS for x in d.get(l, [])}
        for l in ("former", "inactive"):
            if new in d.get(l, []) and new in cur: d[l].remove(new); notes.append(f"{slug} : {new} retiré de {l} (il est dans un roster actuel)")
    def fix_site(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "ids" and isinstance(v, dict):
                    for kk, vv in v.items():
                        if vv == old: v[kk] = new; notes.append(f"site.hero.ids.{kk}")
                else: fix_site(v)
        elif isinstance(o, list): [fix_site(x) for x in o]
    fix_site(site)
    if credits is not None and old in credits:
        c = credits.pop(old)
        if new not in credits: credits[new] = c
        notes.append("photo-credits")
    manual = []
    if club is not None and f'"{old}"' in json.dumps(club, ensure_ascii=False):
        def fix_club(o):
            if isinstance(o, dict) and old in o and new not in o:
                o2 = {(new if k == old else k): v for k, v in o.items()}; o.clear(); o.update(o2); return True
            if isinstance(o, dict): return any([fix_club(v) for v in list(o.values())])
            if isinstance(o, list): return any([fix_club(v) for v in o])
            return False
        if fix_club(club): notes.append("club.json (clé)")
        if f'"{old}"' in json.dumps(club, ensure_ascii=False): manual.append(f"club.json cite encore « {old} » : à vérifier à la main")
    return notes, manual

def union_rows(a, b, key=None):
    out = [copy.deepcopy(x) for x in a]
    for x in b:
        if x in out: continue
        if key and any(key(y) == key(x) for y in out): continue
        out.append(copy.deepcopy(x))
    return out

def op_merge(P, G, site, credits, club, keep, drop):
    if keep == drop: die("GARDER et ABSORBER sont le même profil")
    k, d = person(P, keep), person(P, drop); notes, manual = [], []
    for f in ("real", "nat", "num", "photo", "bio", "born", "earn", "role"):
        kv, dv = k.get(f, ""), d.get(f, "")
        if not kv and dv: k[f] = dv; notes.append(f"{f} repris de {drop} : {short(dv, 50)}")
        elif kv and dv and kv != dv and f in ("real", "nat", "bio", "photo", "num"): manual.append(f"{f} différent : conservé « {short(kv, 40)} » (absorbé : « {short(dv, 40)} »)")
    if k["type"] != d["type"]: manual.append(f"catégories différentes : {keep} reste « {k['type']} » (absorbé : « {d['type']} »)")
    if "Actuel" in (k["status"], d["status"]) and k["status"] != "Actuel": k["status"] = "Actuel"; notes.append("statut -> Actuel")
    js = [x for x in (k.get("join"), d.get("join")) if x]
    if js and k.get("join") != min(js): k["join"] = min(js); notes.append(f"date d'arrivée -> {min(js)}")
    for g in d["games"]:
        if g not in k["games"]: k["games"].append(g); notes.append(f"jeu ajouté : {g}")
    n0 = len(k["hist"]); k["hist"] = union_rows(k["hist"], d["hist"]); notes.append(f"historique : +{len(k['hist']) - n0} ligne(s)") if len(k["hist"]) > n0 else None
    n0 = len(k["lq"]); k["lq"] = union_rows(k["lq"], d["lq"]); notes.append(f"liens Liquipedia : +{len(k['lq']) - n0}") if len(k["lq"]) > n0 else None
    n0 = len(k["stats"]); k["stats"] = union_rows(k["stats"], d["stats"], key=lambda s: s[0]); notes.append(f"stats : +{len(k['stats']) - n0}") if len(k["stats"]) > n0 else None
    for f in ("career", "ext"):
        if d.get(f): k[f] = union_rows(k.get(f, []), d[f], key=lambda x: (x.get("g"), x.get("k"), x.get("d") or x.get("start"), lib.norm(x.get("c") or x.get("team")), x.get("p"), x.get("a"))); notes.append(f"{f} réunis")
    if d.get("sources"): k["sources"] = {**d["sources"], **k.get("sources", {})}
    n, m = repoint(drop, keep, G, site, credits, club); notes += n; manual += m
    al = k.setdefault("aliases", [])
    for x in [d["pseudo"], drop] + list(d.get("aliases", [])):
        if x and lib.norm(x) != lib.norm(k["pseudo"]) and lib.norm(x) not in {lib.norm(y) for y in al}: al.append(x)
    if not al: del k["aliases"]
    else: notes.append("autres noms (aliases) : " + ", ".join(al) + " — les scripts reconnaîtront ces pseudos comme ce profil")
    del P[drop]; notes.append(f"profil « {drop} » supprimé")
    if d.get("photo") and d["photo"] != k.get("photo") and not any(q.get("photo") == d["photo"] for q in P.values()):
        manual.append(f"le fichier {d['photo']} n'est plus utilisé (à supprimer si inutile)")
    return notes, manual

def op_rename(P, G, site, credits, club, old, new):
    person(P, old)
    if not re.match(r"^[a-z0-9-]+$", new): die("le nouvel id ne peut contenir que a-z, 0-9 et -")
    if new in P: die(f"l'id « {new} » existe déjà (pour réunir deux profils, utiliser « merge »)")
    items = [(new if k == old else k, v) for k, v in P.items()]; P.clear(); P.update(items); P[new]["id"] = new
    notes, manual = repoint(old, new, G, site, credits, club)
    if P[new].get("photo") and os.path.basename(P[new]["photo"]) not in (f"{new}.webp",): manual.append(f"la photo s'appelle toujours « {P[new]['photo']} » (le nom n'a pas besoin de changer)")
    return [f"id {old} -> {new}"] + notes, manual

def op_roster(P, G, pid, slug, lst, action):
    person(P, pid)
    if slug not in G["data"]: die(f"jeu « {slug} » inconnu : {', '.join(G['data'])}")
    if lst not in LISTS: die("liste : " + ", ".join(LISTS))
    d = G["data"][slug]; L = d.setdefault(lst, []); notes = []
    if action == "add":
        if pid in L: return [f"{pid} est déjà dans {slug}.{lst}"]
        L.append(pid); notes.append(f"{slug}.{lst} : + {pid}")
        if lst in CURRENT_LISTS:
            for o in ("former", "inactive"):
                if pid in d.get(o, []): d[o].remove(pid); notes.append(f"{slug}.{o} : - {pid}")
    elif action == "remove":
        if pid not in L: return [f"{pid} n'est pas dans {slug}.{lst}"]
        L.remove(pid); notes.append(f"{slug}.{lst} : - {pid}")
    else: die("action : add | remove")
    return notes

def run(a):
    P, G, site = lib.load("persons"), lib.load("games"), lib.load("site")
    cpath = os.path.join(lib.DATA, "photo-credits.json"); credits = lib.load("photo-credits") if os.path.exists(cpath) else None
    club = lib.load("club"); before = copy.deepcopy((P, G, site, credits, club)); manual = []; op = a.op; x = a.args
    need = {"set": 3, "append": 3, "remove": 3, "category": 2, "merge": 2, "rename": 2, "roster": 4, "leave": 1, "cleanup": 1}
    if op not in need: die(f"opération « {op} » inconnue : {', '.join(need)}")
    if len(x) < need[op]: die(f"« {op} » attend {need[op]} argument(s), reçu {len(x)}")
    if op == "set": notes = op_set(P, x[0], x[1], " ".join(x[2:]) if len(x) > 3 else x[2])
    elif op == "append": notes = op_append(P, *x[:3])
    elif op == "remove": notes = op_remove(P, *x[:3])
    elif op == "category": notes = op_category(P, G, x[0], x[1], a.role)
    elif op == "merge": notes, manual = op_merge(P, G, site, credits, club, x[0], x[1])
    elif op == "rename": notes, manual = op_rename(P, G, site, credits, club, x[0], x[1])
    elif op == "leave": notes = op_leave(P, G, x[0], (x[1] if len(x) > 1 else "").strip(), (x[2] if len(x) > 2 else "").strip())
    elif op == "cleanup": notes = op_cleanup(P, G, x[0])
    else: notes = op_roster(P, G, *x[:4])
    for pid2, p in P.items():
        if before[0].get(pid2) != p: check_person(p)
    print(f"Opération « {op} » :"); [print("  ✔", n) for n in notes]
    if manual: print("À vérifier / décider à la main :"); [print("  ⚠", m) for m in manual]
    if (P, G, site, credits, club) == before: print("Aucun changement."); return notes, manual
    if a.dry_run: print("\n(--dry-run : rien n'est écrit)"); return notes, manual
    for name, now, was in (("persons", P, before[0]), ("games", G, before[1]), ("site", site, before[2]), ("club", club, before[4]), ("photo-credits", credits, before[3])):
        if now is not None and now != was: lib.save(name, now)   # seuls les fichiers réellement modifiés sont réécrits
    return notes, manual

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("op"); ap.add_argument("args", nargs="*"); ap.add_argument("--role", default=""); ap.add_argument("--dry-run", action="store_true")
    run(ap.parse_args())
