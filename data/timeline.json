// Chronologie du club : frise (À propos), page complète (#chronologie) et un article par événement (#chronologie/<id>).
const tlh=()=>{TLE.sort((a,b)=>a[0].localeCompare(b[0]));const ys=[...new Set(TLE.map(e=>e[0].slice(0,4)))];return gal(`<div class="tl2">${ys.map(y=>`<div class="yr"><div class="yh"><span>${y}</span><i></i></div>${TLE.filter(e=>e[0].slice(0,4)==y).map(e=>`<a class="ev ${/^Titre/.test(e[1])?"t":""}" href="#chronologie/${evId(e)}"><time>${new Date(e[0]).toLocaleDateString("fr-FR",{day:"numeric",month:"short"})}</time><h3>${e[1]}</h3><p>${e[2]}</p></a>`).join("")}</div>`).join("")}</div>`)+`<p class="tl-more"><a class="dbtn" href="#chronologie">Plus de chronologie</a></p>`};
// L'identifiant vient de la date et du titre : rien à ajouter dans timeline.json.
// Une entrée peut avoir un 4e élément facultatif : {"text":["paragraphe",…],"img":"images/…","tags":["arrivee",…]}.
const evId=e=>e[0]+"-"+nz(e[1]).replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"");
const CATS=[["arrivee","Arrivées"],["depart","Départs"],["nouveau","Nouveautés"],["titre","Titres"],["resultat","Résultats"],["sponsor","Sponsors"],["club","Vie du club"]];
const CGAMES=[["valorant",/valorant|\bvct\b|\bvcl\b|game changers|\bsbg\b/],["rocket-league",/rocket league|\brlcs\b|coupe de france slash/],["call-of-duty",/call of duty|\bcdl\b|paris gentle mates|kickoff classic/],["fortnite",/fortnite/],["teamfight-tactics",/teamfight|\btft\b/],["fighting-games",/fighting games|2xko|battle coliseum/],["age-of-empires-iv",/age of empires/],["league-of-legends",/league of legends|\blfl\b/],["counter-strike",/counter-strike/]];
// Classement automatique d'après le titre (et le résumé pour la chronologie) ; « tags » dans les données le remplace.
function ccats(title,desc){const t=nz(title),all=t+" "+nz(desc),c=[];
if(/^titre|\bchampions?\b/.test(t)&&!/vice-champion/.test(t))c.push("titre");else if(/finale|vice-champion|\b[23]e\b/.test(t))c.push("resultat");
if(/partenaire|partenariat|sponsor/.test(t))c.push("sponsor");
if(/arrivee|entree dans|rejoint|recrue|bienvenue|acquisition/.test(all))c.push("arrivee");
if(/\bfin\b|\bdepart|quitte|dissou|au revoir/.test(all))c.push("depart");
if(/nouveau|nouvelle|lancement|naissance|^section|devient/.test(t)||/creation|nouveau roster/.test(nz(desc)))c.push("nouveau");
return c.length?c:["club"]}
const isoD=d=>/^\d{4}-\d\d-\d\d/.test(d||"")?d.slice(0,10):"";
function citems(){const item=(o,body)=>({...o,cats:o.tags&&o.tags.length?o.tags:ccats(o.title,o.type=="event"?o.desc:""),games:CGAMES.filter(g=>g[1].test(nz(o.title+" "+body))).map(g=>g[0]),hay:nz(o.title+" "+body)});
return TLE.map(e=>{const x=e[3]||{};return item({type:"event",date:isoD(e[0]),title:e[1],desc:e[2]||"",img:x.img,tags:x.tags,href:"#chronologie/"+evId(e)},(e[2]||"")+" "+(x.text||[]).join(" "))}).concat(NEWS.map(n=>item({type:"news",date:isoD(n.date),title:n.title,desc:n.text?n.text[0]:"",img:n.img,tags:n.tags,href:n.text?"#actu/"+n.id:n.url||"",ext:!n.text},(n.text||[]).join(" "))))}
const clabel=c=>(CATS.find(x=>x[0]==c)||[c,c])[1];
const cchips=cats=>cats.map(c=>`<span class="chip ${c=="depart"?"f":""}">${esc(clabel(c))}</span>`).join("");
const ccard=x=>{const tag=x.href?"a":"div",short=x.desc.length>190?x.desc.slice(0,190).replace(/\s+\S*$/,"")+"…":x.desc;
return `<${tag} class="ev cev ${x.cats.includes("titre")?"t":""}"${x.href?` href="${x.href}"${x.ext?' target="_blank" rel="noopener"':""}`:""}><div><time>${x.date?fdate(x.date):"Date non renseignée"}</time><h3>${esc(x.title)}</h3><p>${esc(short)}</p>${cchips(x.cats)}</div>${x.img?`<img src="${x.img}" alt="" loading="lazy">`:""}</${tag}>`};
const CK=["q","cat","jeu","an","type","tri"];
function chrono(){const all=citems(),years=[...new Set(all.map(x=>x.date.slice(0,4)).filter(Boolean))].sort().reverse();
const sel=(id,label,first,opts)=>`<select id="c-${id}" aria-label="${label}"><option value="">${first}</option>${opts.map(o=>`<option value="${o[0]}">${o[1]}</option>`).join("")}</select>`;
return `${crumb(`<a href="#apropos">À propos</a>`,"Chronologie")}<h1>Chronologie</h1><p>Toute l’histoire et toutes les actualités de Gentle Mates, anciennes et récentes.</p>
<div class="bar"><input id="c-q" type="search" placeholder="Rechercher une actualité" aria-label="Rechercher une actualité" autocomplete="off">
${sel("jeu","Jeu","Tous les jeux",GAMES.filter(g=>all.some(x=>x.games.includes(g[0]))).map(g=>[g[0],g[1]]))}
${sel("an","Année","Toutes les années",years.map(y=>[y,y]))}
${sel("type","Contenu","Chronologie et articles",[["event","Dates clés seulement"],["news","Articles seulement"]])}
${sel("tri","Tri","Plus récentes d’abord",[["ancien","Plus anciennes d’abord"],["titre","Titre de A à Z"]])}</div>
<input type="hidden" id="c-cat"><div class="ccats" role="group" aria-label="Catégorie">${[["","Tout"]].concat(CATS.filter(c=>all.some(x=>x.cats.includes(c[0])))).map(c=>`<button type="button" data-c="${c[0]}">${c[1]}</button>`).join("")}</div>
<p class="mu" id="c-count" aria-live="polite"></p><div id="c-res"></div>`}
function chinit(query){const all=citems(),par=new URLSearchParams(query),el=k=>$("#c-"+k),btn=[...document.querySelectorAll(".ccats button")];
CK.forEach(k=>{const e=el(k);e.value=par.get(k)||"";if(e.tagName=="SELECT"&&e.selectedIndex<0)e.value=""});
const run=()=>{const f={},u=new URLSearchParams();CK.forEach(k=>{f[k]=el(k).value;if(f[k])u.set(k,f[k])});const qs=u.toString();
history.replaceState(history.state,"","#chronologie"+(qs?"?"+qs:""));
btn.forEach(b=>b.setAttribute("aria-pressed",b.dataset.c==f.cat));
const words=nz(f.q).split(/\s+/).filter(Boolean);
const l=all.filter(x=>words.every(w=>x.hay.includes(w))&&(!f.cat||x.cats.includes(f.cat))&&(!f.jeu||x.games.includes(f.jeu))&&(!f.an||x.date.slice(0,4)==f.an)&&(!f.type||x.type==f.type));
l.sort(f.tri=="titre"?(a,b)=>a.title.localeCompare(b.title,"fr",{sensitivity:"base"}):f.tri=="ancien"?(a,b)=>a.date.localeCompare(b.date):(a,b)=>b.date.localeCompare(a.date));
let h="";if(f.tri=="titre")h=l.map(ccard).join("");else{let y=null;l.forEach(x=>{const n=x.date.slice(0,4)||"Date inconnue";if(n!==y){y=n;h+=`<h2>${y}</h2>`}h+=ccard(x)})}
$("#c-count").textContent=l.length+" résultat"+(l.length>1?"s":"")+" sur "+all.length;
$("#c-res").innerHTML=h||empty("Aucune actualité ne correspond. Modifie la recherche ou les filtres.")};
["jeu","an","type","tri"].forEach(k=>el(k).onchange=run);el("q").oninput=run;
btn.forEach(b=>b.onclick=()=>{el("cat").value=b.dataset.c;run()});run()}
function evPage(id){const l=TLE.slice().sort((a,b)=>a[0].localeCompare(b[0])),i=l.findIndex(e=>evId(e)==id);if(i<0)return null;
const e=l[i],x=e[3]||{},it=citems().find(c=>c.href=="#chronologie/"+id),link=(n,label)=>l[n]?`<a class="lqb" href="#chronologie/${evId(l[n])}">${label} : ${esc(l[n][1])}</a>`:"";
return `${crumb(`<a href="#apropos">À propos</a>`,`<a href="#chronologie">Chronologie</a>`,esc(e[1]))}<article class="evart"><h1>${esc(e[1])}</h1><p class="ar-d">${isoD(e[0])?fdate(e[0]):"Date non renseignée"}</p><p>${cchips(it.cats)}</p>
${x.img?`<img src="${x.img}" alt="">`:""}${(x.text&&x.text.length?x.text:[e[2]||""]).map(p=>`<p class="ar-p">${esc(p)}</p>`).join("")}
${it.games.length?`<p>${it.games.map(g=>`<a class="lqb" style="margin-right:8px" href="#jeux/${g}">Page ${GN(g)}</a>`).join("")}</p>`:""}
<div class="evnav">${link(i-1,"Précédent")}${link(i+1,"Suivant")}</div><p><a class="lqb" href="#chronologie">Toute la chronologie</a></p></article>`}
