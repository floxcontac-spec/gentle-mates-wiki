"""Tests hors-ligne de scripts/add_news.py."""
import argparse, contextlib, io, os, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.dirname(HERE); PROJECT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import lib, add_news
from PIL import Image

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(PROJECT, "data"), os.path.join(self.tmp, "data")); os.makedirs(os.path.join(self.tmp, "images/news"))
        self.old = (lib.ROOT, lib.DATA); lib.ROOT = self.tmp; lib.DATA = os.path.join(self.tmp, "data")
        N = lib.load("news"); self.before = len(N)
    def tearDown(self): lib.ROOT, lib.DATA = self.old; shutil.rmtree(self.tmp)
    def img(self, name, size=(800, 400), fmt=None):
        Image.new("RGB", size, (200, 30, 90)).save(os.path.join(self.tmp, "images/news", name), fmt)
    def run_(self, title="Grande annonce", image="Annonce.png", article="Premier.||Second.", date="2026-12-20", dry=False, replace=False):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): add_news.run(argparse.Namespace(title=title, image=image, article=article, date=date, dry_run=dry, replace=replace))
        return buf.getvalue()
    def N(self): return lib.load("news")

    def test_ajoute_en_tete_avec_ratio(self):
        self.img("Annonce.png", (800, 400)); out = self.run_()
        n = self.N()[0]
        self.assertEqual((n["id"], n["title"], n["date"], n["img"], n["w"], n["h"]), ("grande-annonce", "Grande annonce", "2026-12-20", "images/news/Annonce.webp", 800, 400))
        self.assertEqual(n["text"], ["Premier.", "Second."]); self.assertIn("paysage", out)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "images/news/Annonce.webp"))); self.assertFalse(os.path.exists(os.path.join(self.tmp, "images/news/Annonce.png")))
        self.assertEqual(len(self.N()), self.before + 1)
    def test_grande_image_reduite_sans_changer_le_ratio(self):
        self.img("Big.jpg", (3200, 1800)); self.run_(image="big.JPG")
        n = self.N()[0]; self.assertEqual((n["w"], n["h"]), (1600, 900))
        self.assertEqual(Image.open(os.path.join(self.tmp, n["img"])).size, (1600, 900))
    def test_portrait(self):
        self.img("P.png", (600, 900)); self.assertIn("portrait", self.run_(image="P.png"))
    def test_webp_leger_garde_son_nom(self):
        self.img("ok.webp", (500, 500), "WEBP"); self.run_(image="ok.webp"); self.assertEqual(self.N()[0]["img"], "images/news/ok.webp")
    def test_article_depuis_fichier(self):
        self.img("a.png"); open(os.path.join(self.tmp, "images/news/art.txt"), "w", encoding="utf-8").write("Ligne un\nsuite.\n\nParagraphe deux.\n")
        self.run_(image="a.png", article="art.txt")
        self.assertEqual(self.N()[0]["text"], ["Ligne un suite.", "Paragraphe deux."]); self.assertFalse(os.path.exists(os.path.join(self.tmp, "images/news/art.txt")))
    def test_separateur_antislash_n(self):
        self.img("a.png"); self.run_(image="a.png", article="Un\\nDeux\\n\\nTrois"); self.assertEqual(self.N()[0]["text"], ["Un", "Deux", "Trois"])
    def test_essai_a_blanc_n_ecrit_rien(self):
        self.img("a.png"); self.run_(image="a.png", dry=True)
        self.assertEqual(len(self.N()), self.before); self.assertTrue(os.path.exists(os.path.join(self.tmp, "images/news/a.png")))
    def test_doublon_refuse(self):
        self.img("a.png"); self.run_(image="a.png"); self.img("b.png")
        with self.assertRaises(SystemExit): self.run_(title="GRANDE annonce", image="b.png")
        self.assertEqual(len(self.N()), self.before + 1)
    def test_image_introuvable(self):
        with self.assertRaises(SystemExit) as c: self.run_(image="nope.png")
        self.assertIn("introuvable", str(c.exception))
    def test_date_invalide(self):
        self.img("a.png")
        with self.assertRaises(SystemExit): self.run_(image="a.png", date="demain")
    def test_champs_obligatoires(self):
        self.img("a.png")
        for k in ({"title": " "}, {"article": " "}):
            with self.assertRaises(SystemExit): self.run_(image="a.png", **k)
    def test_texte_saisi_trop_long_refuse(self):
        self.img("a.png")
        with self.assertRaises(SystemExit) as c: self.run_(image="a.png", article="mot " * 300)
        self.assertIn("1024", str(c.exception)); self.assertEqual(len(self.N()), self.before)
    def test_long_article_par_fichier(self):
        self.img("a.png"); txt = "\n\n".join(["Paragraphe numéro %d. " % i + "mot " * 80 for i in range(8)])
        with open(os.path.join(self.tmp, "images/news/long.txt"), "w", encoding="utf-8") as f: f.write(txt)
        self.run_(image="a.png", article="long.txt"); self.assertEqual(len(self.N()[0]["text"]), 8)
    def test_remplacer_garde_image_date_et_place(self):
        self.img("a.png"); self.run_(image="a.png", date="2026-12-13"); self.img("b.png"); self.run_(title="Autre", image="b.png", date="2026-12-14")
        out = self.run_(image=None, article="Nouveau texte complet.", date=None, replace=True)
        N = self.N(); n = next(x for x in N if x["id"] == "grande-annonce")
        self.assertEqual((n["text"], n["img"], n["date"]), (["Nouveau texte complet."], "images/news/a.webp", "2026-12-13"))
        self.assertEqual([x["id"] for x in N][:2], ["autre", "grande-annonce"]); self.assertIn("remplacée", out)
        self.assertEqual(len(N), self.before + 2)
    def test_remplacer_titre_inconnu(self):
        with self.assertRaises(SystemExit): self.run_(title="Fantôme", image=None, replace=True)
    def test_doublon_indique_remplacer(self):
        self.img("a.png"); self.run_(image="a.png")
        with self.assertRaises(SystemExit) as c: self.run_(image=None)
        self.assertIn("remplacer", str(c.exception))
    def test_validate_accepte_le_resultat(self):
        import subprocess
        self.img("a.png"); self.run_(image="a.png")
        dst = os.path.join(self.tmp, "site"); shutil.copytree(PROJECT, dst, ignore=shutil.ignore_patterns(".git"))
        shutil.copy(os.path.join(self.tmp, "data/news.json"), os.path.join(dst, "data/news.json")); shutil.copytree(os.path.join(self.tmp, "images/news"), os.path.join(dst, "images/news"), dirs_exist_ok=True)
        r = subprocess.run([sys.executable, os.path.join(dst, "scripts/validate.py")], capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

if __name__ == "__main__": unittest.main()
