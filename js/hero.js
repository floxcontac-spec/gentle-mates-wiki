// Une de l'accueil : champions (titre S ou A récent), sinon un tableau différent chaque jour.
// Réglages dans data/site.json > hero ; photos préparées par scripts/hero_images.py.
// Aperçus : ?une=rocket-league (un tableau précis), ?date=2026-12-20 (simuler un jour).
const heroScene=(()=>{
const jour=()=>new URLSearchParams(location.search).get("date")||new Date().toLocaleDateString("sv-SE",{timeZone:"Europe/Paris"});
const num=d=>Math.floor(Date.parse(d)/864e5);
const ok=id=>P[id]&&HIMG[id];
const actifs=()=>new Set(Object.values(DATA).flatMap(d=>d.players||[]));
const equipe=(id,nom)=>(P[id].hist||[]).some(h=>h[1]==nom&&h[6]=="current");
const roster=(slug,tm)=>((DATA[slug]||{}).players||[]).filter(id=>ok(id)&&(!tm||equipe(id,tm)));
// Fortnite : deux groupes de 3 ; les nouveaux complètent les groupes incomplets.
const groupes=()=>{const r=roster("fortnite"),g=HERO.groupes.map(x=>x.filter(id=>r.includes(id)));
r.filter(id=>!g.flat().includes(id)).forEach(id=>{const l=g.find(x=>x.length<3);l?l.push(id):g.push([id])});return g.filter(x=>x.length)};
// Place les joueurs : positions dessinées pour ce tableau si l'effectif n'a pas changé, sinon modèle selon le nombre.
function placer(ids,sc,cle){
if(sc&&sc.slots&&sc.ids.length==ids.length&&sc.ids.every(i=>ids.includes(i)))return sc.ids.map((id,i)=>[id,sc.slots[i]]);
const m=(HERO.modeles[Math.min(ids.length,5)]||[]).slice(),cap=HERO.ids[cle];
const ordre=ids.slice(0,m.length).sort((a,b)=>(b==cap)-(a==cap));
const places=m.sort((a,b)=>b[3]-a[3]||Math.abs(a[0]-705)-Math.abs(b[0]-705));
return ordre.map((id,i)=>[id,places[i]]).sort((a,b)=>a[1][0]-b[1][0])}
function rotation(sc){
let ids,cle=sc.jeu;
if(sc.mix){const a=actifs();ids=sc.ids.filter(id=>a.has(id)&&ok(id))}
else if(sc.jeu=="fortnite"){ids=groupes()[sc.groupe]||[];if(sc.groupe)cle="fortnite-2"}
else ids=roster(sc.jeu,sc.equipe);
return ids.length>=(sc.min||(sc.mix?2:1))?{nom:sc.nom,joueurs:placer(ids,sc,cle),mix:sc.mix,miroir:sc.miroir}:null}
// Titres S ou A des derniers jours : l'équipe entière ; seul le vainqueur pour les jeux en solo (AoE, jeux de combat).
function champions(today){
const n=HERO.jours_champion;
return Object.entries(DATA).flatMap(([slug,d])=>(d.titles||[]).filter(t=>/^[SA]-Tier$/.test(t.t)&&t.d&&num(today)-num(t.d)>=0&&num(today)-num(t.d)<n).map(t=>({slug,t})))
.sort((a,b)=>b.t.d.localeCompare(a.t.d)).map(({slug,t})=>{
const tm=/^Gentle (Green|Pink)$/.test(t.tm||"")?t.tm:"",r=roster(slug,tm),g=(t.ids||[]).filter(id=>ok(id)&&P[id].type=="player");
const solo=g.length==1&&(slug=="age-of-empires-iv"||slug=="fighting-games");
let ids=solo?g:g.length>1?g:r;
if(slug=="fortnite"){const noms=(t.pl||"").toLowerCase().split(/\s*[,&+\/]\s*/);ids=(g.length?g:r.filter(i=>noms.includes(P[i].pseudo.toLowerCase()))).slice(0,5)}
if(!ids.length)return null;
const jeu=(GAMES.find(x=>x[0]==slug)||[])[1]||slug;
const gagnant=g.length==1?P[g[0]].pseudo:(!g.length&&t.pl&&!t.pl.includes(",")?t.pl:"");
const lots=ids.length<=5?[ids]:[ids.slice(0,5),ids.slice(5)];
return lots.map(l=>{const sc=HERO.rotation.find(s=>s.slots&&s.ids.length==l.length&&s.ids.every(i=>l.includes(i)));
return{nom:"champion",joueurs:placer(l,sc,slug),miroir:sc&&sc.miroir,titre:gagnant&&ids.length>1?"Champion : "+gagnant:ids.length>1?"Champions":"Champion",detail:`${tm||jeu}, ${t.c}`}})}).filter(Boolean).flat()}
const pc=v=>v.toFixed(3)+"%";
function dessin(s){
const sol=Math.max(...s.joueurs.map(j=>j[1][0]));
return `<div class="une-t">${s.titre?`<div class="une-ch"><b>${esc(s.titre)}</b><span>${esc(s.detail)}</span></div>`:""}${s.joueurs.map(([id,[x,y,w,z]])=>{const q=P[id],[forme,bas]=HIMG[id],miroir=(s.miroir||[]).includes(id);
// Photo trop courte pour atteindre le bas : on descend un peu le joueur, puis on l'agrandit au besoin.
y+=Math.max(0,Math.min(45,1212-(y+(bas-130)*w/150)));
const k=Math.max(w/150,(1212-y)/(bas-130)),
jeu=s.mix?`<small>${q.games[0]||""}</small>`:"";
return `<a class="hz" href="#joueur/${id}" aria-label="Page de ${q.pseudo}" style="left:${pc((x-300*k)/14.1)};top:${pc((y-130*k-400)/8.07)};width:${pc(600*k/14.1)};z-index:${z};clip-path:${forme}${miroir?";transform:scaleX(-1)":""}"><img src="images/hero/${id}.webp" alt="${q.pseudo}"></a><span class="h3tag" style="left:${pc(x/14.1)}">${q.pseudo}${jeu}</span>`}).join("")}</div>`}
// Choix fait avec le formulaire « Une de l'accueil » (hero.forcer).
function force(f,today){
if(!f||(f.jusqu_au&&today>f.jusqu_au))return null;
const sc=HERO.rotation.find(s=>s.nom==f.une);
let ids=f.joueurs?f.joueurs.filter(ok).slice(0,5):null,slug=sc&&sc.jeu||f.une;
let s=null;
if(ids){const m=HERO.rotation.find(s=>s.slots&&s.ids.length==ids.length&&s.ids.every(i=>ids.includes(i)));
if(ids.length)s={joueurs:placer(ids,m,slug),miroir:m&&m.miroir,mix:f.joueurs&&new Set(ids.map(i=>P[i].games[0])).size>1}}
else if(sc)s=rotation(sc);
if(s&&f.victoire){const jeux=[...new Set(s.joueurs.map(j=>P[j[0]].games[0]))];
Object.assign(s,{titre:s.joueurs.length>1?"Champions":"Champion",detail:(jeux.length==1?jeux[0]+", ":"")+"simulation"})}
return s}
let minuteur;
return()=>{
const today=jour(),voulu=new URLSearchParams(location.search).get("une");
const f=voulu?null:force(HERO.forcer,today);
let c=f?[f]:voulu?[]:champions(today);
if(!c.length){const l=HERO.rotation.map(rotation).filter(Boolean);if(!l.length)return"";
c=[l.find(s=>s.nom==voulu)||l[num(today)%l.length]]}
clearInterval(minuteur);let i=0;
// Plusieurs titres en même temps : on alterne toutes les 8 secondes, sauf pendant le survol.
if(c.length>1)minuteur=setInterval(()=>{const e=document.querySelector(".une");if(!e)return clearInterval(minuteur);
if(!e.matches(":hover,:focus-within"))e.innerHTML=dessin(c[i=(i+1)%c.length])},8000);
return `<div class="une">${dessin(c[0])}</div>`}})();
