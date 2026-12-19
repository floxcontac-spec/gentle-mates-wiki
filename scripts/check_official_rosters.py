#!/usr/bin/env python3
"""Lit les membres affichés sur gentlemates.com/esports (pages rendues en JavaScript : Chromium / Playwright).
Lecture seule. Respecte robots.txt, une page toutes les 3 s. Utilisé par update_roster.py ; peut aussi être lancé seul
(python3 scripts/check_official_rosters.py --games valorant) pour afficher ce que le site montre."""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from fetch_official_photos import BASE, GAMES, UA, robots_ok

JS = """() => {
  const out = []; let section = "";
  document.querySelectorAll("h1,h2,h3,h4,a[href]").forEach(el => {
    if (/^H[1-4]$/.test(el.tagName)) { const t = (el.innerText || "").trim(); if (t && t.length < 80) section = t; return; }
    let p; try { p = new URL(el.href).pathname } catch (e) { return }
    const m = p.match(/^\\/esports\\/([^\\/]+)\\/([^\\/]+)\\/?$/); if (!m) return;
    const img = el.querySelector("img");
    out.push({kind: m[1], slug: decodeURIComponent(m[2]), href: el.href, section: section, alt: img ? (img.alt || "") : "",
              text: (el.innerText || "").trim().split("\\n").map(s => s.trim()).filter(Boolean).slice(0, 6)});
  });
  return out;
}"""

def scan(games, base=BASE):
    from playwright.sync_api import sync_playwright
    res = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(); ctx = br.new_context(user_agent=UA, viewport={"width": 1440, "height": 1000}); page = ctx.new_page()
        for g in games:
            url = f"{base}?game={g}"
            if not robots_ok(url): res[g] = {"status": "interdit par robots.txt", "members": []}; continue
            try:
                try: page.goto(url, wait_until="networkidle", timeout=60000)
                except Exception: page.wait_for_timeout(5000)
                for _ in range(8): page.evaluate("window.scrollBy(0, window.innerHeight)"); page.wait_for_timeout(400)
                page.wait_for_timeout(1500)
                seen, members = set(), []
                for m in page.evaluate(JS):
                    if m["href"] in seen: continue
                    seen.add(m["href"]); members.append(m)
                res[g] = {"status": "ok", "members": members}
            except Exception as e: res[g] = {"status": f"erreur : {str(e)[:120]}", "members": []}
            time.sleep(3)
        br.close()
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--games", default=",".join(GAMES)); a = ap.parse_args()
    for g, r in scan([x for x in a.games.split(",") if x]).items():
        print(f"\n== {g} ({r['status']}) : {len(r['members'])} membre(s) ==")
        for m in r["members"]: print(f"  {m['alt'] or m['slug']:<20} [{m['kind']}] {m['section']}")
