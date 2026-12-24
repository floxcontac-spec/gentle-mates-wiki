// Routeur par hash et navigation.
// Position de défilement par entrée d'historique (retour/avance), et profondeur pour le bouton « Retour ».
history.scrollRestoration="manual";
let SCR={};try{SCR=JSON.parse(sessionStorage.getItem("gm-scroll")||"{}")}catch(e){}
let curK=null,curY=0,RS=false,moved=false,depth=-1;
addEventListener("scroll",()=>{curY=scrollY},{passive:true});["wheel","touchstart","keydown","mousedown"].forEach(e=>addEventListener(e,()=>{moved=true},{passive:true}));
function entry(){let s=history.state;if(!s||s.k==null){s={k:Math.random().toString(36).slice(2,10),d:depth+1};try{history.replaceState(s,"")}catch(e){}}depth=s.d;return s}
function saveScr(){if(curK!=null){SCR[curK]=curY;const ks=Object.keys(SCR);if(ks.length>80)delete SCR[ks[0]];try{sessionStorage.setItem("gm-scroll",JSON.stringify(SCR))}catch(e){}}}
function restoreScr(y){RS=y!=null;moved=false;scrollTo(0,y||0);if(!RS)return;[120,400,900].forEach(t=>setTimeout(()=>{if(!moved&&Math.abs(scrollY-y)>2)scrollTo(0,y)},t));setTimeout(()=>{RS=false},950)}
$("#bk").onclick=()=>history.back();
function route(){saveScr();const st=entry();curK=st.k;const back=SCR[st.k];let h=location.hash.slice(1)||"accueil",html;if(h=="histoire")h="apropos";
if(pages[h])html=pages[h]();
else if(h.split("?")[0]=="chronologie")html=chrono();else if(h.startsWith("chronologie/"))html=evPage(h.slice(12))||chrono();
else if(h.startsWith("jeux/")){const g=GAMES.find(x=>x[0]==h.slice(5));html=g?(g[0]=="call-of-duty"?'<div class="cod">':"")+gamePage(g,crumb(`<a href="#jeux">Jeux</a>`,g[1]))+(g[0]=="call-of-duty"?"</div>":""):pages.jeux()}
else if(h.startsWith("sponsors/")){html=pages.sponsors();setTimeout(()=>{if(RS)return;const e=document.getElementById("sp-"+h.slice(9));e&&e.scrollIntoView({behavior:"smooth",block:"center"})},80)}else if(h.startsWith("actu/")){const n=NEWS.find(x=>x.id==h.slice(5));html=n&&n.text?artPage(n):pages.accueil()}else if(h.startsWith("palmares/")){const s=h.slice(9).split("?")[0],g=GAMES.find(x=>x[0]==s);html=s=="tous"?ptous():g?pdet(g):pages.palmares()}else if(h.startsWith("joueur/")){const p=P[h.slice(7)];html=p?`<div class="pg th-${cth(p)}">${crumb(`<a href="#joueurs">Joueurs</a>`,`<span class="cur">${p.pseudo}</span>`)}${fiche(p)}</div>`:pages.joueurs()}
else html=pages.accueil();
app.innerHTML=html;if(h=="calendrier"){const rc=()=>{const g=$("#mg").value;$("#cal").innerHTML=grouped(upc().filter(m=>!g||m.game==g))};$("#mg").onchange=rc;rc()}if(h=="sources"){$("#sq").oninput=sqf}if(h=="palmares"||h=="palmares/titres"||h=="palmares/podiums"){["qg","qy","qr"].forEach(i=>$("#"+i).onchange=rq);if(h!="palmares")$("#qr").value=h.endsWith("titres")?"t":"p";const q=history.state&&history.state.q;if(q)["qg","qy","qr"].forEach((i,n)=>$("#"+i).value=q[n]);rq();if(h!="palmares")setTimeout(()=>{if(RS)return;const e=document.getElementById("qlist");e&&e.scrollIntoView({block:"start"})},60)}if(h.startsWith("palmares/")&&!pages[h]){const [s,qs]=h.slice(9).split("?");tinit(s,qs||"")}if($("#c-res"))chinit(h.split("?")[1]||"");if(h=="joueurs"){["pq","pg","ps","po"].forEach(i=>$("#"+i).oninput=fp);fp()}document.querySelectorAll("[data-logo]").forEach(i=>i.src=LOGO);
const k=h.split("/")[0]=="joueur"?"joueurs":h.split("/")[0]=="actu"?"accueil":h.split(/[\/?]/)[0]=="chronologie"?"apropos":h.split("/")[0];$("#tabs").innerHTML=NAV.map(n=>`<a href="#${n[0]}" class="${n[0]==k?"on":""}"${n[0]==k?' aria-current="page"':""}>${n[1]}</a>`).join("");
const on=$("#tabs .on");if(on)on.scrollIntoView({block:"nearest",inline:"nearest"});restoreScr(back);$("#bk").classList.toggle("v",depth>0&&!NAV.some(n=>n[0]==h));arrows();uiEnhance();fitName();initGal()}
const T=$("#tabs");function arrows(){const m=T.scrollWidth-T.clientWidth>2;$("#al").classList.toggle("v",m&&T.scrollLeft>2);$("#ar").classList.toggle("v",m&&T.scrollLeft<T.scrollWidth-T.clientWidth-2)}
$("#al").onclick=()=>T.scrollBy({left:-T.clientWidth*.7,behavior:"smooth"});$("#ar").onclick=()=>T.scrollBy({left:T.clientWidth*.7,behavior:"smooth"});
T.addEventListener("scroll",arrows,{passive:true});addEventListener("resize",arrows);
