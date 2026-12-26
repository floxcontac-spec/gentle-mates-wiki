#!/usr/bin/env python3
"""Force la une de l'accueil (site.json > hero.forcer). Lancé par le formulaire « Une de l'accueil »."""
import datetime, json, os, re, sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    path = os.path.join(ROOT, "data/site.json")
    texte = open(path, encoding="utf-8").read()
    persons = json.load(open(os.path.join(ROOT, "data/persons.json"), encoding="utf-8"))
    tableau = os.environ.get("TABLEAU", "automatique").strip()
    noms = [n.strip().lower() for n in os.environ.get("JOUEURS", "").split(",") if n.strip()]
    victoire = os.environ.get("VICTOIRE") == "true"
    index = {cle.lower(): i for i, p in persons.items() for cle in (i, p["pseudo"])}
    inconnus = [n for n in noms if n not in index or not persons[index[n]].get("photo")]
    if inconnus: sys.exit("Joueur inconnu ou sans photo : " + ", ".join(inconnus))
    ids = list(dict.fromkeys(index[n] for n in noms))
    if len(ids) > 5: sys.exit("5 joueurs maximum")
    forcer = None
    if ids or tableau != "automatique":
        forcer = {"joueurs": ids} if ids else {"une": tableau}
        if victoire:   # une simulation s'arrête seule à la fin de la journée (heure de Paris)
            forcer.update(victoire=True, jusqu_au=datetime.datetime.now(ZoneInfo("Europe/Paris")).date().isoformat())
    elif victoire:
        sys.exit("Simulation victoire : choisis aussi un tableau ou des joueurs")
    texte = re.sub(r'\n    "forcer": [^\n]*', "", texte)
    if forcer:
        texte = texte.replace('"hero": {', '"hero": {\n    "forcer": ' + json.dumps(forcer) + ",", 1)
    json.loads(texte)
    open(path, "w", encoding="utf-8").write(texte)
    print("Une :", forcer or "automatique")
    resume = os.environ.get("GITHUB_STEP_SUMMARY")   # affiché sur la page du lancement
    if resume:
        with open(resume, "a", encoding="utf-8") as fh:
            fh.write(f"### Une enregistrée : {forcer or 'rotation normale (aucun choix)'}\n"
                     f"Reçu du formulaire : tableau `{tableau}`, joueurs `{', '.join(noms) or '-'}`, simulation `{victoire}`\n")

if __name__ == "__main__":
    main()
