#!/usr/bin/env python3
"""Optimise UNIQUEMENT images/players/ (jamais les logos ni images/other). Ne touche pas aux fichiers déjà légers.
   --check : ne modifie rien, sort en erreur si un fichier dépasse les limites (CI)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import ROOT, load, save
from PIL import Image
cfg = load("sources")["photos"]; MAXW, Q, MAXB = cfg["max_width"], cfg["webp_quality"], 150_000
d = os.path.join(ROOT, "images/players"); bad = []; changed = 0; renamed = {}
for f in sorted(os.listdir(d)):
    if not f.lower().endswith((".webp", ".png", ".jpg", ".jpeg")): continue
    p = os.path.join(d, f); im = Image.open(p)
    heavy = os.path.getsize(p) > MAXB or im.width > MAXW or not f.endswith(".webp")
    if not heavy: continue
    if "--check" in sys.argv: bad.append(f); continue
    im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
    if im.width > MAXW: im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
    out = os.path.splitext(p)[0] + ".webp"; tmp = out + ".tmp"
    im.save(tmp, "WEBP", quality=Q, method=6)
    if os.path.getsize(tmp) < os.path.getsize(p) or not p.endswith(".webp"):
        os.replace(tmp, out); changed += 1
        if out != p: os.remove(p); renamed["images/players/" + f] = "images/players/" + os.path.basename(out)
        print("optimisé", f)
    else: os.remove(tmp)
if renamed:   # png / jpg -> webp : les fiches qui pointaient vers l'ancien fichier suivent le nouveau nom
    P = load("persons"); n = 0
    for p_ in P.values():
        if p_.get("photo") in renamed: p_["photo"] = renamed[p_["photo"]]; n += 1
    if n: save("persons", P); print(f"{n} fiche(s) : chemin de la photo mis à jour (png/jpg -> webp)")
if bad: print("à optimiser :", ", ".join(bad)); sys.exit(1)
print(f"{changed} fichier(s) optimisé(s)")
