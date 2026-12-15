// Routeur par hash et navigation.
function route(){let h=location.hash.slice(1)||"accueil",html;if(h=="histoire")h="apropos";
if(pages[h])html=pages[h]();
else if(h.startsWith("jeux/")){const g=GAMES.find(x=>x[0]==h.slice(5));html=g?(g[0]=="call-of-duty"?'<div class="cod">':"")+gamePage(g,crumb(`<a href="#jeux">Jeux</a>`,g[1]))+(g[0]=="call-of-duty"?"</div>":""):pages.jeux()}
else if(h.startsWith("sponsors/")){html=pages.sponsors();setTimeout(()=>{const e=document.getElementById("sp-"+h.slice(9));e&&e.scrollIntoView({behavior:"smooth",block:"center"})},80)}else if(h.startsWith("palmares/")){const g=GAMES.find(x=>x[0]==h.slice(9));html=g?pdet(g):pages.palmares()}else if(h.startsWith("joueur/")){const p=P[h.slice(7)];html=p?`<div class="pg th-${cth(p)}">${crumb(`<a href="#joueurs">Joueurs</a>`,p.pseudo)}${fiche(p)}</div>`:pages.joueurs()}
else html=pages.accueil();
app.innerHTML=html;if(h=="calendrier"){const rc=()=>{const g=$("#mg").value;$("#cal").innerHTML=grouped(upc().filter(m=>!g||m.game==g))};$("#mg").onchange=rc;rc()}if(h=="sources"){$("#sq").oninput=sqf}if(h=="palmares"||h=="palmares/titres"||h=="palmares/podiums"){["qg","qy","qr"].forEach(i=>$("#"+i).onchange=()=>rq(true));if(h!="palmares")$("#qr").value=h.endsWith("titres")?"t":"p";rq(true);if(h!="palmares")setTimeout(()=>{const e=document.getElementById("qlist");e&&e.scrollIntoView({block:"start"})},60)}if(h=="joueurs"){["pq","pg","ps","po"].forEach(i=>$("#"+i).oninput=fp);fp()}document.querySelectorAll("[data-logo]").forEach(i=>i.src=LOGO);
const k=h.split("/")[0]=="joueur"?"joueurs":h.split("/")[0];$("#tabs").innerHTML=NAV.map(n=>`<a href="#${n[0]}" class="${n[0]==k?"on":""}"${n[0]==k?' aria-current="page"':""}>${n[1]}</a>`).join("");
const on=$("#tabs .on");if(on)on.scrollIntoView({block:"nearest",inline:"nearest"});scrollTo(0,0);arrows();initGal()}
const T=$("#tabs");function arrows(){const m=T.scrollWidth-T.clientWidth>2;$("#al").classList.toggle("v",m&&T.scrollLeft>2);$("#ar").classList.toggle("v",m&&T.scrollLeft<T.scrollWidth-T.clientWidth-2)}
$("#al").onclick=()=>T.scrollBy({left:-T.clientWidth*.7,behavior:"smooth"});$("#ar").onclick=()=>T.scrollBy({left:T.clientWidth*.7,behavior:"smooth"});
T.addEventListener("scroll",arrows,{passive:true});addEventListener("resize",arrows);
