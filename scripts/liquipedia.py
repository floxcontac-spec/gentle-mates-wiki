#!/usr/bin/env python3
"""Lecture de Liquipedia : UNIQUEMENT l'API MediaWiki (les pages HTML du site sont interdites aux robots).
Limites respectées : 1 requête / 2 s, « action=parse » 1 / 30 s, gzip, User-Agent identifié, cache local de 24 h.
Rien n'est déduit : une information absente ou illisible reste vide."""
import hashlib, html as htmlmod, json, os, re, sys, time, urllib.parse, urllib.error
from datetime import date
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(__file__))
import lib
from fetch_tournament import template_block, field, TIERS, ordinal, raw_place

class LqError(Exception): pass

def clean(t):
    """Texte venant de Liquipedia, affiché tel quel par le site : aucun caractère pouvant former du HTML."""
    t = htmlmod.unescape(str(t or "")).replace("\xa0", " ")
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    return re.sub(r"\s+", " ", re.sub(r"[<>\"`]", "", t)).strip()

def parse_url(u):
    m = re.match(r"https?://liquipedia\.net/([a-z0-9]+)/(.+?)(?:[?#].*)?$", (u or "").strip())
    if not m: raise LqError(f"adresse Liquipedia invalide : « {u} »")
    return m.group(1), urllib.parse.unquote(m.group(2))

def page_url(wiki, title): return f"https://liquipedia.net/{wiki}/{urllib.parse.quote(title.replace(' ', '_'), safe='/:_()')}"

class Client:
    def __init__(self, get=lib.http_json, ua=None, cache=None, ttl=86400, sleep=time.sleep):
        self.get, self.sleep, self.ttl = get, sleep, ttl
        self.ua = ua or lib.user_agent()
        self.cache = cache if cache is not None else os.path.join(lib.ROOT, ".cache", "liquipedia")

    def api(self, wiki, params, gap):
        url = f"https://liquipedia.net/{wiki}/api.php?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": "2"})
        path = os.path.join(self.cache, hashlib.sha1(url.encode()).hexdigest() + ".json") if self.cache else ""
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f: c = json.load(f)
                if time.time() - c["t"] < self.ttl: return c["r"], c["d"]
            except (ValueError, KeyError): pass
        for attempt in (1, 2, 3):
            try: r = self.get(url, {"User-Agent": self.ua}, gap); break
            except SystemExit as e: raise LqError(str(e))                      # 429 : on n'insiste pas
            except urllib.error.HTTPError as e:
                if e.code == 403: raise LqError("accès refusé par Liquipedia (403) : vérifier le User-Agent ; l'adresse IP peut être bloquée temporairement")
                if e.code < 500 or attempt == 3: raise LqError(f"erreur HTTP {e.code} de Liquipedia")
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                if attempt == 3: raise LqError(f"Liquipedia injoignable : {e}")
            except ValueError: raise LqError("réponse illisible de Liquipedia (pas du JSON)")
            self.sleep(max(gap, 5 * attempt))
        if "error" in r: raise LqError(f"Liquipedia : {r['error'].get('info') or r['error'].get('code')}")
        today = date.today().isoformat()
        if path:
            os.makedirs(self.cache, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f: json.dump({"t": time.time(), "d": today, "r": r}, f)
        return r, today

    def html(self, wiki, title):
        r, d = self.api(wiki, {"action": "parse", "page": title, "prop": "text", "redirects": "1"}, 30.5)
        if "parse" not in r: raise LqError(f"page introuvable : {wiki}/{title}")
        return r["parse"]["title"], r["parse"]["text"], d

    def wikitexts(self, wiki, titles):
        """{titre demandé: wikicode} : jusqu'à 50 pages par requête."""
        out = {}; titles = list(dict.fromkeys(titles))
        for i in range(0, len(titles), 50):
            batch = titles[i:i + 50]
            r, _ = self.api(wiki, {"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                                   "titles": "|".join(batch), "redirects": "1"}, 2.1)
            q = r.get("query", {})
            moves = {x["from"]: x["to"] for x in q.get("normalized", [])}
            redir = {x["from"]: x["to"] for x in q.get("redirects", [])}
            pages = {p["title"]: p["revisions"][0]["slots"]["main"]["content"] for p in q.get("pages", []) if "revisions" in p}
            for t in batch:
                n = moves.get(t, t); n = redir.get(n, n)
                if n in pages: out[t] = pages[n]
        return out

# ---------------------------------------------------------------- tableaux (résultats, distinctions)
VOID = {"br", "img", "hr", "input", "meta", "link", "wbr", "source", "area", "col"}

class Tables(HTMLParser):
    """Tous les tableaux : en-têtes et lignes, colspan déplié. Les éléments masqués (clés de tri) sont ignorés."""
    def __init__(self):
        super().__init__(); self.tables = []; self.stack = []; self.row = None; self.cell = None; self.hidden = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.hidden:
            if tag not in VOID: self.hidden.append(tag)
            return
        if "display:none" in (a.get("style") or "").replace(" ", ""):
            if tag not in VOID: self.hidden.append(tag)
            return
        if tag == "table": self.stack.append((self.row, self.cell)); self.tables.append({"headers": [], "rows": [], "open": True}); self.row = self.cell = None
        elif tag == "tr": self.row = []
        elif tag in ("td", "th") and self.row is not None:
            span = a.get("colspan") or "1"
            self.cell = {"th": tag == "th", "text": "", "names": [], "hrefs": [], "links": [], "a": False, "span": int(span) if span.isdigit() else 1}
        if self.cell is not None:
            if tag == "a": self.cell["a"] = True; self.cell["links"].append("")
            if a.get("data-highlightingclass"): self.cell["names"].append(a["data-highlightingclass"])
            if tag == "img" and a.get("alt") and not re.search(r"\.(png|jpe?g|svg|gif)$|logo|icon", a["alt"], re.I): self.cell["names"].append(a["alt"])
            h = a.get("href") or ""
            if tag == "a" and h.startswith("/") and "redlink" not in h and not re.search(r"/(File|Category|Special|Template):", h):
                self.cell["hrefs"].append(h)
                if a.get("title"): self.cell["names"].append(a["title"])
    def _open(self): return next((t for t in reversed(self.tables) if t["open"]), None)
    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]: self.hidden.pop()
            return
        if tag == "a" and self.cell is not None: self.cell["a"] = False
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row += [self.cell] * min(self.cell["span"], 20); self.cell = None
        elif tag == "tr" and self.row is not None:
            t = self._open()
            if t is not None and self.row:
                if all(c["th"] for c in self.row):
                    if len({id(c) for c in self.row}) > 1: t["headers"] = [clean(c["text"]).lower() for c in self.row]
                else: t["rows"].append(self.row)
            self.row = None
        elif tag == "table" and self.stack:
            t = self._open()
            if t is not None: t["open"] = False
            self.row, self.cell = self.stack.pop()
    def handle_data(self, d):
        if not self.hidden and self.cell is not None:
            self.cell["text"] += d
            if self.cell["a"]: self.cell["links"][-1] += d

def _cells(row, headers, pattern):
    seen = []
    for h, c in zip(headers, row):
        if re.search(pattern, h) and not any(c is x for x in seen): seen.append(c)
    return seen

def _name(c):
    """Nom complet (attributs) de préférence au sigle affiché."""
    return clean(next((n for n in c["names"] if clean(n)), "") or c["text"]) if c else ""

def _partial_date(s):
    m = re.search(r"(\d{4})-(\d\d|\?\?)-(\d\d|\?\?)", s or "")
    if not m: return "", False
    y, mo, d = m.groups()
    if mo == "??": return y, True
    return (f"{y}-{mo}", True) if d == "??" else (f"{y}-{mo}-{d}", False)

def _players(cells):
    """Pseudos d'une colonne « Player / Roster » : texte des liens, sinon texte de la cellule."""
    out = []
    for c in cells:
        names = [x for x in map(clean, c["links"]) if x] or [clean(x) for x in c["text"].split(",")]
        out += [n for n in names if re.search(r"\w", n) and n.upper() != "TBD" and n not in out]
    return ", ".join(out)

GM_TEAM = re.compile(r"gentle\s*(mates|green|pink)|(?<![a-z0-9])m8(?![a-z0-9])", re.I)

# Call of Duty Academy : deux équipes. Avant l'annonce (25/11/2026), elles jouaient sous un nom provisoire.
ACADEMY_SLUG, ACADEMY_GAME, ACADEMY_ANNOUNCED = "call-of-duty-academy", "Call of Duty Academy", "2026-11-25"
ACADEMY = {"Gentle Green": {"names": ("gentlegreen", "gentlematesgreen", "m8g", "m8green"), "temp": ("orglesswin", "orgl"),
                            "members": ("flames", "diamondcon", "craze", "gwinn", "xotic")},
           "Gentle Pink": {"names": ("gentlepink", "gentlematespink", "m8p", "m8pink"), "temp": ("friesinthebag", "fryinthebag", "fitb", "fry"),
                           "members": ("kb", "manny", "prodahh", "ruper", "denza")}}

def academy_team(team, pseudo="", day=""):
    """Équipe Academy désignée par « team », ou ''. Un nom provisoire ne compte que pour ses membres, fin 2026."""
    n = lib.norm(team or "")
    for name, a in ACADEMY.items():
        if n in a["names"]: return name
        if n in a["temp"] and lib.norm(pseudo) in a["members"] and "2026-10-26" <= (day or "") < ACADEMY_ANNOUNCED: return name
    return ""

def _blocks(text, name):
    for m in re.finditer(r"\{\{\s*" + name + r"\s*(?=[|\n}])", text, re.I):
        yield template_block(text[m.start():], name)

def parse_lineup(wikitext, team=""):
    """Joueurs Gentle Mates inscrits sur une page de tournoi (TeamCard ou TeamParticipants), sans le staff.
    Retourne '' si l'équipe est absente ou si plusieurs compositions différentes rendent le choix incertain."""
    text = re.sub(r"<!--.*?-->", "", wikitext or "", flags=re.S)
    found = []   # (nom d'équipe, joueurs)
    for b in _blocks(text, "TeamCard"):
        name = clean(field(b, "team", "link"))
        if not GM_TEAM.search(name): continue
        names = [clean(x) for x in re.findall(r"\|\s*p\d+\s*=\s*([^|\n{}]*)", b)]
        found.append((name, [n for n in names if n]))
    for b in _blocks(text, "Opponent"):
        m = re.match(r"\{\{\s*Opponent\s*\|\s*([^|\n{}=]+)", b, re.I)
        if not m or not GM_TEAM.search(m.group(1)): continue
        names = []
        for p in _blocks(b, "Person"):
            if re.search(r"\|\s*(role\s*=\s*[^|}]*(coach|manager|analyst)|type\s*=\s*staff|played\s*=\s*(false|no))", p, re.I): continue
            n = re.match(r"\{\{\s*Person\s*\|\s*([^|{}=\n]+)", p, re.I)
            if n: names.append(clean(n.group(1)))
        found.append((clean(m.group(1)), names))
    found = [(t, list(dict.fromkeys(n))) for t, n in found if n]
    ac = academy_team(team)
    if ac: found = [x for x in found if academy_team(x[0]) == ac]           # jamais la composition de l'autre équipe
    elif team: found = [x for x in found if lib.norm(x[0]) == lib.norm(team)] or found
    lineups = {", ".join(n) for _, n in found}
    return lineups.pop() if len(lineups) == 1 else ""

def parse_results(html, wiki):
    """Retourne (résultats, distinctions) lus dans les tableaux « Date / … / Tournament »."""
    p = Tables(); p.feed(html); results, awards = [], []
    for t in p.tables:
        h = t["headers"]
        has = lambda rx: any(re.search(rx, x) for x in h)
        is_res = has(r"^date") and has(r"^place|placement") and has(r"tournament")
        is_aw = has(r"^date") and has(r"award") and not has(r"^place|placement") and has(r"tournament")
        if not (is_res or is_aw): continue
        for row in t["rows"]:
            dc = _cells(row, h, r"^date"); d, unsure = _partial_date(dc[0]["text"] if dc else "")
            tc = _cells(row, h, r"tournament")
            named = [c for c in tc if clean(c["text"])]
            comp = clean(named[-1]["text"]) if named else (_name(tc[-1]) if tc else "")
            if not d or not comp: continue
            href = next((x for c in reversed(tc) for x in c["hrefs"] if x.startswith(f"/{wiki}/")), "")
            url = "https://liquipedia.net" + re.sub(r"[#?].*$", "", href).replace("'", "%27") if href else ""
            tier_c = _cells(row, h, r"^tier"); tier = clean(tier_c[0]["text"]) if tier_c else ""
            e = {"d": d, "t": tier, "c": comp, "u": url}
            if unsure: e["incertain"] = True
            if is_aw:
                ac = _cells(row, h, r"award"); e["a"] = clean(ac[-1]["text"]) if ac else ""
                if e["a"]: awards.append(e)
                continue
            pc = _cells(row, h, r"^place|placement"); place = clean(pc[0]["text"]) if pc else ""
            if not re.search(r"\d", place): continue
            rc = _cells(row, h, r"^(result|score|opponent|vs)")
            tm = _cells(row, h, r"^team"); pr = _cells(row, h, r"^prize")
            prize = clean(pr[-1]["text"]) if pr else ""
            e.update(p=ordinal(place), raw=raw_place(place), s=clean(rc[0]["text"]) if rc else "",
                     o=_name(rc[-1]) if len(rc) > 1 else "", tm=_name(tm[-1]) if tm else "",
                     pr=prize if re.search(r"\d", prize) else "")
            pl = _players(_cells(row, h, r"^(player|participant|roster|line-?up)"))
            if pl: e["pl"] = pl
            results.append(e)
    return results, awards

# ---------------------------------------------------------------- historique d'équipes
class Lines(HTMLParser):
    BLOCK = {"tr", "div", "li", "br", "p", "table", "ul", "h1", "h2", "h3", "h4"}
    def __init__(self): super().__init__(); self.out = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"): self.skip += 1
        self.out.append("\n" if tag in self.BLOCK else " ")
    def handle_endtag(self, tag):
        if tag in ("style", "script"): self.skip -= 1
        self.out.append("\n" if tag in self.BLOCK else " ")
    def handle_data(self, d):
        if not self.skip: self.out.append(d.replace("\n", " "))

RANGE = re.compile(r"^(\d{4}-(?:\d\d|\?\?)-(?:\d\d|\?\?))\s*[—–]\s*(\d{4}-(?:\d\d|\?\?)-(?:\d\d|\?\?)|present)?\s*(.*)$", re.I)

def _stint(start, end, team):
    a, u1 = _partial_date(start); b, u2 = _partial_date(end)
    role = ""; m = re.search(r"\(([^()]*(?:coach|manager|analyst|inactive|loan|stand-?in|substitute|trial|captain)[^()]*)\)\s*$", team, re.I)
    if m: role, team = m.group(1), team[:m.start()]
    team = clean(team)
    return {"team": team, "role": clean(role), "start": a, "end": b, "incertain": u1 or u2} if team else None

def parse_history(html, wikitext=""):
    """Passages en équipe : lignes « date — date  Équipe » de l'infobox ; à défaut, modèles {{TH|…}} du wikicode."""
    p = Lines(); p.feed(html or ""); lines = [re.sub(r"\s+", " ", x).strip() for x in "".join(p.out).split("\n")]
    lines = [x for x in lines if x]; out = []
    for i, x in enumerate(lines):
        m = RANGE.match(x)
        if not m: continue
        team = m.group(3) or (lines[i + 1] if i + 1 < len(lines) and not RANGE.match(lines[i + 1]) else "")
        s = _stint(m.group(1), m.group(2) or "", team)
        if s and s not in out: out.append(s)
    if not out:
        for m in re.finditer(r"\{\{\s*TH\s*\|([^|{}]+)\|((?:\[\[[^\]]*\]\]|[^|{}])+)(?:\|([^{}]*))?\}\}", wikitext or ""):
            r = RANGE.match(m.group(1).strip() + " ")
            if not r: continue
            extra = clean((m.group(3) or "").split("|")[0])
            s = _stint(r.group(1), r.group(2) or "", clean(m.group(2)) + (f" ({extra})" if extra else ""))
            if s and s not in out: out.append(s)
    return out

# ---------------------------------------------------------------- identité et tournois
def parse_identity(wikitext):
    ib = template_block(wikitext, r"Infobox\s+(?:player|person)")
    if not ib: return None
    born = re.search(r"\d{4}-\d\d-\d\d", field(ib, "birth_date"))
    return {"pseudo": clean(field(ib, "id")), "real": clean(field(ib, "romanized_name", "name")),
            "country": clean(field(ib, "country", "nationality")), "born": born.group(0) if born else ""}

def parse_tournament(wikitext):
    ib = template_block(wikitext, r"Infobox\s+league")
    if not ib: return {}
    day = lambda *n: (re.search(r"\d{4}-\d\d-\d\d", field(ib, *n)) or [""])[0]
    orgs = [clean(field(ib, n)) for n in ("organizer", "organizer2", "organizer3")]
    usd, loc, cur = clean(field(ib, "prizepoolusd")), clean(field(ib, "prizepool")), clean(field(ib, "localcurrency")).upper()
    pool, devise = (usd, "USD") if usd else (loc, cur or ("USD" if loc.startswith("$") else ""))
    o = {"org": ", ".join(x for x in orgs if x), "start": day("sdate", "startdate"), "end": day("edate", "enddate", "date"),
         "pool": pool.lstrip("$"), "devise": devise if pool else ""}
    return {k: v for k, v in o.items() if v}
