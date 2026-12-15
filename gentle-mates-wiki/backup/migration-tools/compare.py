import json,sys,hashlib,base64,os,re,threading,http.server,socketserver,io
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops
ORIG='file:///mnt/user-data/uploads/Gentle_Mates_Wiki___Phase_1_v15.html'
SITE='/home/claude/work/site'
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=SITE,**k)
    def log_message(s,*a): pass
srv=(setattr(socketserver.TCPServer,'allow_reuse_address',True) or socketserver.TCPServer(('127.0.0.1',8766),H)); threading.Thread(target=srv.serve_forever,daemon=True).start()
NEW='http://127.0.0.1:8766/index.html'
STATE_JS="""()=>({P:JSON.parse(JSON.stringify(P)),DATA:JSON.parse(JSON.stringify(DATA)),GAMES,FG,FGCAT,NOTES,SRC,SP_NOW,SP_OLD,DIR,TLE,NAV,FLAG,FLAGFR,SRC_EXTRA,
 GINV,GINV2,GLOGOkeys:Object.keys(GLOGO).sort(),SLOGOkeys:Object.keys(SLOGO).sort(),SLOGObg:Object.fromEntries(Object.entries(SLOGO).map(([k,v])=>[k,v.bg])),
 NEWS,MATCHES,LIQUIPEDIA_MATCHES,VIDEOS,MEDIA,FEATURED,DONATE_URL,YT_CHANNEL_ID,HERO_W:HERO.W,HERO_H:HERO.H,HERO_polys:HERO.polys,HERO_IDS,
 SOURCES,PLAYERS:PLAYERS.map(p=>p.id)})"""
def hbin(b): return hashlib.sha256(b).hexdigest()[:16]
errs={'orig':[],'new':[]}
with sync_playwright() as pw:
    br=pw.chromium.launch()
    def mk(tag,url,vp):
        ctx=br.new_context(viewport=vp,reduced_motion='reduce'); pg=ctx.new_page()
        pg.on('console',lambda m:errs[tag].append(m.text) if m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text and 'Failed to load resource' not in m.text else None)
        pg.on('pageerror',lambda e:errs[tag].append('PAGEERROR '+str(e)))
        pg.goto(url,wait_until='commit'); pg.wait_for_function("typeof route==='function' && document.querySelector('#app').innerHTML.length>100",timeout=30000)
        return ctx,pg
    vp={'width':1280,'height':900}
    co,po=mk('orig',ORIG,vp); cn,pn=mk('new',NEW,vp)
    so=po.evaluate(STATE_JS); sn=pn.evaluate(STATE_JS)
    # normalise photos : orig = data URI webp ; new = chemin
    def norm_p(st,orig):
        for p in st['P'].values():
            ph=p.get('photo','')
            if orig: p['photo']=hbin(base64.b64decode(ph.split(',',1)[1])) if ph else ''
            else: p['photo']=hbin(open(f"{SITE}/{ph}",'rb').read()) if ph else ''
    norm_p(so,True); norm_p(sn,False)
    bad=[k for k in so if json.dumps(so[k],sort_keys=True)!=json.dumps(sn[k],sort_keys=True)]
    print('STATE keys compared:',len(so),'| differences:',bad)
    for k in bad:
        a,b=so[k],sn[k]
        if isinstance(a,dict):
            print(' ',k,'only orig:',set(a)-set(b),'only new:',set(b)-set(a),'diff keys:',[x for x in a if x in b and a[x]!=b[x]][:5])
    print('persons',len(sn['P']),'games',len([k for k in sn['DATA'] if k!='2xko']))
    # routes
    ids=list(so['P'].keys()); games=[g[0] for g in so['GAMES']]
    routes=['accueil','jeux','joueurs','palmares','palmares/titres','palmares/podiums','calendrier','sponsors','apropos','histoire','media','sources','mentions','confidentialite','don','jeux/fighting-games/2xko']
    routes+=['jeux/'+g for g in games]+['palmares/'+g for g in games]+['joueur/'+i for i in ids]+['sponsors/'+x[0] for x in so['SP_NOW']+so['SP_OLD']]
    # mapping chemin -> data URI orig pour normaliser le DOM
    imgmap={}
    for f in os.listdir(f'{SITE}/images/players')+['x']:
        pass
    def dom(pg,r):
        pg.evaluate(f"location.hash='#{r}'"); pg.wait_for_timeout(60)
        return pg.evaluate("document.querySelector('#app').innerHTML+'|'+document.querySelector('#tabs').innerHTML")
    EX=json.load(open('extracted.json'))
    def nimg_orig(h):
        h=h.replace(EX['LOGO'],'IMG:LOGO').replace(EX['LOGO2'],'IMG:LOGO2'); return nimg_orig0(h)
    def nimg_orig0(h): return re.sub(r'data:image/webp;base64,([A-Za-z0-9+/=]+)',lambda m:'IMG:'+hbin(base64.b64decode(m.group(1))),h)
    def nimg_new(h):
        h=h.replace('images/other/logo2.webp','IMG:LOGO2').replace('images/other/logo.webp','IMG:LOGO'); return nimg_new0(h)
    def nimg_new0(h): return re.sub(r'(?:src=")(images/[^"]+\.webp)',lambda m:'src="IMG:'+hbin(open(f'{SITE}/'+m.group(1),'rb').read()),h).replace('src="IMG','src="IMG')
    diff=[]
    for r in routes:
        a=dom(po,r); b=dom(pn,r)
        a=nimg_orig(a).replace('src="IMG','src="IMG'); b=nimg_new(b)
        a=re.sub(r'src="IMG:','IMG:',a); b=re.sub(r'src="IMG:','IMG:',b)
        a=re.sub(r'src="(?=IMG)','',a)
        if a!=b: diff.append(r)
    print('ROUTES compared:',len(routes),'| DOM differences:',diff)
    # captures d'écran pixel à pixel
    shots=['accueil','jeux','jeux/valorant','jeux/call-of-duty','jeux/rocket-league','joueurs','joueur/marinelord','joueur/zen','palmares','calendrier','sponsors','apropos','media','sources','don','mentions']
    pix={}
    for name,v in [('desktop',{'width':1280,'height':900}),('mobile',{'width':390,'height':844})]:
        for c in (co,cn): c.close()
        co,po=mk('orig',ORIG,v); cn,pn=mk('new',NEW,v)
        for r in shots:
            for pg in (po,pn): pg.evaluate(f"location.hash='#{r}'"); pg.wait_for_timeout(700)
            ia=Image.open(io.BytesIO(po.screenshot(full_page=True))).convert('RGB'); ib=Image.open(io.BytesIO(pn.screenshot(full_page=True))).convert('RGB')
            if ia.size!=ib.size: pix[f'{name}:{r}']=f'size {ia.size} vs {ib.size}'; continue
            d=ImageChops.difference(ia,ib).getbbox()
            import numpy as np; df=np.abs(np.array(ia).astype(int)-np.array(ib).astype(int)).sum(2); pix[f'{name}:{r}']='identique' if d is None else ('quasi-identique (%d px, écart max %d/765)'%((df>0).sum(),df.max()) if df.max()<=12 else f'DIFF bbox {d} max {df.max()}')
    n_same=sum(1 for v in pix.values() if v=='identique' or v.startswith('quasi')); print('SCREENSHOTS identiques:',n_same,'/',len(pix)); 
    for k,v in pix.items():
        if v!='identique': print('  ',k,v)
    # interactions
    def interact(pg):
        out={}
        pg.evaluate("location.hash='#accueil'"); pg.wait_for_timeout(100)
        pg.fill('#q','marine'); pg.wait_for_timeout(200); out['search']=pg.evaluate("document.querySelector('#res').innerText.slice(0,200)")
        pg.evaluate("location.hash='#joueurs'"); pg.wait_for_timeout(100)
        pg.fill('#pq','zen'); pg.wait_for_timeout(100); out['filter']=pg.evaluate("document.querySelector('#pl').innerText.slice(0,200)")
        pg.evaluate("location.hash='#jeux/valorant'"); pg.wait_for_timeout(100)
        pg.evaluate("openP('"+'zen'+"','valorant')"); out['dlg']=pg.evaluate("document.querySelector('#dlg').innerText.slice(0,300)")
        pg.evaluate("document.querySelector('#dlg').close()")
        pg.evaluate("location.hash='#palmares'"); pg.wait_for_timeout(100)
        pg.select_option('#qg',index=1); pg.wait_for_timeout(100); out['pal']=pg.evaluate("document.querySelector('#qlist').innerText.slice(0,200)")
        return out
    io_,in_=interact(po),interact(pn); print('INTERACTIONS (recherche, filtre, popup, palmarès) identiques:',io_==in_)
    # images : chargement réel
    pn.evaluate("location.hash='#accueil'"); pn.wait_for_timeout(500)
    broken=pn.evaluate("[...document.images].filter(i=>!i.complete||i.naturalWidth==0).map(i=>i.src)")
    print('images cassées (accueil):',broken)
    reqs=[]; pn.on('response',lambda r:reqs.append((r.status,r.url)) if r.status>=400 and 'fonts.g' not in r.url else None)
    for r in ['accueil','jeux','joueurs','sponsors','apropos','joueur/zen']+['jeux/'+g for g in games]:
        pn.evaluate(f"location.hash='#{r}'"); pn.wait_for_timeout(250)
    print('requêtes en erreur (HTTP>=400):',reqs)
    print('ERREURS JS/console  orig:',errs['orig'],' new:',errs['new'])
    br.close()
