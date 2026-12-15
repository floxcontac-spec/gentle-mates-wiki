// Évalue les lignes "données" du script d'origine et exporte l'état final en JSON.
const fs=require('fs'),vm=require('vm');
const s=fs.readFileSync(process.argv[2],'utf8');
const js=s.slice(s.indexOf('<script>')+8,s.lastIndexOf('</script>'));
const L=js.split('\n');
const ctx=vm.createContext({});
const pre=L.slice(0,35).join('\n')+'\n;__o={LOGO,LOGO2,PICTO,DONATE_URL,YT_CHANNEL_ID,FEATURED,NEWS,MATCHES,LIQUIPEDIA_MATCHES,VIDEOS,NAV,GAMES,FGCAT,FG,GMD,NOTES,FLAGFR,FLAG,P,SRC,SP_NOW,SP_OLD,DIR,NUMS,PHOTO,HERO,HERO_IDS,DATA};';
vm.runInContext(pre,ctx);
const o=ctx.__o;
vm.runInContext(L[40]+'\n;__s=SLOGO;',ctx);o.SLOGO=ctx.__s;
vm.runInContext(L[46]+'\n;__g={GLOGO,GINV,GINV2};',ctx);o.GLOGO=ctx.__g.GLOGO;o.GINV=ctx.__g.GINV;o.GINV2=ctx.__g.GINV2;
vm.runInContext(L[145]+'\n;__t=TLE;',ctx);o.TLE=ctx.__t;
vm.runInContext(L[113]+'\n;__x=SRC_EXTRA;',ctx);o.SRC_EXTRA=ctx.__x;
vm.runInContext(L[148]+'\n;__m=MEDIA;',ctx);o.MEDIA=ctx.__m;
const pg=L[49].match(/url\((data:image\/png;base64,[A-Za-z0-9+\/=]+)\)/);o.PGM=pg[1];
fs.writeFileSync('extracted.json',JSON.stringify(o));
console.log('ok',Object.keys(o).length,'persons',Object.keys(o.P).length,'games',Object.keys(o.GMD.games).length);
