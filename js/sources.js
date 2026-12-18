// Registre des sources (page Sources).
function sreg(){const D="1er novembre 2026",R=[];const add=(c,i,pg,h,sn,u,d,x)=>R.push([c,i,pg,h,sn,u,d||"",x||""]);
Object.values(P).forEach(p=>(p.lq||[]).forEach(x=>add("Joueurs","Fiche de "+p.pseudo+" ("+x[0]+")","Joueurs › "+p.pseudo,"#joueur/"+p.id,"Liquipedia — "+p.pseudo,x[1],D,(p.real||"")+" "+p.games.join(" "))));
Object.entries(DATA).forEach(([slug,d])=>{if(slug=="2xko")return;const g=GN(slug);(d.src||[]).forEach(x=>{add("Jeux et rosters","Roster, staff et anciens joueurs — "+g,"Jeux › "+g,"#jeux/"+slug,x[0],x[1],D);add("Tournois et résultats","Liste des tournois et placements — "+g,"Palmarès › "+g,"#palmares/"+slug,x[0],x[1],D);add("Palmarès","Titres et résultats — "+g,"Palmarès › "+g,"#palmares/"+slug,x[0],x[1],D)});["titles","results"].forEach(k=>(d[k]||[]).forEach(t=>{if(t.u)add("Tournois et résultats",t.c+" ("+(t.d||"").slice(0,4)+")","Palmarès › "+g,"#palmares/"+slug,"Liquipedia — "+t.c,t.u,D,g+" "+(t.p||"")+" "+(t.pl||""))}))});
SP_NOW.concat(SP_OLD).forEach(x=>x[6].forEach(n=>add("Sponsors et partenaires",x[1]+" — "+x[2],"Sponsors","#sponsors/"+x[0],SRC[n][0],SRC[n][1],n==15?D:"")));
Object.entries(SRC).forEach(([n,e])=>{if(!/liquipedia/i.test(e[1])&&+n!=15)add("Histoire et informations sur le club","Histoire, création et chronologie du club","À propos","#apropos",e[0],e[1],"")});
add("Histoire et informations sur le club","Chronologie des événements esport","À propos","#apropos","Liquipedia Esports — Gentle Mates","https://liquipedia.net/esports/Gentle_Mates",D);
Object.entries(DIR).forEach(([k,x])=>x.refs.forEach(n=>add("Dirigeants",x.pseudo+" — "+x.real,"À propos › Dirigeants","#apropos",SRC[n][0],SRC[n][1],"")));
add("Autres informations du site","Données esport sous licence CC-BY-SA","Pied de page","#mentions","Liquipedia","https://liquipedia.net/esports/Gentle_Mates",D);
return R.concat(SRC_EXTRA)}
