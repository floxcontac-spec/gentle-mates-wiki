#!/usr/bin/env python3
"""Matchs à venir -> data/matches.json, clé « auto » UNIQUEMENT (la clé « manual » n'est jamais modifiée).
Source implémentée : PandaScore (clé gratuite à créer sur pandascore.co -> secret PANDASCORE_TOKEN).
Configuration : data/sources.json > matches.pandascore (enabled + team_id de chaque section).
  --results : écrit des PROPOSITIONS de résultats dans data/proposals/results.json (jamais dans games.json automatiquement).
Règles : pas de doublon (id « pandascore:<id> »), un match incomplet n'écrase jamais une entrée déjà complète,
les matchs passés depuis plus de 12 h sont retirés de « auto »."""
import os, sys, json, argparse, datetime
sys.path.insert(0, os.path.dirname(__file__))
from lib import ROOT, load, save, http_json
API = "https://api.pandascore.co"

def to_match(m, slug, game):
    opp = [o["opponent"]["name"] for o in m.get("opponents", []) if o.get("opponent")]
    if not m.get("begin_at"): return None
    lg = (m.get("league") or {}).get("name", ""); sr = (m.get("serie") or {}).get("full_name", "")
    stream = next((s.get("raw_url") for s in m.get("streams_list", []) if s.get("main")), None)
    return {"id": f"pandascore:{m['id']}", "source": "pandascore", "game": game, "slug": slug, "teams": opp,
            "start": m["begin_at"].replace("Z", "+00:00"), "comp": " · ".join(x for x in (lg, sr) if x), "url": stream or m.get("official_stream_url") or ""}

def complete(m): return bool(m.get("start")) and len(m.get("teams", [])) >= 2

def merge(auto, fresh, now):
    by = {m["id"]: m for m in auto}
    for m in fresh:
        old = by.get(m["id"])
        if old and complete(old) and not complete(m): continue          # ne jamais dégrader une donnée fiable
        by[m["id"]] = {**old, **{k: v for k, v in m.items() if v not in ("", None, [])}} if old else m
    keep = [m for m in by.values() if datetime.datetime.fromisoformat(m.get("end") or m["start"]) > now - datetime.timedelta(hours=12)]
    return sorted(keep, key=lambda m: m["start"])

def run(token, get=http_json, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    cfg = load("sources")["matches"]["pandascore"]
    if not cfg.get("enabled"): print("PandaScore désactivé (data/sources.json > matches.pandascore.enabled)"); return False
    H = {"Authorization": f"Bearer {token}"}; fresh = []
    for t in cfg["teams"]:
        if not t.get("team_id"): print(f"  {t['slug']} : team_id non renseigné, ignoré"); continue
        for m in get(f"{API}/matches/upcoming?filter[opponent_id]={t['team_id']}&sort=begin_at&per_page=20", H, gap=1.0):
            x = to_match(m, t["slug"], t["game"])
            if x: fresh.append(x)
    M = load("matches"); M["auto"] = merge(M["auto"], fresh, now)
    return save("matches", M)

def run_results(token, get=http_json):
    cfg = load("sources")["matches"]["pandascore"]; H = {"Authorization": f"Bearer {token}"}; out = []
    for t in cfg["teams"]:
        if not t.get("team_id"): continue
        for m in get(f"{API}/matches/past?filter[opponent_id]={t['team_id']}&sort=-begin_at&per_page=10", H, gap=1.0):
            sc = {r["team_id"]: r["score"] for r in m.get("results", [])}
            out.append({"id": f"pandascore:{m['id']}", "slug": t["slug"], "date": (m.get("begin_at") or "")[:10], "competition": (m.get("league") or {}).get("name", ""),
                        "teams": [o["opponent"]["name"] for o in m.get("opponents", [])], "scores": list(sc.values()), "winner": (m.get("winner") or {}).get("name", "")})
    os.makedirs(os.path.join(ROOT, "data/proposals"), exist_ok=True)
    with open(os.path.join(ROOT, "data/proposals/results.json"), "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, indent=1)
    print(len(out), "résultat(s) proposé(s)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--results", action="store_true"); a = ap.parse_args()
    tok = os.environ.get("PANDASCORE_TOKEN")
    if not tok: sys.exit("PANDASCORE_TOKEN manquant (GitHub > Settings > Secrets and variables > Actions).")
    print("modifié" if (run_results(tok) if a.results else run(tok)) else "aucun changement")
