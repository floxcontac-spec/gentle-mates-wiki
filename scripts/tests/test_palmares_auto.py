import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import liquipedia as lq, import_liquipedia as il, palmares_auto as pa

CARD = "{{TeamCard\n|team=Gentle Mates\n|p1=Aa|p1flag=fr\n|p2=Bb\n|c=Coach\n}}{{TeamCard|team=Autre|p1=Zz}}"
NEW = "{{TeamParticipants|{{Opponent|Gentle Mates|players={{Persons|{{Person|Aa}}|{{Person|Cc|role=coach}}|{{Person|Bb}}}}}}}}"

def item(status, d="2026-01-01", p="1er"):
    return {"status": status, "cat": "titres", "op": {"do": "add", "target": ["games", "valorant", "titles"], "entry": {"d": d, "c": "X", "p": p}}}

class PalmaresAuto(unittest.TestCase):
    def test_compositions(self):
        self.assertEqual(lq.parse_lineup(CARD), "Aa, Bb")
        self.assertEqual(lq.parse_lineup(NEW), "Aa, Bb")
        self.assertEqual(lq.parse_lineup("{{TeamCard|team=Autre|p1=Zz}}"), "")

    def test_colonne_joueur(self):
        html = ("<table><tr><th>Date</th><th>Place</th><th>Tournament</th><th>Player</th></tr>"
                "<tr><td>2026-01-02</td><td>1st</td><td>Cup</td><td><a href='/fortnite/Aa'>Aa</a></td></tr></table>")
        self.assertEqual(lq.parse_results(html, "fortnite")[0][0]["pl"], "Aa")

    def test_fusion_et_date(self):
        rows = [{"d": "2026-01-02", "c": "Cup", "p": "1er", "u": "", "pl": n} for n in ("Aa", "Bb")]
        self.assertEqual([r["pl"] for r in il.merge_players(rows)], ["Aa, Bb"])
        self.assertTrue(il.after({"d": "2026-01-02"}, ""))
        self.assertFalse(il.after({"d": "2025-12-31"}, "2026-01-01"))
        self.assertEqual(pa.since_of("tout", "2026-01-01"), "")
        self.assertEqual(pa.since_of("", "2026-01-01"), "2026-01-01")

    def test_tri_sur_douteux(self):
        items = [item("nouveau"), item("conflit", p="2e"), item("nouveau", d="2999-01-01"), item("doublon")]
        safe, doubt = pa.split(items, today="2026-12-24")
        self.assertEqual((len(safe), len(doubt)), (1, 2))
        self.assertEqual(pa.split(items[:1], {pa.code(items[0])})[0], [])

if __name__ == "__main__": unittest.main()
