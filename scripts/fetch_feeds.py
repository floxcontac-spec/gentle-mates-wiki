#!/usr/bin/env python3
"""Actualités (RSS/Atom) et vidéos (flux YouTube) -> data/news.json et data/videos.json.
Sources déclarées dans data/sources.json > feeds (ajouter une source = ajouter une ligne, aucun code à toucher).
  feeds.news   : [{"name": "...", "url": "https://.../rss", "tag": "Presse"}]
  feeds.videos : [{"name": "...", "youtube_channel_id": "UC..."}]
N'ajoute que de nouveaux éléments (dédoublonnage par url / id), ne supprime ni ne modifie jamais l'existant."""
import os, sys, re, xml.etree.ElementTree as ET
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

def run(get=http_get):
    cfg = load("sources")["feeds"]; news = load("news"); vids = load("videos"); ch = False
    for s in cfg.get("news", []):
        have = {x.get("url") for x in news}
        new = [x for x in parse_news(get(s["url"], {"User-Agent": "GentleMatesWiki/1.0"}, 2.0), s) if x["url"] not in have]
        news = new + news; print(f"  {s['name']} : {len(new)} nouvelle(s) actualité(s)")
    for s in cfg.get("videos", []):
        have = {x.get("id") for x in vids}
        url = f"https://www.youtube.com/feeds/videos.xml?channel_id={s['youtube_channel_id']}"
        new = [x for x in parse_videos(get(url, {"User-Agent": "GentleMatesWiki/1.0"}, 2.0)) if x["id"] not in have]
        vids = new + vids; print(f"  {s['name']} : {len(new)} nouvelle(s) vidéo(s)")
    return save("news", news) | save("videos", vids)

if __name__ == "__main__": print("modifié" if run() else "aucun changement")
