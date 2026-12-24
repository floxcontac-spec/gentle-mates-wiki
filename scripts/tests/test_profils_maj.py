import os, sys, unittest
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import profils_maj as pm

def it(status, cat, **op): return {"status": status, "cat": cat, "op": op}

class ProfilsMaj(unittest.TestCase):
    def test_heure(self):
        ref = datetime(2026, 12, 24, 17, 0, tzinfo=pm.PARIS)
        for t in ("05:00", "5h", "5"): self.assertEqual(pm.next_time(t, ref).isoformat(), "2026-12-25T05:00:00+01:00")
        self.assertEqual(pm.next_time("18h30", ref).day, 24)
        with self.assertRaises(SystemExit): pm.next_time("25h", ref)

    def test_choix_des_jeux(self):
        G = pm.lib.load("games")
        self.assertEqual(pm.pa.games_of("", G), [])
        self.assertEqual(pm.pa.games_of("Valorant, rl , COD", G), ["valorant", "rocket-league", "call-of-duty"])
        with self.assertRaises(SystemExit): pm.pa.games_of("tetris", G)
        P = {"a": {"games": ["VALORANT"]}, "b": {"games": ["Fortnite"]}}
        self.assertEqual(pm.select_ids("", "fortnite", P, G), ["b"])
        self.assertEqual(pm.select_ids("", "", P, G), ["a", "b"])

    def test_douteux(self):
        P = {"a": {"type": "coach"}}
        d = lambda i: pm.is_doubtful(i, P, "2026-12-24")
        self.assertTrue(d(it("conflit", "identite", do="field")))
        self.assertTrue(d(it("incertain", "titres", do="add", entry={})))
        self.assertTrue(d(it("conflit", "resultats", do="patch", ref=["games"])))
        self.assertFalse(d(it("conflit", "resultats", do="patch", ref=["career"])))
        self.assertFalse(d(it("nouveau", "equipes", do="ext_add", row={"start": "2026-01-01"})))

    def test_biographie_manuelle_conservee(self):
        G = {"data": {}}
        p = {"id": "a", "pseudo": "Aa", "nat": "France", "bio": "", "hist": [["Fortnite", "", "Joueur", "", "2026-01-01", "", "current", ""]]}
        self.assertTrue(pm.set_bio(p, G, {}))
        self.assertIn("1er janvier 2026", p["bio"])
        self.assertFalse(pm.set_bio(p, G, {}))
        p["bio"] = "Texte écrit à la main."
        self.assertFalse(pm.set_bio(p, G, {}))

if __name__ == "__main__": unittest.main()
