"""optimize_images.py : une photo png/jpg convertie en webp ne doit pas laisser la fiche pointer vers un fichier disparu."""
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); PROJECT = os.path.dirname(os.path.dirname(HERE))

class T(unittest.TestCase):
    def setUp(self):
        self.dst = os.path.join(tempfile.mkdtemp(), "p"); shutil.copytree(PROJECT, self.dst, ignore=shutil.ignore_patterns(".git"))
    def tearDown(self): shutil.rmtree(os.path.dirname(self.dst))
    def run_py(self, name):
        return subprocess.run([sys.executable, os.path.join(self.dst, "scripts", name)], capture_output=True, text=True)
    def test_png_converti_met_a_jour_la_fiche(self):
        from PIL import Image
        pj = os.path.join(self.dst, "data/persons.json"); P = json.load(open(pj, encoding="utf-8")); pid = next(k for k, v in P.items() if not v.get("photo"))
        Image.new("RGB", (300, 300), (200, 30, 30)).save(os.path.join(self.dst, "images/players/Zztest.png")); P[pid]["photo"] = "images/players/Zztest.png"
        json.dump(P, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        r = self.run_py("optimize_images.py"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        Q = json.load(open(pj, encoding="utf-8")); self.assertEqual(Q[pid]["photo"], "images/players/Zztest.webp")
        self.assertTrue(os.path.exists(os.path.join(self.dst, "images/players/Zztest.webp"))); self.assertFalse(os.path.exists(os.path.join(self.dst, "images/players/Zztest.png")))
        v = self.run_py("validate.py"); self.assertNotIn("ERREUR", v.stdout, v.stdout)

if __name__ == "__main__": unittest.main()
