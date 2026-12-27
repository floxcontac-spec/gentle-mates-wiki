// Mise en cache et mode hors connexion. __V__ est remplacé par le commit au déploiement.
// Pages, code et données : réseau d'abord (toujours à jour), cache si hors connexion.
// Images et polices : cache d'abord, rafraîchi en arrière-plan.
const CACHE = "m8wiki-__V__";
const liste = (dossier, noms, ext) => noms.split(" ").map(n => `${dossier}/${n}${ext}`);
const SOCLE = [
  "./", "manifest.json", "images/app/logo-splash.webp",
  ...liste("css", "base layout players pages home", ".css?v=__V__"),
  ...liste("js", "boot logos state core games players sources palmares calendar gallery timeline media hero chiffres pages players-list router search init", ".js?v=__V__"),
  ...liste("data", "site persons games matches news videos media club sponsors logos flags timeline equipes", ".json")
];

self.addEventListener("install", e => e.waitUntil((async () => {
  const cache = await caches.open(CACHE);
  await cache.addAll(SOCLE.map(u => new Request(u, { cache: "reload" })));
  // Facultatif (ne bloque pas l'installation) : logos du site et photos de la une.
  try {
    const site = await (await fetch("data/site.json")).json();
    const plus = Object.values(site.assets || {}).filter(u => typeof u === "string" && u.startsWith("images/"));
    const une = await fetch("data/hero-images.json");
    if (une.ok) {
      await cache.put("data/hero-images.json", une.clone());
      plus.push(...Object.keys(await une.json()).map(id => `images/hero/${id}.webp`));
    }
    await Promise.allSettled(plus.map(u => cache.add(u)));
  } catch (err) { console.warn(err); }
  await self.skipWaiting();
})()));

self.addEventListener("activate", e => e.waitUntil((async () => {
  for (const nom of await caches.keys()) if (nom.startsWith("m8wiki-") && nom !== CACHE) await caches.delete(nom);
  await self.clients.claim();
})()));

async function reseauDAbord(req) {
  const cache = await caches.open(CACHE);
  const cle = req.mode === "navigate" ? "./" : req;
  try {
    const rep = await fetch(req);
    if (rep.ok) cache.put(cle, rep.clone());
    return rep;
  } catch (err) {
    const garde = await cache.match(cle);
    if (garde) return garde;
    throw err;
  }
}

async function cacheDAbord(e) {
  const cache = await caches.open(CACHE);
  const garde = await cache.match(e.request);
  const frais = fetch(e.request).then(rep => {
    if (rep.ok || rep.type === "opaque") cache.put(e.request, rep.clone());
    return rep;
  });
  if (!garde) return frais;
  e.waitUntil(frais.catch(() => {}));
  return garde;
}

self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || req.headers.has("range")) return;
  const police = /^fonts\.(googleapis|gstatic)\.com$/.test(url.hostname);
  if (!police && url.origin !== self.location.origin) return;   // vidéos, liens externes : pas touchés
  e.respondWith(police || req.destination === "image" ? cacheDAbord(e) : reseauDAbord(req));
});
