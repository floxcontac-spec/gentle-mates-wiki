"""Tests : la recherche de photo regarde d'abord les images déjà présentes dans images/players/."""
import argparse, os, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.dirname(HERE); PROJECT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import lib, fetch_photos

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(PROJECT, "data"), os.path.join(self.tmp, "data")); os.makedirs(os.path.join(self.tmp, "images/players"))
        self.old = (lib.ROOT, lib.DATA, fetch_photos.ROOT); lib.ROOT = fetch_photos.ROOT = self.tmp; lib.DATA = os.path.join(self.tmp, "data")
        P = lib.load("persons")
        for p in P.values(): p["photo"] = ""
        P["zzloc"] = {"id": "zzloc", "pseudo": "ZzLoc", "real": "", "nat": "France", "type": "player", "status": "Actuel", "join": "", "games": [], "role": "Joueur", "hist": [],
                      "lq": [["TFT", "https://liquipedia.net/tft/ZzLoc"]], "bio": "", "stats": [], "photo": "", "num": ""}
        lib.save("persons", P)
    def tearDown(self): lib.ROOT, lib.DATA, fetch_photos.ROOT = self.old; shutil.rmtree(self.tmp)
    def put(self, name): open(os.path.join(self.tmp, "images/players", name), "wb").write(b"x")

class TestLocal(T):
    def test_local_photo_variantes(self):
        self.assertEqual(lib.local_photo("zzloc", "ZzLoc"), "")
        self.put("ZZLOC.png"); self.assertEqual(lib.local_photo("zzloc", "ZzLoc"), "images/players/ZZLOC.png")
        self.put("zzloc.webp"); self.assertEqual(lib.local_photo("zzloc", "ZzLoc"), "images/players/zzloc.webp")
    def test_nom_different_non_relie(self):
        P = lib.load("persons"); P["zzdouble61"] = {**P["zzloc"], "id": "zzdouble61", "pseudo": "Zzdouble61", "lq": []}; self.put("Zzdouble.png")
        self.assertEqual(lib.local_photo("zzdouble61", "Zzdouble61"), "")
    def test_rapport_photos_non_reliees(self):
        P = lib.load("persons"); P["zzdouble61"] = {**P["zzloc"], "id": "zzdouble61", "pseudo": "Zzdouble61", "lq": []}; lib.save("persons", P)
        self.put("Zzdouble.png"); self.put("Qqqinconnu.png"); self.put("Zzloc.png"); P = lib.load("persons"); P["zzloc"]["photo"] = "images/players/autre.webp"
        r = dict(lib.unlinked_photos(P))
        self.assertIn("proche : zzdouble61", r["Zzdouble.png"]); self.assertIn("a déjà la photo", r["Zzloc.png"]); self.assertIn("aucune fiche", r["Qqqinconnu.png"])
    def test_accents_ignores(self):
        P = lib.load("persons"); P["zzremi"] = {**P["zzloc"], "id": "zzremi", "pseudo": "Zzrémi", "lq": []}; self.put("Zzremi.png")
        self.assertEqual(lib.local_photo("zzremi", "Zzrémi"), "images/players/Zzremi.png")
    def test_link_ne_touche_pas_aux_fiches_avec_photo(self):
        self.put("zzloc.webp"); P = lib.load("persons"); P["zzloc"]["photo"] = "images/players/autre.webp"
        self.assertEqual(lib.link_local_photos(P), []); self.assertEqual(P["zzloc"]["photo"], "images/players/autre.webp")
    def test_fetch_photos_utilise_le_depot_avant_liquipedia(self):
        self.put("Zzloc.png"); calls = []
        def find(*a): calls.append(a); return None
        fetch_photos.run(argparse.Namespace(limit=15, only="zzloc", accept="", force=False, retry=False), "ua", find=find)
        self.assertEqual(lib.load("persons")["zzloc"]["photo"], "images/players/Zzloc.png"); self.assertEqual(calls, [])
    def test_fetch_photos_sans_fichier_local_cherche_sur_liquipedia(self):
        calls = []
        def find(*a): calls.append(a); return None
        fetch_photos.run(argparse.Namespace(limit=15, only="zzloc", accept="", force=False, retry=False), "ua", find=find)
        self.assertEqual(len(calls), 1)

if __name__ == "__main__": unittest.main()
