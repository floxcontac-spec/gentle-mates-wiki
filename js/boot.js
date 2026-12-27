// Chargement des données (data/*.json) puis des scripts du site, dans l'ordre.
// Les JSON sont exposés en variables globales sous les noms utilisés par le code historique.
(function(){
  var FILES=["site","persons","games","matches","news","videos","media","club","sponsors","logos","flags","timeline"];
  var SCRIPTS=["logos","state","core","games","players","sources","palmares","calendar","gallery","timeline","media","hero","chiffres","pages","players-list","router","search","init"];
  var fail=function(msg){
    var a=document.getElementById("app");
    if(a)a.innerHTML='<div class="warn"><b>Le site n’a pas pu charger ses données.</b><p>'+msg+'</p><p>Si vous ouvrez le fichier directement (file://), lancez un serveur local : <code>python3 -m http.server</code> puis ouvrez http://localhost:8000.</p></div>';
    console.error(msg);
  };
  var get=function(f){
    return fetch("data/"+f+".json",{cache:"no-cache"}).then(function(r){
      if(!r.ok)throw new Error("data/"+f+".json : HTTP "+r.status);
      return r.json();
    }).catch(function(e){throw new Error("data/"+f+".json : "+e.message)});
  };
  // data/hero-images.json est créé au déploiement : son absence ne doit pas bloquer le site.
  var heroimg=get("hero-images").catch(function(e){console.warn(e.message);return{}});
  // data/equipes.json est rempli à la main : une erreur dedans ne doit pas bloquer le site.
  var equipes=get("equipes").catch(function(e){console.warn(e.message);return{}});
  Promise.all(FILES.map(get).concat(heroimg,equipes)).then(function(D){
    var d={};FILES.forEach(function(f,i){d[f]=D[i]});d.heroimg=D[FILES.length];window.EQUIPES=D[FILES.length+1];
    var site=d.site,logos=d.logos;
    Object.assign(window,{
      SITE_ASSETS:site.assets,LOGO:site.assets.logo,LOGO2:site.assets.logo2,PICTO:site.assets.picto,
      DONATE_URL:site.donate_url,YT_CHANNEL_ID:site.youtube_channel_id,FEATURED:site.featured,NAV:site.nav,
      HERO:site.hero,ENTETES:site.entetes||{},HIMG:d.heroimg,
      GMD:{persons:d.persons,games:d.games.data},
      GAMES:d.games.games,FGCAT:d.games.fighting_games_category,FG:d.games.fighting_games_subgames,NOTES:d.games.notes,
      MATCHES:d.matches.manual,LIQUIPEDIA_MATCHES:d.matches.auto,
      NEWS:d.news,VIDEOS:d.videos,MEDIA:d.media,
      SRC:d.club.sources,SRC_EXTRA:d.club.sources_extra,DIR:d.club.directors,
      SP_NOW:d.sponsors.now,SP_OLD:d.sponsors.old,TLE:d.timeline,
      FLAG:d.flags.svg,FLAGFR:d.flags.names_fr,
      GLOGO:logos.games,GINV:logos.invert,GINV2:logos.invert2,SLOGO:logos.sponsors
    });
    var ERR=[],esc=function(x){return String(x).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})};
    var CHECK={state:"PLAYERS",core:"rf",games:"gamePage",players:"fiche",palmares:"pdet",calendar:"upc",gallery:"initGal",timeline:"tlh",media:"allMedia",pages:"pages",router:"route",search:"gsearch"};
    var diag=function(){
      var a=document.getElementById("app");if(!a||a.children.length)return;
      var miss=Object.keys(CHECK).filter(function(f){try{return new Function("return typeof "+CHECK[f])()==="undefined"}catch(e){return true}}).map(function(f){return"js/"+f+".js"});
      a.innerHTML='<div class="warn"><b>Le site n’a pas pu s’afficher.</b>'+(miss.length?'<p>Fichier(s) incomplet(s), absent(s) ou ancienne version en cache : '+esc(miss.join(", "))+'.</p>':"")+(ERR.length?'<p>Erreur : '+esc(ERR.slice(0,3).join(" · "))+'</p>':"")+'<p>Recharge la page. Si le problème persiste, vérifie ces fichiers sur GitHub (nombre de lignes) ou envoie ce message.</p></div>';
    };
    window.addEventListener("error",function(e){ERR.push((e.message||"erreur")+" ("+String(e.filename||"").split("/").pop().split("?")[0]+":"+(e.lineno||"?")+")");diag()});
    var left=SCRIPTS.length;
    SCRIPTS.forEach(function(n){
      var s=document.createElement("script");
      s.src="js/"+n+".js?v=__V__";s.async=false;
      s.onerror=function(){fail("js/"+n+".js introuvable")};
      if(n==="init")s.onload=function(){setTimeout(diag,0)};
      document.body.appendChild(s);
    });
  }).catch(function(e){fail(e.message)});
})();
