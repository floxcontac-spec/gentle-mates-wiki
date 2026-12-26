#!/usr/bin/env python3
"""Prépare les photos de la une : images/hero/<id>.webp (tête à la même échelle) et data/hero-images.json
(contour de chaque joueur, pour le clic et le survol). Lancé par deploy.yml ; les photos d'origine ne changent pas.
Besoin : pip install "opencv-python-headless<5" numpy pillow"""
import json, os, sys
import cv2, numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FACE, TOP = 600, 900, 150, 130   # toile commune ; largeur et haut du visage

def cheveux(im):
    """Cheveux coupés par le bord haut : ajoute des mèches irrégulières (texture décalée, sans effet miroir)."""
    a = np.array(im); xs = np.where(a[0, :, 3] > 40)[0]
    if len(xs) < 12: return im, 0
    add = int(min(34, (xs[-1] - xs[0]) * .14))
    b = np.zeros((a.shape[0] + add, a.shape[1], 4), np.uint8); b[add:] = a
    c, r, rng = (xs[0] + xs[-1]) / 2, (xs[-1] - xs[0]) / 2 + 1, np.random.default_rng(3)
    meches = np.convolve(rng.uniform(-1, 1, a.shape[1] + 8), np.ones(4) / 4, "same")
    for x in range(xs[0], xs[-1] + 1):
        h = int(np.clip(add * max(0, 1 - ((x - c) / r) ** 2) ** .45 + meches[x] * 9 + rng.uniform(-2, 2), 0, add))
        for k in range(1, h + 1):
            # même sens que la photo : on recopie la bande située juste sous le bord, penchée comme des mèches
            sx = int(np.clip(x + k // 3 + rng.integers(-1, 2), xs[0], xs[-1]))
            px = a[2 + (h - k) % 16, sx].copy()
            px[3] = int(px[3] * min(1, (h - k + 1) / 5)); b[add - k, x] = px
    return Image.fromarray(b), add

def visage(cas, im):
    bg = Image.new("RGBA", im.size, (128, 128, 128, 255)); bg.alpha_composite(im)
    gris = cv2.cvtColor(np.array(bg.convert("RGB")), cv2.COLOR_RGB2GRAY)
    f = [r for r in cas.detectMultiScale(gris, 1.05, 6, minSize=(40, 40)) if r[1] < im.height * .45]
    return [int(v) for v in max(f, key=lambda r: r[2])[:3]] if f else None

def contour(im):
    """Silhouette un peu élargie, en pourcentages (clip-path CSS)."""
    m = (np.array(im)[:, :, 3] > 40).astype(np.uint8)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29)))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    pts = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 3, True)[:, 0]
    return "polygon(" + ",".join(f"{x*100/W:.1f}% {y*100/H:.1f}%" for x, y in pts) + ")"

def main():
    load = lambda f: json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8"))
    persons, games, site = load("persons.json"), load("games.json")["data"], load("site.json")
    reglages = site["hero"].get("reglages", {})
    cas = cv2.CascadeClassifier(os.environ.get("CASCADE") or cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    if cas.empty(): sys.exit("Détecteur de visages introuvable")
    os.makedirs(os.path.join(ROOT, "images/hero"), exist_ok=True)
    out = {}
    for pid in dict.fromkeys(i for d in games.values() for i in d.get("players", [])):
        photo = persons.get(pid, {}).get("photo")
        autre = site["hero"].get("photos", {}).get(pid)   # photo propre à la une
        if autre and os.path.exists(os.path.join(ROOT, autre)): photo = autre
        if not photo: continue
        src = Image.open(os.path.join(ROOT, photo)).convert("RGBA")
        src, add = cheveux(src)
        f = reglages.get(pid)            # [x, y, largeur] du visage dans la photo, si la détection se trompe
        if f: f = [f[0], f[1] + add, f[2]]
        else: f = visage(cas, src)
        if not f:
            print(f"::warning::{pid} : visage non trouvé, à ajouter dans site.json > hero.reglages"); continue
        x, y, w = f; s = FACE / w
        r = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
        im = Image.new("RGBA", (W, H)); im.paste(r, (round(W / 2 - (x + w / 2) * s), round(TOP - y * s)))
        im.save(os.path.join(ROOT, f"images/hero/{pid}.webp"), quality=90)
        plein = (np.array(im)[:, :, 3] > 40).sum(1)        # dernière ligne où le corps est encore large
        out[pid] = [contour(im), int(np.where(plein > plein.max() * .45)[0].max())]
    with open(os.path.join(ROOT, "data/hero-images.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh)
    print(f"{len(out)} photos préparées")

if __name__ == "__main__":
    main()
