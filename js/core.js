// Utilitaires de rendu et de formatage.
window.togS=b=>{const body=b.parentNode.querySelector(".scb"),op=body.hidden;body.hidden=!op;b.setAttribute("aria-expanded",op);b.querySelector(".ico").textContent=op?"▾":"▸"};
window.sqf=()=>{const q=nz($("#sq").value).trim();let tot=0;document.querySelectorAll(".sc").forEach(sc=>{const body=sc.querySelector(".scb"),btn=sc.querySelector(".sch");let n=0;sc.querySelectorAll("tr[data-t]").forEach(tr=>{const ok=!q||tr.dataset.t.includes(q);tr.style.display=ok?"":"none";if(ok)n++});if(q){sc.style.display=n?"":"none";body.hidden=!n;btn.querySelector(".ico").textContent=n?"▾":"▸";btn.querySelector("em").textContent=n+"/"+sc.dataset.n}else{sc.style.display="";const op=+sc.dataset.n<=14;body.hidden=!op;btn.querySelector(".ico").textContent=op?"▾":"▸";btn.querySelector("em").textContent=sc.dataset.n}tot+=n});$("#sinfo").textContent=q?(tot?tot+" référence"+(tot>1?"s":"")+" trouvée"+(tot>1?"s":"")+" (catégories dépliées automatiquement)":"Aucune référence ne correspond à cette recherche."):""};
window.openD=id=>{const x=DIR[id],d=$("#dlg");d.className="th-p";d.innerHTML=`<div class="npop dpop"><button class="x" onclick="$('#dlg').close()" aria-label="Fermer">×</button><div class="npl"><span class="ph"><b>${x.pseudo[0]}</b><img src="images/people/${id}.jpg" alt="${x.real}" onerror="this.remove()"></span></div><div class="npr"><div class="pct"><div><h3 class="pn">${x.pseudo}</h3><div class="rn">${x.real}</div></div><div class="pnum">${x.num}</div></div><div class="fn">${x.fn}</div><p>${x.bio}</p><p><b>Rôle :</b> ${x.role}</p><p class="mu" style="font-size:13px">Sources : ${x.refs.map(n=>`<a href="${SRC[n][1]}" target="_blank" rel="noopener" style="color:var(--p)">[${n}]</a>`).join(" ")} · <a href="#sources" onclick="$('#dlg').close()" style="color:var(--p)">toutes les sources</a></p></div></div>`;d.showModal()};
const rf=a=>a.map(n=>`<sup><a href="${SRC[n][1]}" target="_blank" rel="noopener" title="${SRC[n][0]}">[${n}]</a></sup>`).join("");
const spRow=x=>`<div class="sp" id="sp-${x[0]}"><span class="lgb ${SLOGO[x[0]]?"sli sl-"+x[0]:""}" role="img" aria-label="Logo ${x[1]}">${SLOGO[x[0]]?"":x[1][0]}</span><div><h3>${x[1]}</h3><span class="dm">${x[2]}</span> <span class="dm" style="border-color:var(--mu);color:var(--mu)">${x[3]}</span><p>${x[4]}</p>${x[5]?`<a class="lqb" href="${x[5]}" target="_blank" rel="noopener">Visiter le site</a>`:""}</div></div>`;
const srcBtn=()=>`<div style="margin-top:48px"><a class="lqb" href="#sources">Consulter les sources</a></div>`;
const SECT=["Présentation","Roster actuel","Anciens joueurs","Staff et coachs","Historique des rosters","Tournois","Résultats","Palmarès"];
const $=s=>document.querySelector(s),app=$("#app");
const lg=s=>GLOGO[s]?`<span class="lg lgi lgi-${s} ${GINV.includes(s)?"inv":GINV2.includes(s)?"inv2":""}" role="img" aria-label="Logo"></span>`:`<span class="lg miss"></span>`;
const lgs=s=>`<span class="lgs">${lg(s)}</span>`;
const row=(h,slug,t,p,st,pk)=>`<a class="row" href="${h}">${lg(slug)}<div><h3 class="${t.length>16?"lh":""}">${t}</h3>${p?`<p>${p}</p>`:""}</div>${st?`<span class="st ${pk?"p":""}">${st}</span>`:""}</a>`;
const crumb=()=>""; // fil d'Ariane (Accueil / …) retiré de toutes les pages
const empty=t=>`<div class="empty">${t}</div>`;
const src=c=>`<div class="note">Source : ${c}. Informations non encore renseignées — <a href="#sources" style="text-decoration:underline">page Sources</a>.</div>`;
const ini=n=>(n||"?")[0].toUpperCase();
const portrait=p=>`<button class="pt ${p.type=="coach"?"co":""} ${p.status=="Inactif"?"in":""}" onclick="openP('${p.id}')" aria-label="Fiche de ${p.pseudo}"><span class="ph"><b>${ini(p.pseudo)}</b></span><span class="nm">${p.pseudo}</span><span class="rl">${p.type=="coach"?(p.role||"Coach"):p.status=="Inactif"?"Inactif":"Joueur"}</span></button>`;
const sec=(t,b)=>`<h2>${t}</h2>${b}`;
const jd=p=>/^\d{4}-\d\d-\d\d/.test(p.join||"")?p.join.slice(0,10):null;
const fdate=d=>new Date(d).toLocaleDateString("fr-FR",{day:"numeric",month:"long",year:"numeric"});
const dur=iso=>{const a=new Date(iso),n=new Date();let m=(n.getFullYear()-a.getFullYear())*12+n.getMonth()-a.getMonth();if(n.getDate()<a.getDate())m--;if(isNaN(m)||m<0)return null;const y=Math.floor(m/12),r=m%12;return(y?y+" an"+(y>1?"s":""):"")+(y&&r?" ":"")+(r||!y?r+" mois":"")};
const GN=slug=>(GAMES.find(g=>g[0]==slug)||[0,slug])[1];
const fx=d=>/^\d{4}-\d\d-\d\d$/.test(d||"")?fdate(d):(d?"date incomplète ("+d+")":"Non renseignée");
const yr=d=>d?d.slice(0,4):"—";
const memOf=(p,slug)=>p.hist.filter(h=>h[0]==GN(slug)||(slug=="2xko"&&h[0]=="Fighting Games"));
const cur=(p,slug)=>{const m=memOf(p,slug);return m.filter(h=>h[6]=="current").pop()||m[m.length-1]||[]};
const per=(p,slug)=>{const m=memOf(p,slug);const a=m.map(h=>h[4]).filter(x=>/^\d{4}/.test(x)).sort()[0],b=m.map(h=>h[5]).filter(x=>/^\d{4}/.test(x)).sort().pop();return(a?a.slice(0,4):"?")+(b&&b.slice(0,4)!=(a||"").slice(0,4)?"–"+b.slice(0,4):"")};
// Fortnite : un tournoi joué par plusieurs équipes s'affiche une seule fois (affichage seulement, données inchangées).
const sibs=(slug,t)=>["titles","results"].flatMap(k=>((DATA[slug]||{})[k]||[]).map((t,i)=>({slug,kind:k,i,t}))).filter(x=>x.t.d===t.d&&(x.t.c===t.c||(t.u&&x.t.u===t.u))).sort((a,b)=>parseInt(a.t.p)-parseInt(b.t.p));
const merge=a=>a.filter(x=>x.slug!="fortnite"||sibs(x.slug,x.t)[0].t===x.t);
const mRow=(x,sg)=>{const s=x.slug=="fortnite"?sibs(x.slug,x.t):[];if(s.length<2)return resRow(x.slug,x.kind,x.i,x.t,isWin(x),sg);const b=s[0];return resRow(b.slug,b.kind,b.i,{...b.t,pr:"",p:[...new Set(s.map(y=>y.t.p))].join(" · ")},isWin(b),sg)};
const resRow=(slug,kind,i,t,win,sg)=>{const aw=kind=="awards";return `<button class="tt ${win?"win":""}" onclick="openR('${slug}','${kind}',${i})"><span class="y">${yr(t.d)}</span><div><h3>${aw?t.a:t.c}</h3><p>${sg?lgs(slug)+GN(slug)+" · ":""}${aw?t.c+" · "+t.pl:[t.t,t.tm,t.pr].filter(Boolean).join(" · ")}</p></div><span class="pl">${aw?"Distinction":t.p}</span></button>`};

// Logo d'une équipe (data/equipes.json : "Nom de l'équipe": "fichier.png" dans images/teams/).
const cleEq=n=>String(n).replace(/\s*\(.*?\)\s*$/,"").trim().toLowerCase();
const logoEq=n=>{const k=Object.keys(EQUIPES).find(x=>cleEq(x)==cleEq(n));return k&&EQUIPES[k]?`<img class="eqlg" src="images/teams/${encodeURIComponent(EQUIPES[k])}" alt="" onerror="this.remove()">`:""};
