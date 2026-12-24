#!/usr/bin/env python3
"""Met à jour TOUTES les fiches depuis Liquipedia (identité, équipes, palmarès, distinctions, autres pseudos, biographie).

  profils_maj.py preparer --action lancer|continuer|annuler|du [--heure 05:00] [--jeux valorant,fortnite] [--ids a,b] [--essai]
  profils_maj.py lot       traite les fiches suivantes de la file (scripts/profils_file.json)
  profils_maj.py douteux   applique les cas douteux des fiches signalées (pour la Pull Request)
  profils_maj.py essai [--jeux …] [--ids a,b]   montre les changements sans rien écrire

--jeux : un ou plusieurs jeux séparés par des virgules (vide = tous)."""
import argparse, copy, hashlib, json, os, re, sys, time, traceback
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
import lib, edit_person as ep, liquipedia as lq, import_liquipedia as il, palmares_auto as pa

FILE = os.path.join(lib.ROOT, "scripts", "profils_file.json")
PARIS = ZoneInfo("Europe/Paris")
TAILLE, BUDGET = 10, 30 * 60        # fiches par lot, durée maximale d'un lot (secondes)
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()

class Bloque(Exception): pass

def now(): return datetime.now(PARIS)

def read_state():
    try:
        with open(FILE, encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError: return {"quand": "", "restants": [], "a_verifier": []}

def write_state(s):
    with open(FILE, "w", encoding="utf-8") as f: json.dump(s, f, ensure_ascii=False, indent=2); f.write("\n")

def next_time(text, ref):
    """« 05:00 », « 5h », « 5h30 » : prochaine occurrence, heure de Paris."""
    m = re.fullmatch(r"(\d{1,2})\s*(?:[h:]\s*(\d{2})?)?", text.strip().lower())
    if not m or int(m.group(1)) > 23 or int(m.group(2) or 0) > 59: il.die(f"heure « {text} » invalide (ex. 05:00 ou 5h30)")
    t = ref.replace(hour=int(m.group(1)), minute=int(m.group(2) or 0), second=0, microsecond=0)
    return t if t > ref else t + timedelta(days=1)

def output(name, value):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"{name}={value}\n")

def ids_of(text, P):
    ids = [x for x in re.split(r"[\s,;]+", (text or "").strip()) if x]
    bad = [x for x in ids if x not in P]
    if bad: il.die(f"fiche(s) inconnue(s) : {', '.join(bad)}")
    return ids or list(P)

def names_of(G, slugs):
    """Noms affichés des jeux choisis, avec les sous-jeux de combat."""
    names = {il.game_name(G, s) for s in slugs}
    if "fighting-games" in slugs: names |= {g[1] for g in G["fighting_games_subgames"]}
    return names

def link_names(G, slugs):
    """Noms des liens Liquipedia à lire : les fiches Academy utilisent leur lien « Call of Duty »."""
    return names_of(G, slugs) | ({il.game_name(G, "call-of-duty")} if lq.ACADEMY_SLUG in slugs else set())

def select_ids(ids, jeux, P, G):
    """Fiches demandées (toutes par défaut), limitées aux joueurs et au staff des jeux choisis."""
    out, slugs = ids_of(ids, P), pa.games_of(jeux, G)
    if not slugs: return out
    names = names_of(G, slugs)
    out = [x for x in out if names & set(P[x].get("games", []) + [l[0] for l in P[x].get("lq", [])])]
    if not out: il.die("aucune fiche pour ces jeux")
    return out

def later(hours):
    """Reprise automatique si le job en cours est annulé ou plante (il dure au plus 6 h)."""
    return (now() + timedelta(hours=hours)).isoformat(timespec="minutes")

def preparer(action, heure="", ids="", essai=False, ref=None, jeux=""):
    ref = ref or now(); s = read_state(); go = False
    if action == "du":
        go = bool(s["quand"] and s["restants"] and datetime.fromisoformat(s["quand"]) <= ref)
        if go: s["quand"] = later(7); write_state(s)          # réservé : pas de second lancement
    elif action == "annuler":
        write_state({"quand": "", "restants": [], "a_verifier": []}); il.emit("Programmation annulée.")
    elif essai:
        select_ids(ids, jeux, lib.load("persons"), lib.load("games"))     # vérifie la saisie tout de suite
        if heure: il.die("l'essai à blanc se lance tout de suite : laisser « heure » vide")
        go = True
    else:
        if action == "continuer":
            if not s["restants"] and not s["a_verifier"]: il.die("rien à continuer")
        else:
            G = lib.load("games")
            s = {"quand": "", "jeux": pa.games_of(jeux, G), "restants": select_ids(ids, jeux, lib.load("persons"), G), "a_verifier": []}
        t = next_time(heure, ref) if heure else ref
        go = not heure
        s["quand"] = t.isoformat(timespec="minutes") if heure else later(7); write_state(s)
        il.emit(f"{len(s['restants'])} fiche(s) " + (f"programmée(s) pour le {t:%d/%m à %H:%M} (heure de Paris)." if heure else "à traiter maintenant."))
    output("go", "true" if go else "false")

# ---------------------------------------------------------------- une fiche
def code(pid, it):
    return hashlib.sha1(json.dumps([pid, it["cat"], it["label"]], ensure_ascii=False).encode()).hexdigest()[:8]

def is_doubtful(it, P, today):
    op, st = it["op"], it["status"]
    row = op.get("entry") or op.get("row") or {}
    d = row[4] if isinstance(row, list) else row.get("d") or row.get("start") or ""
    if st == "incertain" or d > today: return True
    if op["do"] == "hist_add" and not op["row"][2]: return P[op["pid"]]["type"] != "player"
    if st != "conflit": return False
    if it["cat"] == "identite": return True                        # nom, naissance, nationalité : risque d'erreur de personne
    if op["do"] == "patch" and op["ref"][0] == "games": return True  # le palmarès d'équipe est géré par les pages d'équipe
    if op["do"] == "hist_patch" and "4" in op["set"]:
        return il.day_gap(op["ref"][2][4], op["set"]["4"]) > 31     # probablement un autre passage
    return False

def date_fr(d):
    try: x = date.fromisoformat(d)
    except ValueError: return d
    return f"{'1er' if x.day == 1 else x.day} {MOIS[x.month - 1]} {x.year}"

def biography(p, G, pays):
    """Biographie rédigée uniquement à partir des données de la fiche (rien n'est inventé)."""
    nat = pays.get(p.get("nat"), p.get("nat") or "")
    out = [p["pseudo"] + (f" ({p['real']})" if p.get("real") else "") + (f", {nat}" if nat else "") + "."]
    if p.get("born"): out.append(f"Date de naissance : {date_fr(p['born'])}.")
    for h in sorted(p.get("hist", []), key=lambda h: h[4] or ""):
        span = (f"du {date_fr(h[4])} au {date_fr(h[5])}" if h[4] and h[5] else f"depuis le {date_fr(h[4])}" if h[4] and h[6] != "former"
                else f"jusqu’au {date_fr(h[5])}" if h[5] else "")
        out.append(f"Gentle Mates, {h[0]} ({h[2] or p.get('role', '')})" + (f" : {span}." if span else "."))
    other = list(dict.fromkeys(x["team"] for x in sorted(p.get("ext", []), key=lambda x: x.get("start") or "")))
    if other: out.append(f"Autres équipes : {', '.join(other)}.")
    me = lib.norm(p["pseudo"])
    wins = sum(p["id"] in t.get("ids", []) or me in [lib.norm(x) for x in t.get("pl", "").split(", ")]
               for d in G["data"].values() for t in d.get("titles", []))
    if wins: out.append(f"Titres enregistrés avec Gentle Mates : {wins}.")
    return " ".join(out)

def set_bio(p, G, pays):
    """Remplit une biographie vide ou précédemment générée ; un texte écrit à la main n'est jamais touché."""
    old, mark = p.get("bio", ""), p.get("sources", {}).get("bio", {}).get("auto")
    sha = lambda t: hashlib.sha1(t.encode()).hexdigest()[:12]
    if old and sha(old) != mark: return False
    new = biography(p, G, pays)
    if new == old: return False
    p["bio"] = new; p.setdefault("sources", {})["bio"] = {"auto": sha(new)}
    return True

def add_aliases(client, p, names=()):
    added = []
    for game, url in p.get("lq", []):
        if names and game not in names: continue
        wiki, title = lq.parse_url(url)
        ib = lq.template_block(client.wikitexts(wiki, [title]).get(title, ""), r"Infobox\s+(?:player|person)")
        if not ib or lib.norm(lq.clean(lq.field(ib, "id"))) not in {lib.norm(x) for x in [p["pseudo"], p["id"]] + p.get("aliases", [])}: continue
        for a in map(lq.clean, lq.field(ib, "ids").split(",")):
            if a and lib.norm(a) not in {lib.norm(x) for x in [p["pseudo"]] + p.get("aliases", [])}:
                p.setdefault("aliases", []).append(a); added.append(a)
    return added

def blocking(text): return any(x in text for x in ("(403)", "429 (limite", "injoignable"))

def process(client, P, G, flags, pid, ignored, doubtful=False, slugs=()):
    """Retourne (P, G, lignes du rapport, cas douteux). P et G reçus ne sont pas modifiés."""
    P2, G2, lines, doubt = copy.deepcopy(P), copy.deepcopy(G), [], []
    p = P2[pid]
    if p.get("lq"):
        try:
            # sans choix de jeu : tous les liens ; sinon seulement les liens des jeux choisis
            wanted = dict.fromkeys("call-of-duty" if s == lq.ACADEMY_SLUG else s for s in slugs)
            targets = [s for s in wanted if any(l[0] == il.game_name(G, s) for l in p["lq"])] if slugs else [""]
            items, warn = [], []
            for slug in targets:
                found, w = il.collect_profile(client, P2, G2, flags["svg"], pid, slug)
                items += found; warn += w
            if not targets: warn.append("aucun lien Liquipedia pour les jeux choisis")
            if any(blocking(w) for w in warn): raise Bloque(next(w for w in warn if blocking(w)))
            items = [i for i in il.unique(items) if i["status"] != "doublon" and code(pid, i) not in ignored]
            other_name = any(w.startswith("nom réel différent") for w in warn)
            for i in items:
                bad = other_name or is_doubtful(i, P2, date.today().isoformat())
                if i["op"]["do"] == "hist_add" and not i["op"]["row"][2] and p["type"] == "player": i["op"]["row"][2] = "Joueur"
                if bad: doubt.append(i)
            chosen = doubt if doubtful else [i for i in items if i not in doubt]
            il.apply(chosen, P2, G2)
            lines = [f"`{code(pid, i)}` {il.MARK[i['status']]} · {i['label']} ([source]({i['source']}))" for i in chosen]
            if not doubtful:
                al = add_aliases(client, p, link_names(G, slugs))
                if al: lines.append(f"autres pseudos : {', '.join(al)}")
        except (lq.LqError, SystemExit) as e:
            if blocking(str(e)): raise Bloque(str(e))
            return P, G, [f"❌ non mise à jour : {e}"], []
        except Bloque: raise
        except Exception as e:           # un problème sur une fiche n'arrête jamais toutes les autres
            traceback.print_exc()
            return P, G, [f"❌ non mise à jour (erreur interne {type(e).__name__} : {e})"], []
    if not doubtful and set_bio(p, G2, flags.get("names_fr", {})): lines.append("biographie mise à jour")
    try:
        ep.check_person(p)
        keys = [(c.get("g"), c.get("k"), c.get("d"), c.get("c"), c.get("p"), c.get("a")) for c in p.get("career", [])]
        if len(keys) != len(set(keys)): raise SystemExit("doublon dans « career »")
    except SystemExit as e: return P, G, [f"❌ modification refusée : {e}"], []
    return P2, G2, lines, doubt

def run(ids, client, doubtful=False, write=True, budget=None, slugs=()):
    """Traite les fiches. Retourne (ids traités, ids à vérifier, raison du blocage)."""
    P, G, flags = lib.load("persons"), lib.load("games"), lib.load("flags")
    ignored = set(lib.load("sources").get("palmares", {}).get("ignorer", []))
    done, check, blocked, report, start = [], [], "", [], time.time()
    for pid in ids:
        if budget and time.time() - start > budget: break
        if pid not in P: done.append(pid); continue
        try: P, G, lines, doubt = process(client, P, G, flags, pid, ignored, doubtful, slugs)
        except Bloque as e: blocked = str(e); break
        done.append(pid)
        if doubt: check.append(pid)
        if not P[pid].get("lq"): lines.append("aucun lien Liquipedia sur la fiche : à ajouter pour la mettre à jour")
        if lines: report += [f"\n### {pid}"] + [f"- {x}" for x in lines]
        if write:                                  # enregistré fiche par fiche
            lib.save("persons", P); lib.save("games", G)
        print(f"{len(done)}/{len(ids)} {pid}", flush=True)
    title = "Cas douteux" if doubtful else ("Mise à jour des fiches" if write else "Essai à blanc")
    head = [f"## {title} — {len(done)} fiche(s) lue(s)"]
    if doubtful: head.append("**Fusionner accepte toutes les lignes.** Pour en refuser une, ajouter son code dans `data/sources.json > palmares > ignorer`.")
    if blocked: head.append(f"Interrompu : {blocked}")
    il.emit("\n".join(head + report + ["", "Source : Liquipedia (CC BY-SA 3.0)."]))
    return done, check, blocked

def lot(client):
    s = read_state(); blocked = ""
    if s["restants"]:
        done, check, blocked = run(s["restants"][:TAILLE], client, budget=BUDGET, slugs=s.get("jeux", []))
        s["restants"] = [x for x in s["restants"] if x not in done]
        s["a_verifier"] = list(dict.fromkeys(s["a_verifier"] + check))
        s["quand"] = later(3) if blocked else later(7) if s["restants"] else ""
        write_state(s)
    output("etat", "bloque" if blocked else ("continuer" if s["restants"] else "fini"))

def main(argv=None, client=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["preparer", "lot", "douteux", "essai"])
    ap.add_argument("--action", default="lancer", choices=["lancer", "continuer", "annuler", "du"])
    ap.add_argument("--heure", default=""); ap.add_argument("--ids", default=""); ap.add_argument("--jeux", default=""); ap.add_argument("--essai", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "preparer": return preparer(a.action, a.heure.strip(), a.ids, a.essai, jeux=a.jeux)
    client = client or lq.Client()
    if a.cmd == "lot": return lot(client)
    if a.cmd == "douteux":
        s = read_state()
        return run(s["a_verifier"], client, doubtful=True, slugs=s.get("jeux", []))
    G = lib.load("games")
    run(select_ids(a.ids, a.jeux, lib.load("persons"), G), client, write=False, budget=5 * 3600, slugs=pa.games_of(a.jeux, G))

if __name__ == "__main__": main()
