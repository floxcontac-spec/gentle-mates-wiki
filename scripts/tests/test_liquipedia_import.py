"""Bout en bout : formulaires et import Liquipedia sur une COPIE des données, avec une fausse API (aucun réseau)."""
import copy, json, os, shutil, subprocess, sys, tempfile, unittest, urllib.error, urllib.parse
SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import lib, liquipedia as lq, import_liquipedia as imp

def row(d, place, tier, comp, path, team, score, opp, prize):
    link = f'<a href="/valorant/{path}" title="{comp}">{comp}</a>'
    return (f'<tr><td><span style="display:none">{d}x</span>{d}</td><td>{place}</td><td><a href="/valorant/S-Tier">{tier}</a></td><td><img alt="logo.png"/></td><td>{link}</td>'
            f'<td data-sort-value="x"><span data-highlightingclass="{team}"><a href="/valorant/T" title="{team}"><img src="a.png" alt="{team}"/></a></span></td>'
            f'<td>{score}</td><td><span data-highlightingclass="{opp}">{opp[:3]}</span></td><td>{prize}</td></tr>')
HEAD = '<table class="wikitable"><tr><th>Date</th><th>Place</th><th>Tier</th><th colspan="2">Tournament</th><th>Team</th><th colspan="2">Result</th><th>Prize</th></tr>'
RESULTS = HEAD + '<tr><th colspan="9">2025</th></tr>' + "".join([
    row("2025-10-05", "2nd", "S-Tier", "VALORANT Champions 2025", "Champions/2025", "Fnatic", "2 : 3", "NRG", "$400,000"),
    row("2023-06-25", "1st", "S-Tier", "Masters Tokyo", "Masters/Tokyo", "Fnatic", "3 : 0", "Evil Geniuses", "-"),
    row("2026-03-01", "1st", "A-Tier", "Coupe <script>alert(1)</script> d'Hiver", "Winter/2026", "Gentle Mates", "3 : 1", "Vitality", "$10,000"),
    row("2024-??-??", "3rd", "B-Tier", "Date floue", "Flou", "Fnatic", "", "X", "$1")]) + "</table>"
AWARDS = '<table><tr><th>Date</th><th>Tier</th><th>Tournament</th><th>Award</th></tr><tr><td>2023-06-25</td><td>S-Tier</td><td><a href="/valorant/Masters/Tokyo">Masters Tokyo</a></td><td>MVP</td></tr></table>'
PAGE = ('<div class="fo-nttax-infobox"><div>History</div><table><tr><td>2019-01-01 — 2024-12-31</td><td><a>Fnatic</a></td></tr>'
        '<tr><td>2025-01-15 — <b>Present</b></td><td><a>Gentle Mates</a></td></tr><tr><td>2018-??-?? — 2018-12-31</td><td>Team Old (Loan)</td></tr></table></div>' + AWARDS)
WIKI = "{{Infobox player\n|id=Boaster\n|name=Jake Howlett\n|country=United Kingdom\n|birth_date={{Birth date and age|1995-05-25}}\n}}"
LEAGUE = "{{Infobox league\n|organizer=[[Riot Games]]\n|sdate=2023-06-11\n|edate=2023-06-25\n|prizepoolusd=1,000,000\n}}"

class Fake:
    def __init__(self, pages=None, wiki=WIKI):
        self.calls = []; self.wiki = wiki
        self.pages = {"Boaster": PAGE, "Boaster/Results": RESULTS, "Gentle Mates/Results": RESULTS} if pages is None else pages
    def __call__(self, url, headers, gap):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query)); self.calls.append((q, headers, gap))
        if q["action"] == "parse":
            t = q["page"].replace("_", " ")
            return {"parse": {"title": t, "text": self.pages[t]}} if t in self.pages else {"error": {"code": "missingtitle", "info": "The page you specified doesn't exist."}}
        out = []
        for t in q["titles"].split("|"):
            t2 = t.replace("_", " ")
            text = self.wiki if t2 == "Boaster" else (LEAGUE if t2 == "Masters/Tokyo" else "")
            out.append({"title": t, "revisions": [{"slots": {"main": {"content": text}}}]})
        return {"query": {"pages": out}}

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, "data"), os.path.join(self.tmp, "data"))
        shutil.copytree(os.path.join(ROOT, "images"), os.path.join(self.tmp, "images")); shutil.copytree(SCRIPTS, os.path.join(self.tmp, "scripts"))
        self.old = lib.ROOT, lib.DATA; lib.ROOT, lib.DATA = self.tmp, os.path.join(self.tmp, "data")
        self.fixture()
    def fixture(self):
        """Fiche « boaster » et palmarès VALORANT neufs : les tests ne dépendent jamais des mises à jour du dépôt."""
        P, G = lib.load("persons"), lib.load("games")
        old = P.get("boaster", {})
        P["boaster"] = {"id": "boaster", "pseudo": "Boaster", "real": "Jake Howlett", "nat": "United Kingdom", "type": "player", "status": "Actuel",
                        "join": "", "games": ["VALORANT"], "role": "Joueur", "hist": [["VALORANT", "", "Joueur", "", "", "", "current", ""]],
                        "lq": [["VALORANT", "https://liquipedia.net/valorant/Boaster"]], "bio": "", "stats": [], "photo": old.get("photo", ""), "num": ""}
        for pid in ("zen", "starxo"):          # fiches fusionnées dans « boaster » par un test
            if pid in P: P[pid].pop("career", None); P[pid].pop("ext", None)
        for d in G["data"].values():
            for k in ("players", "coaches", "staff", "former", "inactive"):
                if "boaster" in d.get(k, []): d[k].remove("boaster")
        V = G["data"]["valorant"]; V.setdefault("players", []).append("boaster")
        V["titles"], V["results"], V["awards"] = [], [], []
        lib.save("persons", P); lib.save("games", G)
    def tearDown(self): lib.ROOT, lib.DATA = self.old; shutil.rmtree(self.tmp)
    def raw(self): return [open(os.path.join(lib.DATA, n + ".json"), encoding="utf-8").read() for n in ("persons", "games")]
    def client(self, fake=None): return lq.Client(get=fake or Fake(), ua="test", cache="", sleep=lambda s: None)
    def run_imp(self, mode="apercu", sel="", rep="", fake=None, target="profil", ident="boaster"):
        return imp.run(target, ident, mode, sel, rep, client=self.client(fake))
    def valid(self):
        r = subprocess.run([sys.executable, os.path.join(self.tmp, "scripts", "validate.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
    def form(self, name, ok=True, **kw):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("IN_", "GITHUB_"))}
        env.update({"IN_" + k.upper(): v for k, v in kw.items()})
        r = subprocess.run([sys.executable, os.path.join(self.tmp, "scripts", "manage_profile.py"), name], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr); return r.stdout + r.stderr

class Import(Base):
    def test_apercu_n_ecrit_rien_puis_import_sans_doublon(self):
        before = self.raw(); items, _ = self.run_imp(); self.assertEqual(before, self.raw())
        self.assertEqual({i["cat"] for i in items}, set(imp.CATS))
        _, chosen = self.run_imp("importer", "nouveau"); self.valid(); self.assertTrue(chosen)
        P, G = lib.load("persons"), lib.load("games"); p = P["boaster"]
        c = {x["c"]: x for x in p["career"] if x["k"] != "awards"}
        self.assertEqual(c["Masters Tokyo"]["tm"], "Fnatic"); self.assertEqual(c["Masters Tokyo"]["pr"], "")   # « - » : rien d'inventé
        self.assertEqual(c["Masters Tokyo"]["to"], {"org": "Riot Games", "start": "2023-06-11", "end": "2023-06-25", "pool": "1,000,000", "devise": "USD"})
        self.assertEqual(c["VALORANT Champions 2025"]["o"], "NRG"); self.assertNotIn("Date floue", c)
        self.assertTrue(all(x["src"].startswith("https://liquipedia.net/") and x["ret"] for x in p["career"]))
        gm = [t for t in G["data"]["valorant"]["titles"] if "Hiver" in t["c"]]
        self.assertEqual(len(gm), 1); self.assertNotIn("<", gm[0]["c"]); self.assertEqual(gm[0]["ids"], ["boaster"])
        self.assertIn(["Fnatic", "2019-01-01"], [[x["team"], x["start"]] for x in p["ext"]]); self.assertEqual(p["born"], "1995-05-25")
        self.assertEqual(p["join"], "2025-01-15")
        after = self.raw(); _, again = self.run_imp("importer", "nouveau"); self.assertEqual(again, []); self.assertEqual(after, self.raw())

    def test_conflit_seulement_avec_remplacer(self):
        P = lib.load("persons"); P["boaster"]["born"] = "1990-01-01"; lib.save("persons", P)
        items, _ = self.run_imp(); c = next(i for i in items if i["status"] == "conflit")
        self.run_imp("importer", "nouveau identite " + c["key"]); self.assertEqual(lib.load("persons")["boaster"]["born"], "1990-01-01")
        self.run_imp("importer", "", c["key"]); self.assertEqual(lib.load("persons")["boaster"]["born"], "1995-05-25"); self.valid()

    def test_incertain_seulement_par_code(self):
        items, _ = self.run_imp(); u = next(i for i in items if i["status"] == "incertain" and "Date floue" in i["label"])
        self.run_imp("importer", u["key"]); self.assertEqual([x["c"] for x in lib.load("persons")["boaster"]["career"]], ["Date floue"])

    def test_mauvaise_page_code_inconnu_et_selection_vide(self):
        before = self.raw()
        for kw in (dict(fake=Fake(wiki=WIKI.replace("Boaster", "Autre").replace("Jake Howlett", "X Y"))), dict(mode="importer", sel="rzzzzzz"), dict(mode="importer")):
            with self.assertRaises(SystemExit): self.run_imp(**kw)
        self.assertEqual(before, self.raw())

    def test_pages_absentes_ou_reseau_coupe(self):
        before = self.raw()
        _, warn = imp.collect_profile(self.client(Fake({"Boaster": "<p>vide</p>"})), lib.load("persons"), lib.load("games"), lib.load("flags")["svg"], "boaster")
        self.assertTrue(any("aucun tableau" in w for w in warn))
        def down(*a): raise urllib.error.URLError("coupé")
        with self.assertRaises(SystemExit) as e: self.run_imp(fake=down)
        self.assertIn("injoignable", str(e.exception)); self.assertEqual(before, self.raw())

    def test_import_d_un_jeu(self):
        self.run_imp("importer", "titres", target="jeu", ident="valorant"); self.valid()
        self.assertIn("Masters Tokyo", [t["c"] for t in lib.load("games")["data"]["valorant"]["titles"]])
        _, again = self.run_imp("importer", "titres", target="jeu", ident="valorant"); self.assertEqual(again, [])

    def test_doublon_possible_date_eloignee(self):
        G = lib.load("games"); G["data"]["valorant"]["titles"].append({"d": "2023-06-01", "p": "1er", "c": "Masters Tokyo", "u": "", "pl": "", "raw": "1st", "t": "S-Tier"}); lib.save("games", G)
        items, _ = self.run_imp(target="jeu", ident="valorant")
        i = next(i for i in items if "Masters Tokyo" in i["label"]); self.assertEqual(i["status"], "incertain")
        _, chosen = self.run_imp("importer", "titres", target="jeu", ident="valorant"); self.assertNotIn(i["key"], [c["key"] for c in chosen])

    def test_place_corrigee_change_de_liste(self):
        G = lib.load("games"); G["data"]["valorant"]["results"].append({"d": "2023-06-25", "p": "2e", "c": "Masters Tokyo", "u": "", "pl": "", "raw": "2nd", "t": "S-Tier"}); lib.save("games", G)
        items, _ = self.run_imp(target="jeu", ident="valorant"); c = next(i for i in items if i["status"] == "conflit")
        self.run_imp("importer", "", c["key"], target="jeu", ident="valorant"); d = lib.load("games")["data"]["valorant"]
        self.assertEqual([x["p"] for x in d["titles"] if x["c"] == "Masters Tokyo"], ["1er"]); self.assertFalse([x for x in d["results"] if x["c"] == "Masters Tokyo"]); self.valid()

    def test_limites_et_cache(self):
        fake = Fake(); c = lq.Client(get=fake, ua="test", cache=os.path.join(self.tmp, "c"))
        c.html("valorant", "Boaster"); c.html("valorant", "Boaster"); self.assertEqual(len(fake.calls), 1)
        self.assertGreaterEqual(fake.calls[0][2], 30); self.assertEqual(fake.calls[0][1]["User-Agent"], "test")

class Forms(Base):
    def person(self): return lib.load("persons")["boaster"]
    def test_infos(self):
        before = self.raw(); self.form("infos", person="boaster", born="1995-05-25", dry_run="true"); self.assertEqual(before, self.raw())
        self.form("infos", person="boaster", born="1995-05-25", nat="France", aliases="Boa", game="auto"); self.valid()
        self.assertEqual((self.person()["born"], self.person()["nat"]), ("1995-05-25", "France"))
        self.form("infos", ok=False, person="boaster", born="25/05/1995")

    def test_situation_cycle_complet(self):
        a = dict(person="boaster", game="valorant")
        self.form("situation", action="mettre-inactif", **a); self.assertEqual(self.person()["hist"][0][6], "inactive")
        self.form("situation", action="reactiver", **a)
        self.form("situation", action="changer-role-ou-equipe", role="Head Coach", date="2026-12-01", **a)
        self.assertEqual([h[6] for h in self.person()["hist"]], ["former", "current"])
        self.form("situation", action="quitter-le-club", date="2026-12-20", next_team="Fnatic", **a)
        self.assertEqual(self.person()["status"], "Ancien"); self.assertIn("boaster", lib.load("games")["data"]["valorant"]["former"])
        self.form("situation", action="rejoindre-un-jeu", date="2026-12-22", **a); self.assertEqual(self.person()["status"], "Actuel")
        self.assertNotIn("boaster", lib.load("games")["data"]["valorant"]["former"]); self.valid()

    def test_historique(self):
        a = dict(person="boaster")
        self.form("historique", action="modifier", line="1", start="2025-01-01", game="auto", state="auto", **a)
        self.assertEqual(self.person()["hist"][0][4], "2025-01-01")
        self.form("historique", action="ajouter", list="autres-equipes", game="valorant", team="Fnatic", **a)
        self.assertEqual(self.person()["ext"][0]["team"], "Fnatic")
        self.form("historique", action="supprimer", list="autres-equipes", line="1", **a); self.assertNotIn("ext", self.person())
        self.form("historique", ok=False, action="modifier", line="9", **a); self.valid()

    def test_historique_aligne_les_rosters(self):
        self.form("historique", person="boaster", action="modifier", line="1", end="2026-12-01")
        G = lib.load("games")["data"]["valorant"]; self.assertEqual(self.person()["status"], "Ancien")
        self.assertIn("boaster", G["former"]); self.assertNotIn("boaster", G["players"]); self.valid()

    def test_palmares_et_fusion(self):
        a = dict(list="results", game="valorant")
        add = dict(action="ajouter", date="2026-12-01", competition="Test Cup", place="2", **a)
        self.form("palmares", **add); self.form("palmares", ok=False, **add)
        import manage_profile as mp
        e = next(x for x in lib.load("games")["data"]["valorant"]["results"] if x["c"] == "Test Cup")
        self.form("palmares", action="modifier", ref=mp.ref_of(e), place="1", **a)
        e = next(x for x in lib.load("games")["data"]["valorant"]["titles"] if x["c"] == "Test Cup"); self.assertEqual(e["raw"], "1st")
        self.form("palmares", action="supprimer", ref=mp.ref_of(e), list="titles", game="valorant")
        self.form("palmares", person="boaster", **add)
        r = subprocess.run([sys.executable, os.path.join(self.tmp, "scripts", "edit_person.py"), "merge", "starxo" if "starxo" in lib.load("persons") else "zen", "boaster"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr); self.valid()
        self.assertTrue(any(x["c"] == "Test Cup" for p in lib.load("persons").values() for x in p.get("career", [])))

if __name__ == "__main__": unittest.main()
