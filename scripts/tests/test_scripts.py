"""Tests hors-ligne des scripts d'automatisation (aucune requête réseau : les appels API sont simulés).
Lancer : python3 -m unittest discover -s scripts/tests -v"""
import io, json, os, shutil, subprocess, sys, tempfile, unittest, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.dirname(HERE); PROJECT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import lib, fetch_photos, fetch_matches, fetch_feeds
from PIL import Image

def png_bytes():
    b = io.BytesIO(); Image.new("RGB", (900, 1200), (200, 30, 90)).save(b, "PNG"); return b.getvalue()

class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(PROJECT, "data"), os.path.join(self.tmp, "data"))
        os.makedirs(os.path.join(self.tmp, "images/players")); self.old = (lib.ROOT, lib.DATA, fetch_photos.ROOT, fetch_matches.ROOT)
        lib.ROOT = fetch_photos.ROOT = fetch_matches.ROOT = self.tmp; lib.DATA = os.path.join(self.tmp, "data")
    def tearDown(self):
        lib.ROOT, lib.DATA, fetch_photos.ROOT, fetch_matches.ROOT = self.old; shutil.rmtree(self.tmp)

def free_ids():
    P = json.load(open(os.path.join(PROJECT, "data/persons.json"))); return [k for k, p in P.items() if not p["photo"] and p.get("lq")]
A, B = free_ids()[:2]
HAS = next(k for k, p in json.load(open(os.path.join(PROJECT, "data/persons.json"))).items() if p["photo"])

class Args:
    def __init__(s, **k): s.__dict__.update(dict(limit=50, only=None, accept=None, force=False, retry=False)); s.__dict__.update(k)

class TestPhotos(Sandbox):
    def test_licence_ok_telecharge_et_redimensionne(self):
        find = lambda w, t, ua: ("X.png", "https://x/X.png", "CC BY-SA", "Auteur", "https://liquipedia.net/f/File:X.png")
        fetch_photos.run(Args(only=A), "ua", find, lambda *a: png_bytes())
        p = lib.load("persons")[A]; self.assertEqual(p["photo"], f"images/players/{A}.webp")
        self.assertLessEqual(Image.open(os.path.join(self.tmp, p["photo"])).width, 600)
        self.assertEqual(lib.load("photo-credits")[A]["license"], "CC BY-SA")
    def test_licence_inconnue_ne_telecharge_pas(self):
        find = lambda w, t, ua: ("X.png", "https://x/X.png", "", "", "https://liquipedia.net/f/File:X.png")
        fetch_photos.run(Args(only=B), "ua", find, lambda *a: self.fail("téléchargement interdit"))
        self.assertEqual(lib.load("persons")[B]["photo"], ""); self.assertIn(B, lib.load("photo-candidates"))
    def test_accept_telecharge_le_candidat(self):
        find = lambda w, t, ua: ("X.png", "https://x/X.png", "", "", "p")
        fetch_photos.run(Args(only=B), "ua", find, None)
        fetch_photos.run(Args(only=B, accept=B), "ua", find, lambda *a: png_bytes())
        self.assertTrue(lib.load("persons")[B]["photo"]); self.assertNotIn(B, lib.load("photo-candidates"))
    def test_photo_existante_jamais_ecrasee(self):
        ph = lib.load("persons")[HAS]["photo"]; open(os.path.join(self.tmp, ph), "wb").write(b"ORIGINAL")
        fetch_photos.run(Args(only=HAS), "ua", lambda *a: self.fail("ne doit pas chercher"), lambda *a: self.fail())
        self.assertEqual(open(os.path.join(self.tmp, ph), "rb").read(), b"ORIGINAL")

class TestMatches(Sandbox):
    NOW = datetime.datetime(2026, 12, 14, 12, tzinfo=datetime.timezone.utc)
    def fake(self, items): return lambda url, h=None, gap=0: items
    def raw(self, i, begin, opp=("Gentle Mates", "KC")):
        return {"id": i, "begin_at": begin, "opponents": [{"opponent": {"name": n}} for n in opp], "league": {"name": "VCT"}, "serie": {"full_name": "2026"}, "streams_list": []}
    def setup_cfg(self):
        S = lib.load("sources"); S["matches"]["pandascore"]["enabled"] = True; S["matches"]["pandascore"]["teams"][0]["team_id"] = 1; lib.save("sources", S)
    def test_ajout_sans_doublon_et_manual_intact(self):
        self.setup_cfg(); M = lib.load("matches"); M["manual"] = [{"game": "X", "teams": ["a", "b"], "start": "2027-01-01T10:00:00+01:00"}]; lib.save("matches", M)
        g = self.fake([self.raw(1, "2026-12-20T18:00:00Z")]); fetch_matches.run("t", g, self.NOW); fetch_matches.run("t", g, self.NOW)
        M = lib.load("matches"); self.assertEqual(len(M["auto"]), 1); self.assertEqual(len(M["manual"]), 1)
    def test_donnee_incomplete_n_ecrase_pas(self):
        self.setup_cfg(); fetch_matches.run("t", self.fake([self.raw(1, "2026-12-20T18:00:00Z")]), self.NOW)
        fetch_matches.run("t", self.fake([self.raw(1, "2026-12-20T18:00:00Z", opp=())]), self.NOW)
        self.assertEqual(lib.load("matches")["auto"][0]["teams"], ["Gentle Mates", "KC"])
    def test_match_passe_retire(self):
        self.setup_cfg(); fetch_matches.run("t", self.fake([self.raw(1, "2026-12-01T18:00:00Z")]), self.NOW)
        self.assertEqual(lib.load("matches")["auto"], [])

class TestFeeds(Sandbox):
    RSS = b'<rss><channel><item><title>T1</title><link>https://a/1</link><pubDate>Mon</pubDate></item></channel></rss>'
    YT = b'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><entry><yt:videoId>abc</yt:videoId><title>V</title><published>2026-12-01T10:00:00+00:00</published></entry></feed>'
    def test_ajoute_sans_doublon(self):
        S = lib.load("sources"); S["feeds"]["news"] = [{"name": "A", "url": "u1"}]; S["feeds"]["videos"] = [{"name": "Y", "youtube_channel_id": "UC1"}]; lib.save("sources", S)
        get = lambda url, h=None, gap=0: self.YT if "youtube" in url else self.RSS
        n0 = len(lib.load("news"))  # le dépôt réel peut déjà contenir des actualités
        fetch_feeds.run(get); fetch_feeds.run(get)
        self.assertEqual(len(lib.load("news")), n0 + 1)
        V = lib.load("videos"); self.assertEqual([v["id"] for v in V].count("abc"), 1)
        self.assertEqual([v["date"] for v in V], sorted((v["date"] for v in V), reverse=True))  # plus récente d'abord

class TestValidate(unittest.TestCase):
    def run_validate(self, mutate=None):
        tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "p"); shutil.copytree(PROJECT, dst, ignore=shutil.ignore_patterns(".git"))
        if mutate: mutate(dst)
        r = subprocess.run([sys.executable, os.path.join(dst, "scripts/validate.py")], capture_output=True, text=True); shutil.rmtree(tmp); return r
    def test_donnees_actuelles_valides(self): self.assertEqual(self.run_validate().returncode, 0)
    def test_detecte_base64_et_reference_cassee(self):
        def m(d):
            p = os.path.join(d, "data/persons.json"); P = json.load(open(p)); P["zen"]["photo"] = "images/players/inexistante.webp"; P["nami"]["bio"] = "A" * 500
            json.dump(P, open(p, "w"))
        r = self.run_validate(m); self.assertEqual(r.returncode, 1); self.assertIn("introuvable", r.stdout); self.assertIn("Base64", r.stdout)
    def test_detecte_personne_inconnue_dans_un_roster(self):
        def m(d):
            p = os.path.join(d, "data/games.json"); G = json.load(open(p)); G["data"]["valorant"]["players"].append("fantome"); json.dump(G, open(p, "w"))
        r = self.run_validate(m); self.assertEqual(r.returncode, 1); self.assertIn("fantome", r.stdout)

if __name__ == "__main__": unittest.main()
