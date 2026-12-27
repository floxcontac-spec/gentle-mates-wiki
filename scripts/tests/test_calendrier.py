import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import calendrier_liquipedia as c

PAGE = "{{Infobox league\n|name=Coupe Test\n|sdate=2027-01-10\n|edate=2027-01-12\n}}\n{{Opponent|MarineLord|flag=fr}}\n"
NAMES = {"MarineLord": "MarineLord"}

class TestCalendrier(unittest.TestCase):
    def e(self, text, today="2027-01-01"):
        return c.entry("ageofempires", "Coupe_Test", text, NAMES, "age-of-empires-iv", "Age of Empires IV", today)
    def test_tournoi_a_venir(self):
        x = self.e(PAGE); self.assertEqual(x["teams"], ["MarineLord"]); self.assertEqual(x["start"], "2027-01-10T00:00:00+01:00")
    def test_tournoi_en_cours_garde(self): self.assertIsNotNone(self.e(PAGE, "2027-01-11"))
    def test_tournoi_fini_ignore(self): self.assertIsNone(self.e(PAGE, "2027-02-01"))
    def test_joueur_absent_ignore(self): self.assertIsNone(self.e(PAGE.replace("MarineLord", "Autre")))

if __name__ == "__main__": unittest.main()
