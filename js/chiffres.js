// Chiffres clés de l'accueil (cartes avec joueurs, chiffres qui défilent) et en-tête des pages de jeu.
const chiffresCles=()=>{
const jeu=s=>(GAMES.find(g=>g[0]==s)||[])[1]||s,nb=n=>n.toLocaleString("fr-FR");
const all=ALLR(),titres=all.filter(x=>x.kind=="titles").sort((a,b)=>String(b.t.d).localeCompare(String(a.t.d)));
const an=String(titres[0]&&titres[0].t.d||"").slice(0,4),s=titres.filter(x=>x.t.t=="S-Tier"),pod=all.filter(x=>isPod(x.t));
const gains=Object.entries(DATA).map(([slug,d])=>[slug,(d.teams||[]).reduce((a,t)=>a+(+String(t.win||0).replace(/,/g,"")||0),0)]).sort((a,b)=>b[1]-a[1]);
const total=gains.reduce((a,g)=>a+g[1],0),actifs=Object.entries(DATA).filter(([s,d])=>s!="2xko"&&(d.players||[]).length).sort((a,b)=>b[1].players.length-a[1].players.length);
const joueurs=new Set(actifs.flatMap(([,d])=>d.players)).size;
const annees=[...new Set(titres.map(x=>String(x.t.d||"").slice(0,4)).filter(Boolean))].sort(),par=annees.map(a=>titres.filter(x=>String(x.t.d).startsWith(a)).length),max=Math.max(...par);
const dernier=x=>x?`Dernier : <em>${esc(x.t.c)}</em><br>${jeu(x.slug)}, ${fdate(x.t.d)}`:"";
const rang=r=>pod.filter(x=>x.t.p==r).length;
const photo=id=>P[id]&&((HERO.photos||{})[id]||P[id].photo);
const cartes=[
[(total/1e6).toFixed(2).replace(".",","),"M$","de gains en compétition",`Section la plus primée : <em>${jeu(gains[0][0])}</em><br>${nb(gains[0][1])} $`,"marinelord","#palmares"],
[titres.length,"",`titres depuis ${annees[0]}`,`<span class="barres">${annees.map((a,i)=>`<span><u style="height:${Math.round(par[i]/max*30)+2}px"></u>${a.slice(2)} : ${par[i]}</span>`).join("")}</span>`,"boaster","#palmares/titres"],
[s.length,"","titres S-Tier",dernier(s[0]),"vatira","#palmares/titres"],
[titres.filter(x=>String(x.t.d).startsWith(an)).length,"",`titres en ${an}`,dernier(titres[0]),"nami","#palmares/titres"],
[pod.length,"","podiums",`<em>${rang("1er")}</em> fois 1re place<br><em>${rang("2e")}</em> fois 2e, <em>${rang("3e")}</em> fois 3e`,"pollo","#palmares/podiums"],
[joueurs,"","joueurs actuels",`Répartis sur <em>${actifs.length} jeux</em><br>Plus gros effectif : ${jeu(actifs[0][0])}, ${actifs[0][1].players.length}`,"enkeo","#joueurs"]];
const roues=v=>[...String(v)].map(c=>/\d/.test(c)?`<i class="roue" data-d="${c}"><u>${"0123456789".repeat(3).split("").map(n=>`<span>${n}</span>`).join("")}</u></i>`:c).join("");
return `<div class="cle">${cartes.map(([v,u,t,d,id,h])=>`<a href="${h}">${photo(id)?`<img src="${photo(id)}" alt="" loading="lazy">`:""}<b aria-label="${v} ${u}">${roues(v)}${u?" "+u:""}</b><span class="tag">${t}</span><p>${d}</p><span class="go">Voir le détail →</span></a>`).join("")}</div>`};

// Chaque chiffre part d'une valeur au hasard, défile, puis s'arrête sur la vraie quand le bloc devient visible.
function lancerChiffres(bloc){
const roues=[...bloc.querySelectorAll(".roue u")],fixe=matchMedia("(prefers-reduced-motion:reduce)").matches;
const pos=(u,n)=>u.style.transform=`translateY(${-n*100/30}%)`;
if(fixe||!("IntersectionObserver" in window))return roues.forEach(u=>pos(u,+u.parentNode.dataset.d));
roues.forEach(u=>pos(u,Math.floor(Math.random()*10)));
new IntersectionObserver((e,o)=>{if(!e.some(x=>x.isIntersecting))return;o.disconnect();
roues.forEach((u,i)=>{u.style.transition=`transform ${1.4+(i%4)*.25}s cubic-bezier(.2,.7,.2,1)`;pos(u,20+ +u.parentNode.dataset.d)});
setTimeout(()=>bloc.classList.add("boum"),2100)},{threshold:.25}).observe(bloc)}
new MutationObserver(()=>{const b=document.querySelector(".cle:not([data-ok])");if(b){b.dataset.ok=1;lancerChiffres(b)}}).observe(document.getElementById("app"),{childList:true,subtree:true});

// En-tête d'une page de jeu : bande en biais avec l'image du jeu qui en dépasse, logo en fond.
function enteteJeu(g,d,effectif){
const slug=g[0],e=ENTETES[slug]||{},multi=(d.teams||[]).length>1,l=[];
(d.teams||[]).forEach(t=>{if(multi)l.push([t.name,[t.created&&"depuis le "+fdate(t.created),t.win&&"$"+t.win,t.disb&&"dissoute le "+fdate(t.disb)].filter(Boolean).join(", ")]);
else{if(t.created)l.push(["Section créée",fdate(t.created)]);if(t.win)l.push(["Gains approx.","$"+t.win]);if(t.disb)l.push(["Dissoute",fdate(t.disb)])}});
if(effectif)l.push(["Effectif",effectif+(effectif>1?" joueurs":" joueur")]);
return `<div class="ent${e.image?" perso":""}" style="--c:${e.couleur||"var(--p)"}"><div class="ent-fond" aria-hidden="true"><div class="ent-wm">${lg(slug)}</div></div><div class="ent-bande" aria-hidden="true">${e.image?"":lg(slug)}</div>${e.image?`<img class="ent-img" src="${e.image}" alt="">`:""}<div class="ent-tx"><h1>${g[1]}${slug=="call-of-duty"?`<span class="pgl" role="img" aria-label="Logo Paris Gentle Mates"></span>`:""}</h1><dl${multi?' class="multi"':""}>${l.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join("")}</dl></div></div>`}
