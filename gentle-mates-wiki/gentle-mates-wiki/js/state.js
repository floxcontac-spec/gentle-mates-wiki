// État global dérivé des JSON (P = personnes, DATA = données par jeu).
const flag=n=>FLAG[n]?`<svg viewBox="0 0 30 20" role="img" aria-label="Drapeau : ${FLAGFR[n]||n}">${FLAG[n]}</svg>`:"";
const P={};Object.values(GMD.persons).forEach(p=>P[p.id]={bio:"",stats:[],photo:"",num:"",...p});
const PLAYERS=Object.values(P).filter(x=>x.type!="staff");
const FIGHT=["2XKO"];
const DATA=GMD.games;DATA["2xko"]=DATA["fighting-games"];
const SOURCES=[["Liquipedia — Gentle Mates (général)","https://liquipedia.net/esports/Gentle_Mates","Esport"]].concat(Object.entries(DATA).filter(e=>e[0]!="2xko").flatMap(e=>e[1].src.map(x=>[x[0],x[1],"Esport"])),Object.values(SRC).filter(x=>!/liquipedia/i.test(x[1])).map(x=>[x[0],x[1],"Club (histoire, sponsors)"]));
