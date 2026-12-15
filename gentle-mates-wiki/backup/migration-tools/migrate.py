import json,re,base64,io,os,shutil,hashlib
from PIL import Image
SRC='/mnt/user-data/uploads/Gentle_Mates_Wiki___Phase_1_v15.html'
OUT='/home/claude/work/site'
shutil.rmtree(OUT,ignore_errors=True)
for d in ['css','js','data','images/players','images/logos/games','images/logos/sponsors','images/other','images/people','scripts','.github/workflows']:
    os.makedirs(f'{OUT}/{d}',exist_ok=True)
s=open(SRC,encoding='utf-8').read()
o=json.load(open('extracted.json',encoding='utf-8'))

# ---------- mise en forme JSON lisible (tableaux de primitifs sur une ligne) ----------
def fmt(v,ind=0,w=150):
    sp='  '*ind
    if isinstance(v,dict):
        if not v: return '{}'
        return '{\n'+',\n'.join(f'{sp}  {json.dumps(k,ensure_ascii=False)}: {fmt(x,ind+1,w)}' for k,x in v.items())+'\n'+sp+'}'
    if isinstance(v,list):
        if not v: return '[]'
        one=json.dumps(v,ensure_ascii=False)
        if len(one)+len(sp)<=w and not any(isinstance(x,dict) for x in v): return one
        return '[\n'+',\n'.join(f'{sp}  {fmt(x,ind+1,w)}' for x in v)+'\n'+sp+']'
    return json.dumps(v,ensure_ascii=False)
def dump(name,obj):
    open(f'{OUT}/data/{name}.json','w',encoding='utf-8').write(fmt(obj)+'\n')

def b64(d): return base64.b64decode(d.split(',',1)[-1])
def save_lossless(png_bytes,base):
    """PNG -> WebP lossless (pixels identiques). Garde le PNG si le WebP est plus lourd."""
    im=Image.open(io.BytesIO(png_bytes)); im.load()
    buf=io.BytesIO(); im.save(buf,'WEBP',lossless=True,quality=100,method=6)
    if len(buf.getvalue())<len(png_bytes):
        open(base+'.webp','wb').write(buf.getvalue()); return base+'.webp'
    open(base+'.png','wb').write(png_bytes); return base+'.png'
rel=lambda p:os.path.relpath(p,OUT)
report={}

# ---------- images ----------
assets={}
assets['logo']=rel(save_lossless(b64(o['LOGO']),f'{OUT}/images/other/logo'))
assets['logo2']=rel(save_lossless(b64(o['LOGO2']),f'{OUT}/images/other/logo2'))
assets['picto']=rel(save_lossless(b64(o['PICTO']),f'{OUT}/images/other/picto'))
assets['cod_watermark']=rel(save_lossless(b64(o['PGM']),f'{OUT}/images/other/cod-watermark'))
photos={}
for k,v in o['PHOTO'].items():
    p=f'{OUT}/images/players/{k}.webp'; open(p,'wb').write(base64.b64decode(v)); photos[k]=rel(p)
hero_layers={}
for k,v in o['HERO']['layers'].items():
    p=f'{OUT}/images/other/hero-{k}.webp'; open(p,'wb').write(base64.b64decode(v)); hero_layers[k]=rel(p)
glogo={}
for k,v in o['GLOGO'].items():
    if k=='2xko': continue
    glogo[k]=rel(save_lossless(base64.b64decode(v),f'{OUT}/images/logos/games/{k}'))
slogo={}
for k,v in o['SLOGO'].items():
    slogo[k]={'file':rel(save_lossless(base64.b64decode(v['b']),f'{OUT}/images/logos/sponsors/{k}')),'bg':v['bg']}

# ---------- données ----------
persons={}
for pid,p in o['P'].items():
    q=dict(p); q['photo']=photos.get(pid,'')
    q['num']=q.get('num','') or ''
    persons[pid]=q
dump('persons',persons)
games_data={k:v for k,v in o['GMD']['games'].items() if k!='2xko'}
dump('games',{'games':o['GAMES'],'fighting_games_category':o['FGCAT'],'fighting_games_subgames':o['FG'],'notes':o['NOTES'],'data':games_data})
dump('matches',{'manual':o['MATCHES'],'auto':o['LIQUIPEDIA_MATCHES']})
dump('news',o['NEWS']); dump('videos',o['VIDEOS']); dump('media',o['MEDIA'])
dump('club',{'sources':o['SRC'],'sources_extra':o['SRC_EXTRA'],'directors':o['DIR']})
dump('sponsors',{'now':o['SP_NOW'],'old':o['SP_OLD']})
dump('timeline',o['TLE'])
dump('flags',{'svg':o['FLAG'],'names_fr':o['FLAGFR']})
dump('logos',{'games':glogo,'invert':o['GINV'],'invert2':o['GINV2'],'sponsors':slogo})
dump('site',{'nav':o['NAV'],'donate_url':o['DONATE_URL'],'youtube_channel_id':o['YT_CHANNEL_ID'],'featured':o['FEATURED'],
  'assets':assets,'hero':{'W':o['HERO']['W'],'H':o['HERO']['H'],'layers':hero_layers,'polys':o['HERO']['polys'],'ids':o['HERO_IDS']}})

# ---------- CSS (ordre conservé => cascade identique) ----------
a=s.index('<style>'); b=s.index('</style>')
css=s[a+7:b].split('\n')
parts=[('base',2,30),('layout',31,79),('players',80,161),('pages',162,204),('home',205,233)]
for name,x,y in parts:
    open(f'{OUT}/css/{name}.css','w',encoding='utf-8').write('\n'.join(css[x-1:y]).strip('\n')+'\n')
assert sum(len(css[x-1:y]) for _,x,y in parts)>=len([l for l in css if l.strip()])
head=s[:a]
links=''.join(f'<link rel="stylesheet" href="css/{n}.css">\n' for n,_,_ in parts)
i=s.index('<script>'); j=s.rindex('</script>')
html=head+links+s[b+8:i]+'<script src="js/boot.js"></script></body></html>\n'
open(f'{OUT}/index.html','w',encoding='utf-8').write(html)

# ---------- JS ----------
L=s[i+8:j].split('\n')
g=lambda x,y=None:'\n'.join(L[x-1:(y or x)])
def w(name,txt): open(f'{OUT}/js/{name}.js','w',encoding='utf-8').write(txt.strip('\n')+'\n')
l42=L[41].replace('url(data:image/png;base64,"+SLOGO[k].b+")','url("+SLOGO[k].file+")'); assert 'data:' not in l42
l48=L[47].replace('url(data:image/png;base64,"+GLOGO[k]+")','url("+GLOGO[k]+")'); assert 'data:' not in l48
l50='(()=>{if(document.head){const st=document.createElement("style");st.textContent=".pgm,.pgl{background:url("+SITE_ASSETS.cod_watermark+") center/contain no-repeat}";document.head.appendChild(st)}})();'
w('logos','// Injecte les classes CSS des logos (jeux, sponsors, filigrane CoD) à partir des chemins de data/logos.json et data/site.json.\nGLOGO["2xko"]=GLOGO["fighting-games"];\n'+l42+'\n'+l48+'\n'+l50)
l21='const P={};Object.values(GMD.persons).forEach(p=>P[p.id]={bio:"",stats:[],photo:"",num:"",...p});'
w('state','// État global dérivé des JSON (P = personnes, DATA = données par jeu).\n'+g(20)+'\n'+l21+'\n'+g(22,24)+'\n'+g(36))
w('core','// Utilitaires de rendu et de formatage.\n'+g(37,40)+'\n'+g(43,46)+'\n'+g(49)+'\n'+g(51,68))
w('games','// Pages de jeux (roster, staff, palmarès).\n'+g(69,80))
w('players','// Fiches joueurs, popups, titres et résultats individuels.\n'+g(81,113))
w('sources','// Registre des sources (page Sources).\n'+g(115,123))
w('palmares','// Pages palmarès et statistiques.\n'+g(124,136))
w('calendar','// Calendrier et matchs.\n'+g(137,142))
w('gallery','// Galeries horizontales.\n'+g(143,145))
w('timeline','// Chronologie du club.\n'+g(147)+'\n'+g(152))
w('media','// Page Média.\n'+g(150,151))
w('pages','// Pages du site (accueil, jeux, joueurs, sponsors, à propos, etc.).\n'+g(153,211))
w('players-list','// Liste des joueurs et filtres.\n'+g(212,228))
w('router','// Routeur par hash et navigation.\n'+g(229,239))
w('search','// Recherche globale.\n'+g(240,258))
w('init','// Démarrage.\n'+g(259).replace('PICTO','SITE_ASSETS.picto'))
# vérif : toutes les lignes de code d'origine sont reprises ou volontairement baked
used=set([20,21,22,23,24,36,42,47,48,50,259]+list(range(37,41))+list(range(43,47))+[49]+list(range(51,69))+list(range(69,114))+list(range(115,146))+[147]+list(range(150,260))+[152])
dropped=[n for n in range(1,261) if n not in used and L[n-1].strip()]
print('lignes non reprises (données externalisées ou intégrées au JSON):',dropped)
# remplacements ciblés (HERO / LOGO)
for f in os.listdir(f'{OUT}/js'):
    p=f'{OUT}/js/{f}'; t=open(p,encoding='utf-8').read()
    t2=t.replace('src="data:image/webp;base64,${HERO.layers[k]}"','src="${HERO.layers[k]}"')
    if t2!=t: open(p,'w',encoding='utf-8').write(t2); print('HERO patch dans',f)
print('assets',assets)
