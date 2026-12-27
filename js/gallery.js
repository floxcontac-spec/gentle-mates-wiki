// Galeries horizontales.
function gal(inner,cls){return `<div class="galw"><button class="ga l" aria-label="Précédent">‹</button><div class="gal ${cls||""}">${inner}</div><button class="ga r" aria-label="Suivant">›</button></div>`}
// News et vidéos : mêmes cartes, et les flèches avancent d'un écran entier, calé sur une carte.
const cartes=inner=>gal(inner,"cartes");
function pageCartes(g,sens){const c=[...g.children];if(!c.length)return;
const pas=c.length>1?c[1].offsetLeft-c[0].offsetLeft:g.clientWidth;
const parEcran=Math.max(1,Math.round(g.clientWidth/pas)),actuelle=Math.round(g.scrollLeft/pas);
const cible=c[Math.max(0,Math.min(c.length-1,actuelle+sens*parEcran))];
g.scrollTo({left:cible.offsetLeft-c[0].offsetLeft,behavior:"smooth"})}
function initGal(){document.querySelectorAll(".galw").forEach(w=>{const g=w.querySelector(".gal"),l=w.querySelector(".l"),r=w.querySelector(".r");const u=()=>{const m=g.scrollWidth-g.clientWidth>2;l.classList.toggle("v",m&&g.scrollLeft>2);r.classList.toggle("v",m&&g.scrollLeft<g.scrollWidth-g.clientWidth-2)};const aller=s=>g.classList.contains("cartes")?pageCartes(g,s):g.scrollBy({left:s*g.clientWidth*.8,behavior:"smooth"});l.onclick=()=>aller(-1);r.onclick=()=>aller(1);g.addEventListener("scroll",u,{passive:true});u();setTimeout(u,350)});fitTitles()}
addEventListener("resize",()=>initGal());
// Titres des cartes d'actualité : la plus grande taille qui tient À LA FOIS dans la largeur et la hauteur de la zone (largeur de l'image en carte horizontale, hauteur de l'image en carte verticale). Aucun mot coupé.
function fitTitles(){document.querySelectorAll(".gal .art .tx h3").forEach(h=>{const v=h.closest(".art").classList.contains("v"),min=14;let max=h.closest(".cartes")?(v?26:22):v?72:56;h.style.webkitLineClamp="";h.style.display="block";h.style.fontSize=min+"px";const W=h.clientWidth,H=h.clientHeight;if(!W||!H)return;const art=h.closest(".art"),ts=+art.dataset.ts;if(ts>0){const ih=parseFloat(getComputedStyle(art).getPropertyValue("--ih"))||210;max=Math.max(min,Math.min(max,ts*ih/210))}const ok=s=>{h.style.fontSize=s+"px";return h.scrollHeight<=H&&h.scrollWidth<=W};let lo=min,hi=max;if(ok(max))lo=max;else{for(let i=0;i<10;i++){const m=(lo+hi)/2;ok(m)?lo=m:hi=m}}h.style.fontSize=lo+"px";if(!ok(lo)){h.style.fontSize=min+"px";h.style.display="-webkit-box";h.style.webkitBoxOrient="vertical";h.style.webkitLineClamp=String(Math.max(1,Math.floor(H/(min*1.05))))}})}
addEventListener("resize",()=>fitTitles());if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>fitTitles());
