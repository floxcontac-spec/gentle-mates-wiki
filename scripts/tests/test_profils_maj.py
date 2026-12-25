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

    def test_resume_limite(self):
        text = "ligne é\n" * 200000
        out = pm.il.cut(text, pm.il.SUMMARY_MAX, "fin")
        self.assertLessEqual(len(out.encode()), pm.il.SUMMARY_MAX)
        self.assertTrue(out.endswith("fin"))

    def test_distinction_de_games_json(self):
        """KeyError « career » : fiche sans « career », distinction déjà présente dans games.json."""
        class Faux:
            def html(s, wiki, title): return title, "", "2026-01-01"
            def wikitexts(s, wiki, titles): return {t: "{{Infobox player\n|id=%s\n}}" % s.pseudo for t in titles}
        old = pm.il.read_page
        P, G = pm.lib.load("persons"), pm.lib.load("games")
        pid = next(k for k, p in P.items() if any(l[0] == "VALORANT" for l in p.get("lq", [])))
        P[pid].pop("career", None)                       # le cas testé, quel que soit l'état du dépôt
        Faux.pseudo = P[pid]["pseudo"]
        G["data"]["valorant"]["awards"] = [{"d": "2026-01-01", "c": "Cup", "a": "MVP", "pl": P[pid]["pseudo"], "u": ""}]
        aw = {"d": "2026-01-01", "c": "Cup", "a": "MVP", "t": "S-Tier", "u": ""}
        pm.il.read_page = lambda c, w, t, warn, results_page=True: ([], [aw], "https://liquipedia.net/valorant/X", "2026-01-02")
        try:
            items, _ = pm.il.collect_profile(Faux(), P, G, pm.lib.load("flags")["svg"], pid, "valorant")
            found = [i for i in items if i["cat"] == "distinctions"]
            self.assertEqual(found[0]["op"]["ref"][:3], ["games", "valorant", "awards"])
            pm.il.apply(found, P, G)
            self.assertEqual(G["data"]["valorant"]["awards"][0]["t"], "S-Tier")
        finally: pm.il.read_page = old

    def test_academy(self):
        a = pm.lq.academy_team
        self.assertEqual(a("M8.G"), "Gentle Green")
        self.assertEqual(a("FriesInTheBag", "Ruper", "2026-11-15"), "Gentle Pink")
        self.assertEqual(a("FriesInTheBag", "Felo", "2026-11-15"), "")
        self.assertEqual(a("FriesInTheBag", "Ruper", "2026-03-04"), "")
        e = {"c": "Cup", "d": "2026-12-13", "u": ""}
        self.assertFalse(pm.il.same_event(dict(e, tm="Gentle Green"), dict(e, tm="Gentle Pink")))
        card = "{{TeamCard|team=Gentle Pink|p1=Ruper}}"
        self.assertEqual(pm.lq.parse_lineup(card, "Gentle Green"), "")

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
