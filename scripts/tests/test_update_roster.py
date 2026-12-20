"""Tests hors-ligne de scripts/update_roster.py (Liquipedia et site officiel simulés)."""
import argparse, json, os, shutil, sys, tempfile, unittest, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.dirname(HERE); PROJECT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import lib, update_roster as ur

def row(pid, pos, date, wiki="valorant"):
    return f'<tr class="Player"><td class="ID"><a href="/{wiki}/{pid}" title="{pid}">{pid}</a></td><td class="Name">x</td><td class="Position">Position: {pos}</td><td class="Date">Join Date: {date}</td></tr>'
HEAD = '<tr><th>ID</th><th>Name</th><th>Position</th><th>Join Date</th></tr>'
HTML = ('<h2><span class="mw-headline">Player Roster</span></h2><table class="wikitable roster-card">' + HEAD + row("Zzalpha", "IGL", "2026-11-27") + row("Zzbeta", "Duelist", "2026-11-27") + '</table>'
        '<h3><span class="mw-headline">Coaches</span></h3><table class="wikitable roster-card">' + HEAD + row("Zzcoach", "Head Coach", "2026-11-28") + '</table>'
        '<h2><span class="mw-headline">Former Players</span></h2><table class="wikitable roster-card">' + HEAD + row("Zzold", "Duelist", "2024-01-01") + '</table>')
def infobox(pseudo, role="player"): return "{{Infobox player\n|id=%s\n|name=Nom %s\n|country=France\n|role=%s\n}}" % (pseudo, pseudo, role)

def t2row(pid, pos, date, wiki="tft"):
    return (f'<tr class="table2__row--body"><td><span class="block-player"><span class="flag"><a href="/{wiki}/Category:France">F</a></span>'
            f'<span class="name"><a href="/{wiki}/{pid}">{pid}</a></span></span></td><td>Nom</td><td>{pos}</td><td>{date}</td></tr>')
T2 = ('<h2><span>About</span></h2><div class="table2__title">Active Squad</div><div class="table2"><table class="table2__table table2__table--striped">'
      '<thead><tr class="table2__row--head"><th>ID</th><th>Name</th><th>Position</th><th>Join Date</th></tr></thead><tbody>' + t2row("Zzalpha", "Player", "2026-11-27") + t2row("Zzbeta", "Player", "2026-11-27") + '</tbody></table></div>'
      '<div class="table2__title">Active Organization</div><div class="table2"><table class="table2__table"><thead><tr><th>ID</th><th>Name</th><th>Position</th><th>Join Date</th></tr></thead><tbody>' + t2row("Zzcoach", "Head Coach", "2026-11-28") + '</tbody></table></div>'
      '<div class="table2__title">Former Squad</div><div class="table2"><table class="table2__table"><thead><tr><th>ID</th><th>Name</th><th>Position</th><th>Join Date</th><th>Leave Date</th></tr></thead><tbody>' + t2row("Zzold", "Player", "2024-01-01").replace("</tr>", "<td>2025-01-01</td></tr>") + '</tbody></table></div>'
      '<table class="table2__table sortable"><thead><tr><th>Date</th><th>Tournament</th><th>Place</th></tr></thead><tbody><tr><td>2026-01-01</td><td><a href="/tft/Some_Cup">Cup</a></td><td>1st</td></tr></tbody></table>'
      '<table class="nowraplinks navbox-inner"><tr><td><a href="/tft/Gotaga">Gotaga</a></td></tr></table>')

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(PROJECT, "data"), os.path.join(self.tmp, "data")); os.makedirs(os.path.join(self.tmp, "images/players"))
        self.old = (lib.ROOT, lib.DATA); lib.ROOT = self.tmp; lib.DATA = os.path.join(self.tmp, "data")
        P, G = lib.load("persons"), lib.load("games")
        self.keep = G["data"]["valorant"]["players"][:] + G["data"]["valorant"]["coaches"][:]
        G["data"]["valorant"]["players"] = ["ZzGone".lower()]; G["data"]["valorant"]["coaches"] = []
        P["zzgone"] = {"id": "zzgone", "pseudo": "ZzGone", "real": "", "nat": "France", "type": "player", "status": "Actuel", "join": "", "games": ["VALORANT"], "role": "Joueur",
                       "hist": [["VALORANT", "", "Joueur", "", "2025-01-01", "", "current", ""]], "lq": [], "bio": "", "stats": [], "photo": "", "num": ""}
        lib.save("persons", P); lib.save("games", G)
    def tearDown(self): lib.ROOT, lib.DATA = self.old; shutil.rmtree(self.tmp)
    def get(self, html=HTML):
        def g(url, h=None, gap=0):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            if q.get("action") == ["parse"]: return {"parse": {"title": "Gentle Mates", "text": html}}
            t = q["titles"][0]
            if t.startswith("Zz") and t != "Zzold": return {"query": {"pages": [{"title": t, "revisions": [{"slots": {"main": {"content": infobox(t, "coach" if "coach" in t else "player")}}}]}]}}
            return {"query": {"pages": [{"title": t, "missing": True}]}}
        return g
    def args(self, **k): return argparse.Namespace(**{**dict(team_url="https://liquipedia.net/valorant/Gentle_Mates", game="valorant", official=False, accept="", apply=False, departures=False, leave_date=""), **k})

class TestParse(T):
    def test_parse_ignore_anciens(self):
        m = ur.parse_members(HTML); self.assertEqual([x["pseudo"] for x in m], ["Zzalpha", "Zzbeta", "Zzcoach"])
        self.assertEqual((m[0]["position"], m[0]["join"], m[0]["path"]), ("IGL", "2026-11-27", "/valorant/Zzalpha")); self.assertEqual(ur.kind_of(m[2]), "coach")

class TestTable2(T):
    def test_parse_table2(self):
        m = ur.parse_members(T2)
        self.assertEqual([y["pseudo"] for y in m], ["Zzalpha", "Zzbeta", "Zzcoach"])
        self.assertEqual((m[0]["position"], m[0]["join"], m[0]["path"]), ("Player", "2026-11-27", "/tft/Zzalpha"))
        self.assertEqual([ur.kind_of(y) for y in m], ["player", "player", "coach"])
    def test_run_table2_cree_les_arrivees(self):
        r = ur.run(self.args(team_url="https://liquipedia.net/valorant/Gentle_Mates", apply=True), self.get(T2))
        self.assertEqual(sorted(r["created"]), ["zzalpha", "zzbeta", "zzcoach"])

class TestRun(T):
    def test_rapport_ne_modifie_rien(self):
        P, G = lib.load("persons"), lib.load("games"); r = ur.run(self.args(), self.get())
        self.assertEqual(len(r["arrivals"]), 3); self.assertEqual([d["id"] for d in r["departures"]], ["zzgone"])
        self.assertEqual((P, G), (lib.load("persons"), lib.load("games")))
    def test_apply_cree_arrivees_sans_departs(self):
        r = ur.run(self.args(apply=True), self.get()); G = lib.load("games")["data"]["valorant"]
        self.assertEqual(sorted(r["created"]), ["zzalpha", "zzbeta", "zzcoach"]); self.assertIn("zzcoach", G["coaches"]); self.assertIn("zzgone", G["players"])
        self.assertEqual(lib.load("persons")["zzalpha"]["hist"][0][4], "2026-11-27")
    def test_depart_applique_seulement_avec_departures(self):
        ur.run(self.args(apply=True, departures=True, leave_date="2026-12-20"), self.get()); G = lib.load("games")["data"]["valorant"]; p = lib.load("persons")["zzgone"]
        self.assertNotIn("zzgone", G["players"]); self.assertIn("zzgone", G["former"]); self.assertEqual((p["status"], p["hist"][0][5], p["hist"][0][6]), ("Ancien", "2026-12-20", "former"))
    def test_relance_sans_doublon(self):
        a = self.args(apply=True); ur.run(a, self.get()); r = ur.run(a, self.get()); self.assertEqual((r["arrivals"], r["created"]), ([], []))
    def test_page_incomprise_ne_touche_rien(self):
        P, G = lib.load("persons"), lib.load("games")
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit): ur.run(self.args(apply=True, departures=True), self.get('<h2><span>Players</span></h2><div class="table2__row">x</div><a href="/valorant/Foo">F</a>'))
        self.assertIn("DIAGNOSTIC", buf.getvalue()); self.assertIn("table2__row", buf.getvalue()); self.assertTrue(os.path.exists(os.path.join(self.tmp, "proposals/roster/debug-valorant.html")))
        self.assertEqual((P, G), (lib.load("persons"), lib.load("games")))

class TestDeuxSources(T):
    def scan(self, names):
        return lambda games: {games[0]: {"status": "ok", "members": [{"kind": "player", "slug": n.lower(), "href": "h" + n, "section": "Players", "alt": n, "text": [n]} for n in names]}}
    def test_confirme_par_les_deux_applique(self):
        r = ur.run(self.args(official=True, apply=True), self.get(), self.scan(["Zzalpha", "Zzbeta", "Zzcoach"]))
        self.assertEqual(sorted(r["created"]), ["zzalpha", "zzbeta", "zzcoach"])
    def test_une_seule_source_attend_validation(self):
        r = ur.run(self.args(official=True, apply=True), self.get(), self.scan(["Zzalpha", "Zzcoach"]))
        self.assertEqual([x["pseudo"] for x in r["pending"]], ["Zzbeta"]); self.assertNotIn("zzbeta", r["created"])
        r2 = ur.run(self.args(official=True, apply=True, accept="Zzbeta"), self.get(), self.scan(["Zzalpha", "Zzcoach"])); self.assertIn("zzbeta", r2["created"])
    def test_depart_exige_absence_des_deux(self):
        ur.run(self.args(apply=True), self.get())  # crée les trois
        P, G = lib.load("persons"), lib.load("games"); G["data"]["valorant"]["players"].append("zzgone")
        r = ur.run(self.args(official=True, apply=True, departures=True), self.get(), self.scan(["Zzalpha", "Zzbeta", "Zzcoach", "Zzgone"]))
        self.assertEqual(r["departures"], []); self.assertEqual([c["pseudo"] for c in r["conflicts"]], ["ZzGone"])
    def test_site_officiel_illisible_liquipedia_seule(self):
        r = ur.run(self.args(official=True, apply=True), self.get(), lambda games: {games[0]: {"status": "erreur", "members": []}})
        self.assertEqual(len(r["created"]), 3)

if __name__ == "__main__": unittest.main()
