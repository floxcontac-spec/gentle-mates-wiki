#!/usr/bin/env python3
"""Actualités (RSS/Atom) et vidéos (flux YouTube) -> data/news.json et data/videos.json.
Sources déclarées dans data/sources.json > feeds (ajouter une source = ajouter une ligne, aucun code à toucher).
  feeds.news   : [{"name": "...", "url": "https://.../rss", "tag": "Presse"}]
  feeds.videos : [{"name": "...", "youtube_channel_id": "UC..."}]
Vidéos YouTube : SANS les Shorts. Le flux « chaîne » les mélange ; on lit donc les listes automatiques de YouTube
(UULF = vidéos longues, UULV = directs rediffusés ; option "include_live": false pour ne garder que les vidéos publiées).
N'ajoute que de nouveaux éléments (dédoublonnage par url / id), ne supprime ni ne modifie jamais l'existant."""
import os, sys, re, urllib.error, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from lib import load, save, http_get
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}
T = lambda el, p: (el.findtext(p, namespaces=NS) or "").strip()

def parse_news(xml, src, limit=10):
    root = ET.fromstring(xml); out = []
    for it in root.iter("item"):
        out.append({"title": T(it, "title"), "date": (T(it, "pubDate")), "url": T(it, "link"), "tag": src.get("tag", ""), "source": src["name"], "auto": True})
    for e in root.findall("a:entry", NS):
        l = e.find("a:link", NS)
        out.append({"title": T(e, "a:title"), "date": T(e, "a:published")[:10], "url": l.get("href") if l is not None else "", "tag": src.get("tag", ""), "source": src["name"], "auto": True})
    return [x for x in out if x["title"] and x["url"]][:limit]

def parse_videos(xml, limit=10):
    root = ET.fromstring(xml)
    return [{"id": T(e, "yt:videoId"), "title": T(e, "a:title"), "date": T(e, "a:published")[:10], "auto": True} for e in root.findall("a:entry", NS) if T(e, "yt:videoId")][:limit]

def yt_urls(cid, include_live=True):
    """URL des flux YouTube sans Shorts. UC… -> UULF… (vidéos longues) et UULV… (directs)."""
    base = "https://www.youtube.com/feeds/videos.xml?"
    if not re.match(r"^UC[\w-]{22}$", cid or ""):
        print(f"  identifiant de chaîne inhabituel « {cid} » : flux complet de la chaîne utilisé (Shorts possibles)")
        return [base + "channel_id=" + str(cid)]
    urls = [base + "playlist_id=UULF" + cid[2:]]
    if include_live: urls.append(base + "playlist_id=UULV" + cid[2:])
    return urls

def run(get=http_get):
    cfg = load("sources")["feeds"]; news = load("news"); vids = load("videos"); ch = False
    for s in cfg.get("news", []):
        have = {x.get("url") for x in news}
        new = [x for x in parse_news(get(s["url"], {"User-Agent": "GentleMatesWiki/1.0"}, 2.0), s) if x["url"] not in have]
        news = new + news; print(f"  {s['name']} : {len(new)} nouvelle(s) actualité(s)")
    for s in cfg.get("videos", []):
        have = {x.get("id") for x in vids}; found = {}
        for url in yt_urls(s["youtube_channel_id"], s.get("include_live", True)):
            try: xml = get(url, {"User-Agent": "GentleMatesWiki/1.0"}, 2.0)
            except urllib.error.HTTPError as e: print(f"  {s['name']} : flux indisponible (HTTP {e.code}) : {url}"); continue
            for v in parse_videos(xml, 15): found[v["id"]] = v
        new = sorted((v for i, v in found.items() if i not in have), key=lambda v: v["date"], reverse=True)[:10]
        vids = new + vids; print(f"  {s['name']} : {len(new)} nouvelle(s) vidéo(s) (Shorts exclus)")
    vids.sort(key=lambda v: v.get("date") or "", reverse=True)  # plus récente d'abord (tri stable)
    return save("news", news) | save("videos", vids)

if __name__ == "__main__": print("modifié" if run() else "aucun changement")
if __name__ == "__main__": print("modifié" if run() else "aucun changement")
