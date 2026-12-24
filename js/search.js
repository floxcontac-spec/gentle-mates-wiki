// Recherche globale.
const SEARCH=()=>{const o=[];
PLAYERS.forEach(p=>o.push({ty:"Joueur",l:p.pseudo,s:(p.type=="coach"?(p.role||"Coach")+" · ":"")+p.games.join(", ")+(p.real?" · "+p.real:""),k:p.pseudo+" "+(p.real||"")+" "+p.games.join(" "),h:"#joueur/"+p.id,bt:p.type=="coach"?(p.role||"Coach").toUpperCase():"JOUEUR",bc:p.type=="coach"?"tc":p.status=="Ancien"?"tg":"tp",b:""}));
GAMES.forEach(g=>o.push({ty:"Jeu",l:g[1],s:g[3]?"Ancien jeu":"",k:g[1],h:"#jeux/"+g[0],b:""}));
o.push({ty:"Jeu",l:"2XKO",s:"Fighting Games",k:"2XKO fighting games jeux de combat",h:"#jeux/fighting-games/2xko",b:""});
Object.entries(DATA).forEach(([slug,d])=>{if(slug=="2xko")return;["titles","results","awards"].forEach(k=>(d[k]||[]).forEach((t,i)=>{const aw=k=="awards";o.push({ty:"Tournoi",l:t.c+" ("+yr(t.d)+")",s:GN(slug)+" · "+(aw?"Distinction":t.p),k:t.c+" "+GN(slug)+" "+(aw?t.a:""),a:"openR('"+slug+"','"+k+"',"+i+")",b:""})}))});
SP_NOW.concat(SP_OLD).forEach(x=>o.push({ty:"Sponsor",l:x[1],s:x[2],k:x[1]+" "+x[2],h:"#sponsors/"+x[0],b:SP_OLD.includes(x)?"Ancien":""}));
Object.entries(DIR).forEach(([k,x])=>o.push({ty:"Dirigeant",l:x.pseudo,s:x.real,k:x.pseudo+" "+x.real,a:"openD('"+k+"')",b:""}));
const PK={accueil:"accueil news actualités vidéos matchs résultats",jeux:"jeux rosters valorant rocket league call of duty counter-strike fortnite",joueurs:"joueurs coachs staff anciens joueurs effectif",palmares:"palmarès titres podiums résultats trophées",calendrier:"calendrier matchs à venir planning",sponsors:"sponsors partenaires anciens sponsors",apropos:"à propos histoire club fondation équipe dirigeants chronologie",sources:"sources liquipedia références",mentions:"mentions légales éditeur hébergeur droits",media:"média médias photos images galerie artworks",don:"faire un don soutenir financer",confidentialite:"confidentialité données personnelles cookies rgpd vie privée"};
NAV.concat([["sources","Sources"],["mentions","Mentions légales"],["media","Média"],["don","Faire un don"],["confidentialite","Confidentialité"]]).forEach(n=>o.push({ty:"Page",l:n[1],s:"Page du site",k:n[1]+" "+(PK[n[0]]||""),h:"#"+n[0],b:""}));
o.push({ty:"Page",l:"Titres",s:"Palmarès",k:"titres victoires premières places palmarès",h:"#palmares/titres",b:""},{ty:"Page",l:"Podiums",s:"Palmarès",k:"podiums top 3 palmarès",h:"#palmares/podiums",b:""});
GAMES.forEach(g=>{const d=DATA[g[0]];if(d&&((d.titles||[]).length||(d.results||[]).length))o.push({ty:"Page",l:"Palmarès "+g[1],s:"Palmarès",k:"palmarès titres résultats "+g[1],h:"#palmares/"+g[0],b:""})});
NEWS.forEach(n=>{if(n.id&&n.text)o.push({ty:"Actualité",l:n.title,s:n.date||"",k:n.title+" "+n.text.join(" "),h:"#actu/"+n.id,b:""})});
(TLE||[]).forEach(e=>o.push({ty:"Histoire",l:e[1],s:String(e[0]).slice(0,4)+" · Chronologie",k:e[1]+" "+(e[2]||"")+" "+e[0],h:"#chronologie/"+evId(e),b:""}));
o.forEach(x=>x.n=nz(x.k+" "+x.l));return o};
const esc=x=>String(x).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const TYO=["Joueur","Jeu","Tournoi","Sponsor","Dirigeant","Page","Actualité","Histoire"];var SIDX=null;
function gsearch(raw){const v=nz(raw).trim();if(!v)return null;SIDX=SIDX||SEARCH();
const sc=x=>{const l=nz(x.l);return l==v?0:l.startsWith(v)?1:x.n.split(/\s+/).some(w=>w.startsWith(v))?2:x.n.includes(v)?3:9};
const m=SIDX.map(x=>[sc(x),x]).filter(a=>a[0]<9);return TYO.map(t=>{const l=m.filter(a=>a[1].ty==t).sort((a,b)=>a[0]-b[0]||a[1].l.localeCompare(b[1].l)).filter((x,i,r)=>r.findIndex(y=>y[1].l==x[1].l&&y[1].s==x[1].s)==i);return[t,l.slice(0,t=="Joueur"?12:t=="Tournoi"?8:6).map(a=>a[1]),l.length?l[0][0]:9]}).filter(g=>g[1].length).sort((a,b)=>a[2]-b[2]||TYO.indexOf(a[0])-TYO.indexOf(b[0]))}
function srender(raw){const G=gsearch(raw),r=$("#res");if(G===null){r.style.display="none";return}
r.innerHTML=G.length?G.map(g=>`<div class="rg">${g[0]}${g[1].length?"":""}</div>`+g[1].map(x=>`<a class="ri" ${x.h?`href="${x.h}"`:`href="#" onclick="${x.a};return false"`}><span class="rt ${x.bc||"t"+TYO.indexOf(x.ty)}">${x.bt||x.ty}</span><span class="rl2"><b>${x.l}</b>${x.s?`<small>${x.s}</small>`:""}</span>${x.b?`<em>${x.b}</em>`:""}</a>`).join("")).join(""):`<div class="rn0">Aucun résultat pour « ${esc(raw.trim())} ». Essaie un pseudo, un nom, un jeu ou un tournoi.</div>`;r.style.display="block"}
$("#q").oninput=e=>srender(e.target.value);
$("#q").addEventListener("keydown",e=>{if(e.key=="Escape"){$("#q").value="";$("#res").style.display="none";$("#q").blur()}else if(e.key=="Enter"){const a=document.querySelector("#res a.ri");if(a)a.click()}});
document.addEventListener("click",e=>{if(e.target.closest(".res a")){$("#res").style.display="none";$("#q").value=""}else if(!e.target.closest(".search"))$("#res").style.display="none"});

// Champs et filtres des pages, au même style que la recherche globale.
// Les <select> d'origine restent dans la page (cachés) : le code des filtres continue de les lire.
const UIMAG=`<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/></svg>`;
function uiField(i){if(i.parentNode.classList.contains("fld"))return;const w=document.createElement("div");w.className="fld";i.before(w);w.innerHTML=UIMAG;w.append(i)}
function uiClose(keep){document.querySelectorAll(".dd.open").forEach(w=>{if(w===keep)return;w.classList.remove("open");w.querySelector(".ddl").hidden=true;w.querySelector(".ddb").setAttribute("aria-expanded",false)})}
function uiSelect(s){if(s.closest(".dd"))return;const label=s.getAttribute("aria-label")||"Filtre",native=Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,"value");
const w=document.createElement("div");w.className="dd";s.before(w);
w.innerHTML=`<button type="button" class="ddb" aria-haspopup="listbox" aria-expanded="false"></button><div class="ddl" hidden><div class="rg">${esc(label)}</div><div role="listbox" aria-label="${esc(label)}">${[...s.options].map((o,i)=>`<button type="button" role="option" class="ri" data-i="${i}">${esc(o.text)}</button>`).join("")}</div></div>`;
w.append(s);s.hidden=true;const b=w.querySelector(".ddb"),l=w.querySelector(".ddl"),opts=[...l.querySelectorAll(".ri")];
const sync=()=>{const t=(s.options[s.selectedIndex]||{}).text||label;b.textContent=t;b.setAttribute("aria-label",label+" : "+t);opts.forEach((o,i)=>o.setAttribute("aria-selected",i==s.selectedIndex))};
// Quand le code change la valeur (Réinitialiser, adresse de la page), le bouton suit.
Object.defineProperty(s,"value",{configurable:true,get(){return native.get.call(this)},set(v){native.set.call(this,v);sync()}});
const open=()=>{uiClose(w);w.classList.add("open");l.hidden=false;b.setAttribute("aria-expanded",true);l.classList.remove("end");if(l.getBoundingClientRect().right>innerWidth-8)l.classList.add("end");(opts[s.selectedIndex]||opts[0]).focus()};
const close=()=>{uiClose();b.focus()};
b.onclick=()=>l.hidden?open():close();
opts.forEach(o=>o.onclick=()=>{s.value=s.options[+o.dataset.i].value;close();s.dispatchEvent(new Event("input"));s.dispatchEvent(new Event("change"))});
w.addEventListener("keydown",e=>{if(e.key=="Escape"){if(!l.hidden)e.stopPropagation();close()}else if(e.key=="Tab")uiClose();else if(e.key=="ArrowDown"||e.key=="ArrowUp"){e.preventDefault();if(l.hidden)return open();const i=opts.indexOf(document.activeElement);opts[(i+(e.key=="ArrowDown"?1:-1)+opts.length)%opts.length].focus()}});
sync()}
function uiEnhance(){document.querySelectorAll("#app .bar select").forEach(uiSelect);document.querySelectorAll('#app .bar input:not([type=date]):not([type=hidden]),#app .sbar input').forEach(uiField);document.querySelectorAll("#app .bar").forEach(uiFilters)}
// Filtres repliés derrière un bouton ; la recherche (et les liens) restent visibles.
const UIFILTER=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h9M18 6h3M3 12h3M12 12h9M3 18h11M20 18h1"/><circle cx="15" cy="6" r="2.6"/><circle cx="9" cy="12" r="2.6"/><circle cx="17" cy="18" r="2.6"/></svg>`;
function uiFilters(bar){if(bar.querySelector(".fbtn"))return;
const items=[...bar.children].filter(e=>e.matches(".dd,.fdl,#f-reset")),chips=bar.parentNode.querySelector(".ccats");if(!items.length&&!chips)return;
const b=document.createElement("button"),panel=document.createElement("div");
b.type="button";b.className="fbtn";b.title="Filtres";b.setAttribute("aria-expanded",false);b.innerHTML=UIFILTER+`<b hidden></b>`;
panel.className="fpanel";panel.hidden=true;panel.append(...items);if(chips)panel.append(chips);
const search=bar.querySelector(".fld");search?search.after(b):bar.prepend(b);bar.append(panel);
// Pastille : nombre de filtres actifs (le tri n'est pas un filtre).
const count=()=>{const n=[...panel.querySelectorAll("select")].filter(s=>!/(^po|tri)$/.test(s.id)&&s.selectedIndex>0).length+[...panel.querySelectorAll("input[type=date]")].filter(i=>i.value).length+($("#c-cat")&&$("#c-cat").value?1:0);
const t=b.querySelector("b");t.textContent=n;t.hidden=!n;b.setAttribute("aria-label",n?"Filtres ("+n+" actif"+(n>1?"s":"")+")":"Filtres")};
const show=v=>{panel.hidden=!v;b.setAttribute("aria-expanded",v);if(!v)uiClose()};
b.onclick=()=>show(panel.hidden);
bar.addEventListener("keydown",e=>{if(e.key=="Escape"&&!panel.hidden){show(false);b.focus()}});
["click","change","input"].forEach(ev=>bar.addEventListener(ev,()=>setTimeout(count,0),true));count()}
document.addEventListener("click",e=>uiClose(e.target.closest(".dd")));
