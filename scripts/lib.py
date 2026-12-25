"""Outils communs aux scripts d'automatisation (stdlib uniquement, sauf Pillow pour les images)."""
import difflib, gzip, json, os, re, sys, time, unicodedata, urllib.request, urllib.error, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

def fmt(v, ind=0, w=150):
    """Même mise en forme que les JSON d'origine : diffs Git minimaux, tableaux de primitives sur une ligne."""
    sp = "  " * ind
    if isinstance(v, dict):
        if not v: return "{}"
        return "{\n" + ",\n".join(f'{sp}  {json.dumps(k, ensure_ascii=False)}: {fmt(x, ind+1, w)}' for k, x in v.items()) + "\n" + sp + "}"
    if isinstance(v, list):
        if not v: return "[]"
        one = json.dumps(v, ensure_ascii=False)
        if len(one) + len(sp) <= w and not any(isinstance(x, dict) for x in v): return one
        return "[\n" + ",\n".join(f"{sp}  {fmt(x, ind+1, w)}" for x in v) + "\n" + sp + "]"
    return json.dumps(v, ensure_ascii=False)

def load(name):
    with open(os.path.join(DATA, name + ".json"), encoding="utf-8") as f: return json.load(f)

def save(name, obj):
    import regles
    for line in regles.nettoyer(name, obj): print("règle du site :", line)
    new = fmt(obj) + "\n"; p = os.path.join(DATA, name + ".json")
    old = open(p, encoding="utf-8").read() if os.path.exists(p) else None
    if old == new: return False
    with open(p, "w", encoding="utf-8") as f: f.write(new)
    return True

def norm(t): return re.sub(r"[^a-z0-9]", "", str(t or "").lower())

def _k(t):
    """Clé de comparaison : sans accents, minuscules, lettres et chiffres seulement."""
    return norm(unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode())

def _files():
    d = os.path.join(ROOT, "images/players")
    return [f for f in sorted(os.listdir(d)) if os.path.splitext(f)[1].lower() in (".webp", ".png", ".jpg", ".jpeg")] if os.path.isdir(d) else []

def local_photo(pid, pseudo=""):
    """Photo déjà présente dans images/players/ : <id>.webp en priorité, sinon même nom sans tenir compte des majuscules,
    des accents, du pseudo ou de l'extension (webp, png, jpg). Rien n'est renommé : le chemin réel du fichier est retourné ('' si aucun).
    Pas de recherche par nom approchant : en cas de différence (« double » / « double61 »), renommer le fichier en <id>.webp."""
    keys = {_k(pid), _k(pseudo)} - {""}; best = None
    for f in _files():
        stem, ext = os.path.splitext(f)
        if _k(stem) not in keys: continue
        rank = (f != f"{pid}.webp", ext.lower() != ".webp", f)
        if best is None or rank < best[0]: best = (rank, f)
    return f"images/players/{best[1]}" if best else ""

def unlinked_photos(persons):
    """Fichiers de images/players/ qu'aucune fiche n'utilise, avec la raison (jamais modifié, simple rapport).
    Retourne [(fichier, raison)]."""
    used = {os.path.basename(p.get("photo", "")) for p in persons.values() if p.get("photo")}
    names = {}
    for p in persons.values():
        for k in {_k(p["id"]), _k(p.get("pseudo", ""))} - {""}: names.setdefault(k, p)
    out = []
    for f in _files():
        if f in used: continue
        k = _k(os.path.splitext(f)[0]); o = names.get(k)
        if o: out.append((f, f"la fiche « {o['id']} » a déjà la photo {o['photo']}" if o.get("photo") else f"la fiche « {o['id']} » existe mais n'a pas été traitée (limitée par only_ids ?)"))
        else:
            near = [names[n]["id"] for n in difflib.get_close_matches(k, list(names), n=2, cutoff=0.6)]
            out.append((f, "aucune fiche à ce nom" + (f" — proche : {', '.join(dict.fromkeys(near))} (renommer le fichier en <id>.webp, ou créer la fiche)" if near else " — créer la fiche (workflow « Créer une fiche joueur ») ou corriger le nom du fichier")))
    return out

def print_unlinked(persons):
    rows = unlinked_photos(persons)
    if rows:
        print(f"\nPhotos présentes dans images/players/ mais non reliées à une fiche ({len(rows)}) :")
        for f, why in rows: print(f"  - {f} : {why}")

def link_local_photos(persons, only=None):
    """Pour chaque fiche SANS photo, relie la photo déjà présente dans images/players/ (sans rien télécharger ni écraser).
    Modifie `persons` en mémoire ; retourne la liste des ids reliés."""
    linked = []
    for pid, p in persons.items():
        if p.get("photo") or (only and pid not in only): continue
        ph = local_photo(pid, p.get("pseudo", ""))
        if ph: p["photo"] = ph; linked.append(pid)
    return linked

_last = {}
def _throttle(host, gap):
    d = time.time() - _last.get(host, 0)
    if d < gap: time.sleep(gap - d)
    _last[host] = time.time()

def user_agent():
    ua = os.environ.get("LIQUIPEDIA_USER_AGENT", "").strip()
    if not ua: sys.exit("LIQUIPEDIA_USER_AGENT manquant (ex. « GentleMatesWiki/1.0 (contact: vous@exemple.fr) »). Exigé par Liquipedia.")
    return ua

def http_get(url, headers=None, gap=2.0, timeout=30):
    """GET avec délai minimal entre deux requêtes vers le même hôte (limites d'API) ; gzip exigé par Liquipedia."""
    _throttle(urllib.parse.urlparse(url).netloc, gap)
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            if r.headers.get("Content-Encoding", "").lower() == "gzip": data = gzip.decompress(data)
            return data
    except urllib.error.HTTPError as e:
        if e.code == 429: sys.exit(f"429 (limite d'API atteinte) pour {url} : arrêt volontaire, réessayez plus tard.")
        raise

def http_json(url, headers=None, gap=2.0): return json.loads(http_get(url, headers, gap).decode("utf-8"))
