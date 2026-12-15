// Galeries horizontales.
function gal(inner,cls){return `<div class="galw"><button class="ga l" aria-label="Précédent">‹</button><div class="gal ${cls||""}">${inner}</div><button class="ga r" aria-label="Suivant">›</button></div>`}
function initGal(){document.querySelectorAll(".galw").forEach(w=>{const g=w.querySelector(".gal"),l=w.querySelector(".l"),r=w.querySelector(".r");const u=()=>{const m=g.scrollWidth-g.clientWidth>2;l.classList.toggle("v",m&&g.scrollLeft>2);r.classList.toggle("v",m&&g.scrollLeft<g.scrollWidth-g.clientWidth-2)};l.onclick=()=>g.scrollBy({left:-g.clientWidth*.8,behavior:"smooth"});r.onclick=()=>g.scrollBy({left:g.clientWidth*.8,behavior:"smooth"});g.addEventListener("scroll",u,{passive:true});u();setTimeout(u,350)})}
addEventListener("resize",()=>initGal());
