import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import regles as r

class Regles(unittest.TestCase):
    def test_call_of_duty(self):
        self.assertTrue(r.interdit_palmares({"d": "2023-05-01", "tm": "Los Angeles Guerrillas M8"}))
        self.assertFalse(r.interdit_palmares({"d": "2024-12-04", "tm": "Los Angeles Guerrillas M8"}))
        self.assertFalse(r.interdit_palmares({"d": "2024-08-15", "tm": "Gentle Mates"}))
        self.assertIsNone(r.ligne_hist("x", ["Call of Duty", "Los Angeles Guerrillas M8", "", "", "2022-01-01", "2023-01-01", "former", ""]))
        h = r.ligne_hist("x", ["Call of Duty", "Los Angeles Guerrillas M8", "", "", "2024-01-01", "2025-01-01", "former", ""])
        self.assertEqual(h[4], "2024-12-04")
        self.assertTrue(r.interdit_ext("x", {"g": "Call of Duty", "team": "Los Angeles Guerrillas", "start": "2023-01-01"}))
        self.assertFalse(r.interdit_carriere("x", {"g": "Call of Duty", "d": "2023-01-01", "tm": "OpTic"}))

    def test_cofondateurs(self):
        P = {"gotaga": {"games": ["Rocket League"], "type": "player", "lq": [["Rocket League", "u"]],
                        "hist": [["Rocket League", "", "Joueur", "", "2023-04-13", "", "current", ""]]}}
        r.nettoyer_personnes(P)
        self.assertEqual((P["gotaga"]["games"], P["gotaga"]["type"], P["gotaga"]["hist"]), ([], "staff", []))
        self.assertEqual(r.nettoyer_personnes(P), [])

    def test_import_filtre(self):
        old = {"op": {"do": "add", "target": ["games", "call-of-duty", "results"], "entry": {"d": "2021-01-01", "tm": ""}}}
        self.assertEqual(r.filtrer([old]), [])

if __name__ == "__main__": unittest.main()
