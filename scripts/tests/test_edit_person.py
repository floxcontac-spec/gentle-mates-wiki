"""Tests hors-ligne de scripts/edit_person.py."""
import argparse, io, contextlib, json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.dirname(HERE); PROJECT = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)
import lib, edit_person as ep

def mk(pid, pseudo, **k):
    p = {"id": pid, "pseudo": pseudo, "real": "", "nat": "France", "type": "player", "status": "Actuel", "join": "2026-01-01", "games": ["VALORANT"], "role": "Joueur",
         "hist": [["VALORANT", "", "Joueur", "", "2026-01-01", "", "current", ""]], "lq": [["VALORANT", f"https://liquipedia.net/valorant/{pseudo}"]], "bio": "", "stats": [], "photo": "", "num": ""}
    p.update(k); return p

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(PROJECT, "data"), os.path.join(self.tmp, "data")); os.makedirs(os.path.join(self.tmp, "images/players"))
        self.old = (lib.ROOT, lib.DATA); lib.ROOT = self.tmp; lib.DATA = os.path.join(self.tmp, "data")
        P, G, S = lib.load("persons"), lib.load("games"), lib.load("site")
        P["zza"] = mk("zza", "Zza"); P["zzb"] = mk("zzb", "ZzB", real="Jean Test", games=["Fortnite"], status="Ancien",
            hist=[["Fortnite", "", "Joueur", "", "2024-01-01", "2025-01-01", "former", ""]], lq=[["Fortnite", "https://liquipedia.net/fortnite/ZzB"]], stats=[["Gains", "10 €"]], bio="bio B")
        V, F = G["data"]["valorant"], G["data"]["fortnite"]
        V.setdefault("players", []).append("zza"); F.setdefault("former", []).append("zzb"); V.setdefault("former", []).append("zzb")
        S_ids = next(v for v in S.values() if isinstance(v, dict) and "ids" in v)["ids"]; self.hero_key = next(iter(S_ids)); S_ids[self.hero_key] = "zzb"
        lib.save("persons", P); lib.save("games", G); lib.save("site", S)
    def tearDown(self): lib.ROOT, lib.DATA = self.old; shutil.rmtree(self.tmp)
    def run_(self, op, *args, role="", dry=False):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): r = ep.run(argparse.Namespace(op=op, args=list(args), role=role, dry_run=dry))
        return buf.getvalue()
    def P(self): return lib.load("persons")
    def G(self): return lib.load("games")["data"]

class TestSet(T):
    def test_modifier_champ_et_sous_element(self):
        self.run_("set", "zza", "real", "Alice", "Martin"); self.assertEqual(self.P()["zza"]["real"], "Alice Martin")
        self.run_("set", "zza", "hist.0.4", "2026-03-04"); self.assertEqual(self.P()["zza"]["hist"][0][4], "2026-03-04")
        self.run_("set", "zza", "games", "VALORANT, Fortnite"); self.assertEqual(self.P()["zza"]["games"], ["VALORANT", "Fortnite"])
        self.run_("set", "zza", "born", "1999-05-05"); self.assertEqual(self.P()["zza"]["born"], "1999-05-05")
    def test_refus(self):
        for args in (("zza", "join", "demain"), ("zza", "inconnu", "x"), ("zza", "type", "coach"), ("zza", "id", "x"), ("zza", "hist.9.4", "x"), ("zza", "status", "Parti"), ("nope", "real", "x"), ("zza", "photo", "images/players/absent.webp")):
            with self.assertRaises(SystemExit, msg=str(args)): self.run_("set", *args)
        self.assertEqual(self.P()["zza"]["join"], "2026-01-01")
    def test_append_remove(self):
        self.run_("append", "zza", "stats", '["Gains", "5 €"]'); self.assertEqual(self.P()["zza"]["stats"], [["Gains", "5 €"]])
        self.run_("remove", "zza", "stats", "0"); self.assertEqual(self.P()["zza"]["stats"], [])
        with self.assertRaises(SystemExit): self.run_("append", "zza", "hist", '["trop court"]')
    def test_dry_run(self):
        before = self.P(); out = self.run_("set", "zza", "real", "X", dry=True); self.assertEqual(before, self.P()); self.assertIn("dry-run", out)

class TestCategory(T):
    def test_player_vers_coach_puis_staff(self):
        self.run_("category", "zza", "coach"); p = self.P()["zza"]; V = self.G()["valorant"]
        self.assertEqual((p["type"], p["role"], p["hist"][0][2]), ("coach", "Coach", "Coach")); self.assertIn("zza", V["coaches"]); self.assertNotIn("zza", V["players"])
        self.run_("category", "zza", "staff", role="Team Manager"); p = self.P()["zza"]; V = self.G()["valorant"]
        self.assertEqual((p["type"], p["role"]), ("staff", "Team Manager")); self.assertIn("zza", V["staff"]); self.assertNotIn("zza", V["coaches"])
        self.run_("category", "zza", "player"); self.assertEqual(self.P()["zza"]["role"], "Joueur"); self.assertIn("zza", self.G()["valorant"]["players"])
    def test_coach_exige_le_mot_coach(self):
        with self.assertRaises(SystemExit): self.run_("category", "zza", "coach", role="Manager")

class TestMerge(T):
    def test_fusion_complete(self):
        out = self.run_("merge", "zza", "zzb"); P = self.P(); G = self.G(); a = P["zza"]
        self.assertNotIn("zzb", P); self.assertEqual(a["real"], "Jean Test"); self.assertEqual(a["bio"], "bio B"); self.assertEqual(a["games"], ["VALORANT", "Fortnite"])
        self.assertEqual(len(a["hist"]), 2); self.assertEqual(len(a["lq"]), 2); self.assertEqual(a["stats"], [["Gains", "10 €"]]); self.assertEqual(a["status"], "Actuel")
        self.assertEqual(a["join"], "2024-01-01" if False else min("2026-01-01", "2026-01-01"))
        self.assertIn("zza", G["fortnite"]["former"]); self.assertNotIn("zzb", G["fortnite"]["former"])
        self.assertNotIn("zza", G["valorant"]["former"]); self.assertNotIn("zzb", json.dumps(lib.load("games")))   # présent dans players -> retiré de former
        S = lib.load("site"); self.assertNotIn('"zzb"', json.dumps(S)); self.assertIn('"zza"', json.dumps(S))
    def test_alias_empeche_la_recreation_du_profil_absorbe(self):
        self.run_("merge", "zza", "zzb"); a = self.P()["zza"]; self.assertEqual(a["aliases"], ["ZzB"])
        import create_person as cp
        wt = "{{Infobox player\n|id=ZzB\n|name=Jean Test\n|country=France\n}}"
        def get(url, h=None, gap=0): return {"query": {"pages": [{"title": "ZzB", "revisions": [{"slots": {"main": {"content": wt}}}]}]}}
        r = cp.run(argparse.Namespace(urls="https://liquipedia.net/valorant/ZzB", game="valorant", type="auto", role="", team="", join="", attach=False), get)
        self.assertFalse(r[0]["ok"]); self.assertEqual(r[0]["id"], "zza"); self.assertNotIn("zzb", self.P())
    def test_conflits_signales_pas_ecrases(self):
        P = self.P(); P["zza"]["bio"] = "bio A"; P["zza"]["real"] = "A Réel"; lib.save("persons", P)
        out = self.run_("merge", "zza", "zzb"); a = self.P()["zza"]
        self.assertEqual((a["bio"], a["real"]), ("bio A", "A Réel")); self.assertIn("bio différent", out); self.assertIn("real différent", out)
    def test_fusion_meme_profil_refusee(self):
        with self.assertRaises(SystemExit): self.run_("merge", "zza", "zza")
    def test_dry_run_ne_touche_rien(self):
        before = (self.P(), self.G()); self.run_("merge", "zza", "zzb", dry=True); self.assertEqual(before, (self.P(), self.G()))

class TestRenameRoster(T):
    def test_rename(self):
        self.run_("rename", "zza", "zz-alpha"); P = self.P(); self.assertIn("zz-alpha", P); self.assertNotIn("zza", P); self.assertEqual(P["zz-alpha"]["id"], "zz-alpha")
        self.assertIn("zz-alpha", self.G()["valorant"]["players"])
        with self.assertRaises(SystemExit): self.run_("rename", "zz-alpha", "zzb")
    def test_roster_add_remove(self):
        self.run_("roster", "zzb", "valorant", "coaches", "add"); V = self.G()["valorant"]; self.assertIn("zzb", V["coaches"]); self.assertNotIn("zzb", V["former"])
        self.run_("roster", "zzb", "valorant", "coaches", "remove"); self.assertNotIn("zzb", self.G()["valorant"]["coaches"])

class TestValid(T):
    def test_validate_ok_apres_operations(self):
        self.run_("category", "zza", "coach"); self.run_("merge", "zza", "zzb"); self.run_("set", "zza", "bio", "Une bio.")
        dst = os.path.join(tempfile.mkdtemp(), "p"); shutil.copytree(PROJECT, dst, ignore=shutil.ignore_patterns(".git")); shutil.rmtree(os.path.join(dst, "data")); shutil.copytree(os.path.join(self.tmp, "data"), os.path.join(dst, "data"))
        r = subprocess.run([sys.executable, os.path.join(dst, "scripts/validate.py")], capture_output=True, text=True); shutil.rmtree(os.path.dirname(dst))
        self.assertNotIn("ERREUR", r.stdout, r.stdout)


class TestDepartEtDoublons(T):
    def test_category_retire_de_toutes_les_listes(self):
        G = lib.load("games"); V = G["data"]["valorant"]
        for l in ("players", "coaches", "staff"): V.setdefault(l, []).append("zza") if "zza" not in V.get(l, []) else None
        lib.save("games", G)
        self.run_("category", "zza", "coach", role="Head Coach")
        V = self.G()["valorant"]
        self.assertEqual([l for l in ("players", "coaches", "staff") if "zza" in V.get(l, [])], ["coaches"])
        self.assertEqual(V["coaches"].count("zza"), 1)
    def test_cleanup_garde_la_liste_de_la_categorie(self):
        G = lib.load("games"); V = G["data"]["valorant"]; V.setdefault("staff", []).append("zza"); V.setdefault("coaches", []).append("zza"); lib.save("games", G)
        P = self.P(); P["zza"]["hist"].append(list(P["zza"]["hist"][0])); lib.save("persons", P)
        self.run_("cleanup", "zza")
        V = self.G()["valorant"]
        self.assertEqual([l for l in ("players", "coaches", "staff") if "zza" in V[l]], ["players"])
        self.assertEqual(len(self.P()["zza"]["hist"]), 1)
    def test_leave(self):
        self.run_("leave", "zza", "valorant", "2026-12-01")
        p = self.P()["zza"]; V = self.G()["valorant"]
        self.assertEqual((p["status"], p["hist"][0][6], p["hist"][0][5]), ("Ancien", "former", "2026-12-01"))
        self.assertNotIn("zza", V["players"]); self.assertIn("zza", V["former"])
    def test_leave_sans_date_ni_jeu(self):
        self.run_("leave", "zza"); p = self.P()["zza"]
        self.assertEqual((p["status"], p["hist"][0][6], p["hist"][0][5]), ("Ancien", "former", ""))
    def test_leave_date_invalide(self):
        with self.assertRaises(SystemExit): self.run_("leave", "zza", "valorant", "demain")

if __name__ == "__main__": unittest.main()
