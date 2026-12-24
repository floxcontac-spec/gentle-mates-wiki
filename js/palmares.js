// Pages palmarès et statistiques.
// Tournois : une seule liste par jeu (titres + autres résultats), partagée par la page jeu, le palmarès et la liste complète.
// Fortnite reste fusionné (un tournoi = une ligne). Calcul mis en cache ; les données ne sont jamais modifiées.
const TSHOW=10;
const isWin=x=>x.kind=="titles"||x.t.p=="1er";
const isSA=x=>/^[SA]-Tier$/.test(x.t.t||"");
const tdate=x=>/^[1-9]\d{3}-\d\d-\d\d$/.test(x.t.d||"")?x.t.d:"";
const byDate=(a,b)=>tdate(b).localeCompare(tdate(a));
const TC={};
const tlist=slug=>TC[slug]||(TC[slug]=merge(["titles","results"].flatMap(k=>((DATA[slug]||{})[k]||[]).map((t,i)=>({slug,kind:k,i,t})))).sort(byDate));
const tall=scope=>scope=="tous"?GAMES.flatMap(g=>tlist(g[0])).sort(byDate):tlist(scope);
const tmore=(href,label)=>`<div style="margin-top:20px"><a class="dbtn" href="${href}"${label?` aria-label="${label}"`:""}>Afficher plus</a></div>`;
const tsub=t=>`<div class="sub">${t}</div>`;
const SAHINT=" · tiers S et A";
// Bloc « titres » + « autres résultats » : affichage initial limité (10 lignes, autres résultats en tiers S et A).
function tpreview(rows,link,sg,titles){const W=rows.filter(isWin),O=rows.filter(x=>!isWin(x)),w=W.slice(0,TSHOW),o=O.filter(isSA).slice(0,TSHOW);
return (W.length?titles("Titres remportés")+w.map(x=>mRow(x,sg)).join("")+(W.length>w.length?tmore(link("titres"),"Afficher plus de titres remportés"):""):"")+
(O.length?titles("Autres résultats"+SAHINT)+(o.map(x=>mRow(x,sg)).join("")||empty("Aucun résultat de tier S ou A. Les autres tiers sont dans la liste complète."))+(O.length>o.length?tmore(link("autres"),"Afficher plus d’autres résultats"):""):"")}
// Joueurs d'un tournoi : ceux indiqués sur la ligne, plus le rattachement déjà utilisé par les fiches joueurs (gmres).
let PIX=null;
function pindex(){if(PIX)return PIX;PIX={};const add=(x,key,label,sure)=>{const m=PIX[x]||(PIX[x]=new Map()),o=m.get(key);m.set(key,{label,sure:sure||!!(o&&o.sure)})};
const byName=new Map(Object.values(P).map(p=>[nz2(p.pseudo),p]));
ALLR().forEach(x=>(x.t.pl||"").split(", ").filter(Boolean).forEach(raw=>{const n=raw.replace(/^M8 /,""),p=byName.get(nz2(n));add(x.slug+"|"+x.kind+"|"+x.i,p?p.id:"n:"+nz2(n),p?p.pseudo:n,true)}));
Object.values(P).forEach(p=>gmres(p).filter(x=>x.kind!="awards").forEach(x=>add(x.slug+"|"+x.kind+"|"+x.i,p.id,p.pseudo,!x.team)));return PIX}
const rowPlayers=x=>{const s=x.slug=="fortnite"?sibs(x.slug,x.t):[x],ix=pindex(),m=new Map();s.forEach(y=>(ix[y.slug+"|"+y.kind+"|"+y.i]||[]).forEach((v,k)=>{if(!m.has(k)||v.sure)m.set(k,v)}));return m};
// Liste complète (#palmares/<jeu> ou #palmares/tous). Les filtres sont combinables et conservés dans l'adresse.
const FK=["q","type","tier","joueur","jeu","equipe","du","au","tri"];
function tfilters(scope){const rows=tall(scope),players=new Map();if(!rows.length)return empty("Aucun tournoi renseigné.");rows.forEach(x=>rowPlayers(x).forEach((v,k)=>players.set(k,v.label)));
const uniq=f=>[...new Set(rows.map(f).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"fr"));
const tiers=uniq(x=>x.t.t).sort((a,b)=>tierRank(a)-tierRank(b)||a.localeCompare(b)),teams=uniq(x=>x.t.tm);
const sel=(id,label,first,opts)=>`<select id="f-${id}" aria-label="${label}"><option value="">${first}</option>${opts.map(o=>`<option value="${esc(o[0])}">${esc(o[1])}</option>`).join("")}</select>`;
const date=(id,label)=>`<label class="mu fdl">${label} <input type="date" id="f-${id}"></label>`;
return `<div class="bar" id="tbar"><input id="f-q" type="search" placeholder="Nom du tournoi" aria-label="Rechercher un tournoi par nom" autocomplete="off">
${sel("type","Résultat","Tous les résultats",[["titres","Tournois remportés"],["autres","Autres résultats (hors 1re place)"],["podiums","Podiums"]])}
${sel("tier","Tier","Tous les tiers",[["SA","Tiers S et A"]].concat(tiers.map(t=>[t,t])))}
${players.size?sel("joueur","Joueur","Tous les joueurs",[...players].sort((a,b)=>a[1].localeCompare(b[1],"fr",{sensitivity:"base"}))):""}
${scope=="tous"?sel("jeu","Jeu","Tous les jeux",GAMES.filter(g=>tlist(g[0]).length).map(g=>[g[0],g[1]])):""}
${teams.length>1?sel("equipe","Équipe","Toutes les équipes",teams.map(t=>[t,t])):""}
${date("du","Du")}${date("au","Au")}
${sel("tri","Tri","Plus récents d’abord",[["ancien","Plus anciens d’abord"],["place","Meilleur placement"]])}
<button type="button" class="lqb" id="f-reset" style="margin:0">Réinitialiser</button></div>
<p class="mu" id="tcount" aria-live="polite"></p><div id="tres"></div>`}
function tinit(scope,query){if(!$("#tbar"))return;const rows=tall(scope),par=new URLSearchParams(query),el=k=>$("#f-"+k);
FK.forEach(k=>{const e=el(k);if(e&&par.get(k)){e.value=par.get(k);if(e.tagName=="SELECT"&&e.selectedIndex<0)e.value=""}});
const run=()=>{const f={},u=new URLSearchParams();FK.forEach(k=>{f[k]=el(k)?el(k).value:"";if(f[k])u.set(k,f[k])});const qs=u.toString();
history.replaceState(history.state,"","#palmares/"+scope+(qs?"?"+qs:""));
const q=nz(f.q).trim(),d=tdate;
const l=rows.filter(x=>(!q||nz(x.t.c).includes(q))&&(!f.type||(f.type=="titres"?isWin(x):f.type=="autres"?!isWin(x):isPod(x.t)))&&(!f.tier||(f.tier=="SA"?isSA(x):x.t.t==f.tier))&&(!f.joueur||rowPlayers(x).has(f.joueur))&&(!f.jeu||x.slug==f.jeu)&&(!f.equipe||x.t.tm==f.equipe)&&(!f.du||(d(x)&&d(x)>=f.du))&&(!f.au||(d(x)&&d(x)<=f.au)));
const sg=scope=="tous",line=x=>mRow(x,sg)+(x.t.pl&&!(x.slug=="fortnite"&&sibs(x.slug,x.t).length>1)?`<p class="mu" style="margin:-4px 0 8px 94px;font-size:13px">Joueurs : ${x.t.pl}</p>`:"");
let h="";if(f.tri=="place")h=l.slice().sort((a,b)=>(parseInt(a.t.p)||1e9)-(parseInt(b.t.p)||1e9)||byDate(a,b)).map(line).join("");
else{const yk=x=>d(x).slice(0,4)||"Date inconnue",o=f.tri=="ancien"?l.slice().sort((a,b)=>byDate(b,a)):l;const ys=new Map();o.forEach(x=>{const y=yk(x);ys.has(y)||ys.set(y,[]);ys.get(y).push(x)});h=[...ys].map(([y,a])=>`<h2>${y}</h2>${a.map(line).join("")}`).join("")}
$("#tcount").textContent=l.length+" tournoi"+(l.length>1?"s":"")+" sur "+rows.length+(f.joueur?" · Liquipedia n’indique pas toujours les joueurs : la liste peut être incomplète. Les titres sans joueurs indiqués sont rattachés selon les dates de présence (participation non vérifiée).":"");
$("#tres").innerHTML=h||empty(rows.length?"Aucun tournoi ne correspond à cette recherche.":"Aucun tournoi renseigné.")};
FK.forEach(k=>{const e=el(k);if(e)e[e.tagName=="SELECT"?"onchange":"oninput"]=run});
$("#f-reset").onclick=()=>{FK.forEach(k=>{if(el(k))el(k).value=""});run()};run()}
function ptous(){return `${crumb(`<a href="#palmares">Palmarès</a>`,"Tous les tournois")}<h1>Tous les tournois</h1>${tfilters("tous")}${srcBtn()}`}
function pdet(g){const d=DATA[g[0]]||{},T=d.titles||[],R=d.results||[],A=d.awards||[];const all=tlist(g[0]),ys=new Set(all.map(x=>tdate(x).slice(0,4)).filter(Boolean));
return `${crumb(`<a href="#palmares">Palmarès</a>`,g[1])}<div style="display:flex;align-items:center;gap:22px;flex-wrap:wrap"><span class="lgx">${lg(g[0])}</span><h1 style="margin:0">${g[1]}</h1></div>${g[3]?`<div class="note">Ancien jeu de l’organisation : historique conservé.</div>`:""}<div class="strip"><div><b>${all.length}</b><span>Tournois totaux</span></div><div><b>${T.length}</b><span>Titres</span></div><div><b>${T.concat(R).filter(isPod).length}</b><span>Podiums</span></div><div><b>${ys.size}</b><span>Années</span></div></div>
${tfilters(g[0])}
${A.length?`<h2>Distinctions individuelles</h2>${A.map((a,i)=>resRow(g[0],"awards",i,a,0)).join("")}`:""}
${(d.src||[]).length?`<p class="mu" style="margin-top:22px;font-size:14px">Pages Liquipedia : ${d.src.map(x=>`<a href="${x[1]}" target="_blank" rel="noopener" style="color:var(--p)">${x[0]}</a>`).join(" · ")}</p>`:""}
<p><a class="lqb" href="#jeux/${g[0]}">Page du jeu</a></p>${srcBtn()}`}
const ALLR=()=>{const o=[];Object.entries(DATA).forEach(([slug,d])=>{if(slug=="2xko")return;["titles","results"].forEach(k=>(d[k]||[]).forEach((t,i)=>o.push({slug,kind:k,i,t})))});return o};
const isPod=t=>/^[123](er|e)$/.test(t.p)&&t.t!="Qualifier";
const stats=()=>{const a=ALLR();return{jeux:GAMES.length,joueurs:PLAYERS.length,titres:a.filter(x=>x.kind=="titles").length,pod:a.filter(x=>isPod(x.t)).length}};
const statStrip=()=>{const s=stats();return[["Jeux",s.jeux,"#jeux"],["Joueurs et coachs",s.joueurs,"#joueurs"],["Titres",s.titres,"#palmares/titres"],["Podiums",s.pod,"#palmares/podiums"]].map(x=>`<a href="${x[2]}"><b>${x[1]}</b><span>${x[0]} · d’après Liquipedia</span><span class="go">Voir le détail →</span></a>`).join("")};
// Regroupe les lignes d'un même tournoi (ex. TFT, plusieurs joueurs) ; les lignes doivent être triées par date.
const byEvent=rows=>{const m=new Map();rows.forEach(x=>{const k=x.slug+"|"+x.t.d+"|"+x.t.c;m.has(k)||m.set(k,[]);m.get(k).push(x)});return [...m.values()].map(g=>g.sort((a,b)=>parseInt(a.t.p)-parseInt(b.t.p)))};
const eRow=(g,sg)=>{if(g.length<2)return mRow(g[0],sg);const b=g[0];return resRow(b.slug,b.kind,b.i,{...b.t,pr:"",p:[...new Set(g.map(y=>y.t.p))].join(" · ")},isWin(b),sg)};
// Accueil : derniers résultats, tiers S et A uniquement, jusqu'à aujourd'hui (heure de Paris).
const recent=()=>{const today=new Date().toLocaleDateString("sv-SE",{timeZone:"Europe/Paris"});
const a=byEvent(merge(ALLR().filter(x=>isSA(x)&&tdate(x)&&x.t.d<=today)).sort(byDate)).slice(0,6);return a.length?a.map(g=>eRow(g,1)).join(""):empty("Aucun résultat renseigné.")};
// Ordre de priorité des pages jeux et joueurs : titres avant les autres résultats, puis tier S et A, B, C, D, et le reste.
// À priorité égale, la liste garde son ordre (du plus récent au plus ancien).
const tprio=t=>/^[SA]-Tier$/.test(t||"")?0:({"B-Tier":1,"C-Tier":2,"D-Tier":3}[t]??4);
const prio=(win,t)=>(win?0:10)+tprio(t);
// Page d'un jeu : 10 tournois ; « Afficher plus » ouvre la liste complète.
function gpreview(rows,href){const all=byEvent(rows).sort((a,b)=>prio(isWin(a[0]),a[0].t.t)-prio(isWin(b[0]),b[0].t.t)),top=all.slice(0,TSHOW),w=top.filter(g=>isWin(g[0])),o=top.filter(g=>!isWin(g[0]));
return (w.length?tsub("Titres remportés")+w.map(g=>eRow(g)).join(""):"")+(o.length?tsub("Autres résultats")+o.map(g=>eRow(g)).join(""):"")+
(all.length>top.length?tmore(href,"Afficher plus de résultats").replace(">Afficher plus<",">Afficher plus de résultats<"):"")}
// Page Palmarès : aperçu filtré ; la liste complète s'ouvre avec « Afficher plus » ou « Afficher tous les tournois ».
window.rq=()=>{const g=$("#qg").value,y=$("#qy").value,k=$("#qr").value;history.replaceState({...history.state,q:[g,y,k]},"");
const scope=g?GAMES.find(x=>x[1]==g)[0]:"tous";$("#qall").href="#palmares/"+scope;
const rows=tall(scope).filter(x=>(!y||tdate(x).slice(0,4)==y)&&(!k||(k=="t"?isWin(x):isPod(x.t))));
const link=type=>{const u=new URLSearchParams({type:k=="p"?"podiums":type});if(y){u.set("du",y+"-01-01");u.set("au",y+"-12-31")}return "#palmares/"+scope+"?"+u};
$("#qlist").innerHTML=tpreview(rows,link,1,t=>`<h2>${t}</h2>`)||empty("Aucun résultat pour ces filtres.")};
