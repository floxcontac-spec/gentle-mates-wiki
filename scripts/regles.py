#!/usr/bin/env python3
"""Règles permanentes du site. Appliquées à chaque enregistrement (lib.save) et à chaque import.

1. Call of Duty : rien qui date d'avant le 04/12/2024 n'est attribué à Gentle Mates ni ne vient des
   Los Angeles Guerrillas (la franchise ne lui appartenait pas avant cette date).
   Exception : l'équipe « Gentle Mates » de l'été 2024, qui était bien celle du club.
2. Les cofondateurs ne sont pas des joueurs Rocket League.

  regles.py [--essai]   nettoie les données actuelles (--essai : montre sans écrire)"""
import json, re, sys

DEBUT_COD = "2024-12-04"
EQUIPE_M8_2024 = ("2024-07-30", "2024-08-16")   # mettre None pour supprimer aussi cette équipe
COFONDATEURS = ("brawks", "gotaga", "squeezie")
COD = ("call-of-duty", "Call of Duty")
RL = ("rocket-league", "Rocket League")

def _n(t): return re.sub(r"[^a-z0-9]", "", str(t or "").lower())
def lag(team): return "guerrillas" in _n(team)
def avant(d): return bool(d) and d < DEBUT_COD[:len(d)]
def m8_2024(team, d): return bool(EQUIPE_M8_2024) and _n(team) in ("", "gentlemates") and EQUIPE_M8_2024[0] <= (d or "") <= EQUIPE_M8_2024[1]

def interdit_palmares(e):
    """Ligne du palmarès d'ÉQUIPE Call of Duty."""
    return avant(e.get("d")) and not m8_2024(e.get("tm"), e.get("d"))

def interdit_carriere(pid, c):
    if pid in COFONDATEURS and c.get("g") in RL: return True
    return c.get("g") in COD and avant(c.get("d")) and lag(c.get("tm"))

def ligne_hist(pid, h):
    """Retourne la ligne d'historique à garder (éventuellement raccourcie), ou None."""
    if pid in COFONDATEURS and h[0] in RL: return None
    if h[0] not in COD: return h
    start, end, team = h[4], h[5], h[1]
    if avant(end) and not m8_2024(team, end): return None
    if lag(team) and avant(start): return h[:4] + [DEBUT_COD] + h[5:]
    return h

def interdit_ext(pid, x):
    if pid in COFONDATEURS and x.get("g") in RL: return True
    return x.get("g") in COD and lag(x.get("team")) and (avant(x.get("start")) or avant(x.get("end")))

def nettoyer_personnes(P):
    out = []
    for pid, p in P.items():
        for key, bad in (("career", interdit_carriere), ("ext", interdit_ext)):
            if key in p:
                keep = [x for x in p[key] if not bad(pid, x)]
                if len(keep) != len(p[key]): out.append(f"{pid} : {len(p[key]) - len(keep)} ligne(s) « {key} » retirée(s)"); p[key] = keep
        if "hist" in p:
            keep = [y for y in (ligne_hist(pid, h) for h in p["hist"]) if y]
            if keep != p["hist"]: out.append(f"{pid} : historique corrigé"); p["hist"] = keep
        if pid in COFONDATEURS:
            before = json.dumps(p, sort_keys=True)
            p["games"] = [g for g in p.get("games", []) if g not in RL]
            p["lq"] = [l for l in p.get("lq", []) if l[0] not in RL]
            p.update(type="staff", role="Cofondateur")
            if json.dumps(p, sort_keys=True) != before: out.append(f"{pid} : cofondateur, plus joueur Rocket League")
    return out

def nettoyer_jeux(G):
    out = []
    d = G.get("data", {}).get("call-of-duty", {})
    for kind in ("titles", "results", "awards"):
        if kind in d:
            keep = [e for e in d[kind] if not interdit_palmares(e)]
            if len(keep) != len(d[kind]): out.append(f"Call of Duty : {len(d[kind]) - len(keep)} ligne(s) « {kind} » retirée(s)"); d[kind] = keep
    for t in d.get("teams", []):
        # la création et les gains de la franchise incluaient l'époque des Los Angeles Guerrillas
        if lag(t.get("name")) and avant(t.get("created")):
            t.update(created=DEBUT_COD, win=""); out.append(f"{t['name']} : création au {DEBUT_COD}, gains cumulés effacés")
    rl = G.get("data", {}).get("rocket-league", {})
    for k in ("players", "coaches", "staff", "former", "inactive"):
        if any(x in COFONDATEURS for x in rl.get(k, [])):
            rl[k] = [x for x in rl[k] if x not in COFONDATEURS]; out.append(f"Rocket League « {k} » : cofondateurs retirés")
    return out

def nettoyer(name, obj):
    if name == "persons": return nettoyer_personnes(obj)
    if name == "games": return nettoyer_jeux(obj)
    return []

def filtrer(items):
    """Écarte d'un import les éléments contraires aux règles (ils ne sont ni proposés ni publiés)."""
    keep = []
    for it in items:
        op = it["op"]
        if op["do"] == "add":
            target, e = op["target"], op["entry"]
            if target[0] == "games" and target[1] == "call-of-duty" and interdit_palmares(e): continue
            if target[0] == "career" and interdit_carriere(target[1], e): continue
        elif op["do"] == "ext_add" and interdit_ext(op["pid"], op["row"]): continue
        elif op["do"] == "hist_add":
            row = ligne_hist(op["pid"], op["row"])
            if not row: continue
            op["row"] = row
        keep.append(it)
    return keep

def main():
    import lib
    dry = "--essai" in sys.argv
    out = []
    P, G = lib.load("persons"), lib.load("games")
    out += nettoyer_personnes(P); out += nettoyer_jeux(G)
    if out and not dry:
        import profils_maj as pm
        flags = lib.load("flags")
        for p in P.values(): pm.set_bio(p, G, flags.get("names_fr", {})) if p.get("bio") else None
        lib.save("persons", P); lib.save("games", G)
    print(f"{len(out)} correction(s)" + (" (essai : rien n'est écrit)" if dry else ""))
    for line in out: print("-", line)

if __name__ == "__main__": main()
