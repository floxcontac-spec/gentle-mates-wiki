"""Tests hors-ligne de scripts/create_person.py (API Liquipedia simulée)."""
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.dirname(HERE); PROJECT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import lib, create_person

def page(title, wikitext):
    return {"query": {"pages": [{"title": title, "revisions": [{"slots": {"main": {"content": wikitext}}}]}]}}

BOASTER = """{{Infobox player
|id=Boaster
|name=Jake Howlett
|country=United Kingdom
|birth_date={{Birth date and age|1996|1|1}}
|status=Active
|team=gentlemates
|role=igl
}}
'''Boaster''' is a player."""
COACH = "{{Infobox player\n|id=kaplan\n|name=Test Coach\n|country=Atlantis\n|role=Head Coach\n}}"

class Args:
    def __init__(s, **k): s.__dict__.update(dict(urls="", game="auto", type="auto", role="", team="", join="", attach=False)); s.__dict__.update(k)

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(PROJECT, "data"), os.path.join(self.tmp, "data"))
        os.makedirs(os.path.join(self.tmp, "images/players")); self.old = (lib.ROOT, lib.DATA)
        lib.ROOT = self.tmp; lib.DATA = os.path.join(self.tmp, "data")
        # Les vraies données contiennent désormais ces personnes (créées par le workflow) : on les retire du bac à sable
        # pour que les tests ne dépendent jamais de l'état du dépôt.
        P, G = lib.load("persons"), lib.load("games")
        for pid in ("boaster", "kaplan"):
            P.pop(pid, None)
            for d in G["data"].values():
                for k in ("players", "coaches", "staff", "former", "inactive"):
                    if pid in d.get(k, []): d[k].remove(pid)
        lib.save("persons", P); lib.save("games", G)
    def tearDown(self): lib.ROOT, lib.DATA = self.old; shutil.rmtree(self.tmp)
    def get(self, pages):
        def g(url, h=None, gap=0):
            for t, w in pages.items():
                if urllib_title(url) == t: return page(t, w)
            return {"query": {"pages": [{"title": "x", "missing": True}]}}
        return g

def urllib_title(url):
    import urllib.parse
    return urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["titles"][0]

class TestCreate(T):
    def test_cree_fiche_et_roster(self):
        r = create_person.run(Args(urls="https://liquipedia.net/valorant/Boaster", game="valorant"), self.get({"Boaster": BOASTER}))
        self.assertTrue(r[0]["ok"]); p = lib.load("persons")["boaster"]
        self.assertEqual((p["pseudo"], p["real"], p["nat"], p["status"], p["games"]), ("Boaster", "Jake Howlett", "United Kingdom", "Actuel", ["VALORANT"]))
        self.assertEqual(p["hist"], [["VALORANT", "", "Joueur", "", "", "", "current", ""]]); self.assertEqual(p["photo"], "")
        self.assertIn("boaster", lib.load("games")["data"]["valorant"]["players"])
    def test_photo_existante_liee(self):
        open(os.path.join(self.tmp, "images/players/boaster.webp"), "wb").write(b"x")
        create_person.run(Args(urls="https://liquipedia.net/valorant/Boaster"), self.get({"Boaster": BOASTER}))
        self.assertEqual(lib.load("persons")["boaster"]["photo"], "images/players/boaster.webp")
    def test_photo_majuscule_ou_autre_extension(self):
        open(os.path.join(self.tmp, "images/players/Boaster.png"), "wb").write(b"x")
        create_person.run(Args(urls="https://liquipedia.net/valorant/Boaster"), self.get({"Boaster": BOASTER}))
        self.assertEqual(lib.load("persons")["boaster"]["photo"], "images/players/Boaster.png")
    def test_photo_webp_prioritaire(self):
        for n in ("Boaster.png", "boaster.webp"): open(os.path.join(self.tmp, "images/players", n), "wb").write(b"x")
        create_person.run(Args(urls="https://liquipedia.net/valorant/Boaster"), self.get({"Boaster": BOASTER}))
        self.assertEqual(lib.load("persons")["boaster"]["photo"], "images/players/boaster.webp")
    def test_pas_de_doublon_ni_ecrasement(self):
        g = self.get({"Boaster": BOASTER}); a = Args(urls="https://liquipedia.net/valorant/Boaster")
        create_person.run(a, g); P1 = lib.load("persons"); G1 = lib.load("games")
        r = create_person.run(a, g); self.assertFalse(r[0]["ok"])
        self.assertEqual(P1, lib.load("persons")); self.assertEqual(G1, lib.load("games"))
    def test_coach_et_nationalite_inconnue(self):
        r = create_person.run(Args(urls="https://liquipedia.net/valorant/Kaplan", game="valorant"), self.get({"Kaplan": COACH}))
        p = lib.load("persons")["kaplan"]; self.assertEqual((p["type"], p["role"]), ("coach", "Head Coach"))
        self.assertIn("kaplan", lib.load("games")["data"]["valorant"]["coaches"]); self.assertTrue(any("flags" in w for w in r[0]["warn"]))
    def test_plusieurs_urls_et_erreur_isolee(self):
        r = create_person.run(Args(urls="https://liquipedia.net/valorant/Boaster\nhttps://liquipedia.net/valorant/Inconnu", game="valorant"), self.get({"Boaster": BOASTER}))
        self.assertEqual([x["ok"] for x in r], [True, False]); self.assertIn("boaster", lib.load("persons"))
    def test_jeu_ambigu_demande_game(self):
        r = create_person.run(Args(urls="https://liquipedia.net/valorant/Boaster", game="inconnu"), self.get({"Boaster": BOASTER}))
        self.assertFalse(r[0]["ok"])
    def test_attach_fiche_existante(self):
        P = lib.load("persons"); pid = next(k for k, p in P.items() if p["type"] == "player" and p["games"] == ["Fortnite"] and p["pseudo"].isalpha())
        w = "{{Infobox player\n|id=%s\n|country=France\n}}" % P[pid]["pseudo"]
        create_person.run(Args(urls="https://liquipedia.net/valorant/X", game="valorant", attach=True), self.get({"X": w}))
        p = lib.load("persons")[pid]; self.assertIn("VALORANT", p["games"]); self.assertEqual(len(p["hist"]), len(P[pid]["hist"]) + 1)
        self.assertIn(pid, lib.load("games")["data"]["valorant"]["players"])
    def test_donnees_valides_apres_creation(self):
        create_person.run(Args(urls="https://liquipedia.net/valorant/Boaster", game="valorant"), self.get({"Boaster": BOASTER}))
        dst = os.path.join(tempfile.mkdtemp(), "p"); shutil.copytree(PROJECT, dst, ignore=shutil.ignore_patterns(".git", "images"))
        shutil.copytree(os.path.join(PROJECT, "images"), os.path.join(dst, "images")); shutil.rmtree(os.path.join(dst, "data")); shutil.copytree(os.path.join(self.tmp, "data"), os.path.join(dst, "data"))
        r = subprocess.run([sys.executable, os.path.join(dst, "scripts/validate.py")], capture_output=True, text=True); shutil.rmtree(os.path.dirname(dst))
        self.assertNotIn("ERREUR", r.stdout, r.stdout)

if __name__ == "__main__": unittest.main()
