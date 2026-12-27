// Calendrier et matchs.
const fd=d=>new Date(d).toLocaleDateString("fr-FR",{weekday:"long",day:"numeric",month:"long",timeZone:"Europe/Paris"});
const ft=d=>new Date(d).toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit",timeZone:"Europe/Paris"}).replace(":","H");
const upc=days=>MATCHES.concat(LIQUIPEDIA_MATCHES).filter(m=>m.start&&!isNaN(new Date(m.start))&&new Date(m.end||m.start)>=new Date()&&(!days||new Date(m.start)<=new Date(Date.now()+days*864e5))).sort((a,b)=>new Date(a.start)-new Date(b.start));
const mrow=m=>`<div class="mt"><div class="tm">${m.allday?"Tournoi":ft(m.start)}</div><div><h3>${(m.teams||[]).join(m.allday?", ":" vs ")||"Adversaire à confirmer"}</h3><p>${m.slug?lgs(m.slug):""}${m.game||""}${m.comp?" · "+m.comp:""}${m.allday&&fd(m.end)!=fd(m.start)?" · jusqu’au "+fd(m.end):""}</p></div>${m.url?`<a href="${m.url}" target="_blank" rel="noopener">${m.allday?"Voir le tournoi":"Match / diffusion"}</a>`:""}</div>`;
const nomatch=`<div class="empty">Aucun match n’est actuellement prévu.</div>`;
function grouped(l){let d="",o="";l.forEach(m=>{const k=fd(m.start);if(k!=d){d=k;o+=`<div class="dh">${k}</div>`}o+=mrow(m)});return o||nomatch}
