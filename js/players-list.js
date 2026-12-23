// Liste des joueurs et filtres.
const nz=x=>String(x||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const sqb=p=>`<button class="sq ${p.status=="Ancien"?"fo":""} ${p.status=="Inactif"?"in":""}" onclick="openP('${p.id}')" aria-label="Fiche de ${p.pseudo}"><span class="ph ${p.photo?"hasp":""}">${p.photo?`<img src="${p.photo}" alt="${p.pseudo}">`:`<b>${ini(p.pseudo)}</b>`}</span><span class="nm">${p.pseudo}</span><span class="rl">${(p.role||"Joueur").toUpperCase()} : ${p.games.join(" / ").toUpperCase()}${p.status=="Inactif"?" · INACTIF":""}</span></button>`;
var SHOWOLD=false;window.togOld=()=>{SHOWOLD=!SHOWOLD;fp()};
const gleave=(p,slug)=>{const y=memOf(p,slug).filter(h=>h[2]=="Joueur"||/coach/i.test(h[2])).map(h=>h[5]).filter(x=>/^\d{4}/.test(x)).map(x=>x.slice(0,4)).sort().pop();return y||"Année inconnue"};
const gyears=(fo,slug)=>{const ys=[...new Set(fo.map(p=>gleave(p,slug)))].sort((a,b)=>a=="Année inconnue"?1:b=="Année inconnue"?-1:b.localeCompare(a));return ys.map(y=>{const l=fo.filter(p=>gleave(p,slug)==y);return `<div class="gy">${y}<span>${l.length}</span></div><div class="pf">${l.map(p=>pt(p,slug,1)).join("")}</div>`}).join("")};
window.togGOld=b=>{const e=document.getElementById("gold"),op=e.hidden;e.hidden=!op;b.textContent=op?"Masquer les anciens joueurs":"Afficher les anciens joueurs";b.setAttribute("aria-expanded",op)};
const lyear=p=>{const y=p.hist.filter(h=>h[2]=="Joueur"||/coach/i.test(h[2])).map(h=>h[5]).filter(x=>/^\d{4}/.test(x)).map(x=>x.slice(0,4)).sort().pop();return y||"Année inconnue"};
function fp(){const q=nz($("#pq").value).trim(),g=$("#pg").value,s=$("#ps").value,o=$("#po").value;
let r=PLAYERS.filter(p=>(!q||nz([p.pseudo,p.real].concat((p.real||"").split(/\s+/)).join(" ")).includes(q))&&(!g||(g=="Fighting Games"?p.games.some(x=>FIGHT.includes(x)):p.games.includes(g))));
const so=(a,b)=>o=="d"?(jd(a)?0:1)-(jd(b)?0:1)||String(jd(a)).localeCompare(String(jd(b)))||a.pseudo.localeCompare(b.pseudo):a.pseudo.localeCompare(b.pseudo,"fr",{sensitivity:"base"});
const cur=r.filter(p=>p.status!="Ancien").sort(so),old=r.filter(p=>p.status=="Ancien").sort(so),full=!q&&!g&&!s,srch=!!q||s=="Ancien",show=srch||SHOWOLD;let h="";
if(s!="Ancien"&&(cur.length||full))h+=`<div class="gp a">Joueurs actuels<span>${cur.length}</span></div>${cur.length?`<div class="pf">${cur.map(p=>pt(p,"")).join("")}</div>`:empty("Aucun joueur actuel.")}`;
if(s!="Actuel"&&(old.length||full||s=="Ancien")){
if(!srch)h+=`<div style="margin:44px 0 0"><button class="dbtn g" onclick="togOld()" aria-expanded="${SHOWOLD}">${SHOWOLD?"Masquer les anciens joueurs":"Afficher les anciens joueurs"}</button><span class="mu" style="margin-left:14px">${old.length} ancien${old.length>1?"s":""} joueur${old.length>1?"s":""} ou coach${old.length>1?"s":""}</span></div>`;
if(show){const ys=[...new Set(old.map(lyear))].sort((a,b)=>a=="Année inconnue"?1:b=="Année inconnue"?-1:b.localeCompare(a));
h+=`<div class="gp f">Anciens joueurs<span>${old.length}</span></div>${old.length?ys.map(y=>{const l=old.filter(p=>lyear(p)==y);return `<div class="gy">${y}<span>${l.length}</span></div><div class="pf">${l.map(p=>pt(p,"")).join("")}</div>`}).join(""):empty("Aucun ancien joueur ne correspond.")}`}}
$("#pl").innerHTML=h||empty("Aucun joueur ne correspond à cette recherche.")}
