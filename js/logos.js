// Injecte les classes CSS des logos (jeux, sponsors, filigrane CoD) à partir des chemins de data/logos.json et data/site.json.
GLOGO["2xko"]=GLOGO["fighting-games"];
(()=>{if(document.head){const st=document.createElement("style");st.textContent=Object.keys(SLOGO).map(k=>".sl-"+k+"{background-color:"+SLOGO[k].bg+";background-image:url("+SLOGO[k].file+")}").join("");document.head.appendChild(st)}})();
(()=>{if(document.head){const st=document.createElement("style");st.textContent=Object.keys(GLOGO).map(k=>".lgi-"+k+"{background-image:url("+GLOGO[k]+")}").join("");document.head.appendChild(st)}})();
(()=>{if(document.head){const st=document.createElement("style");st.textContent=".pgm,.pgl{background:url("+SITE_ASSETS.cod_watermark+") center/contain no-repeat}";document.head.appendChild(st)}})();
