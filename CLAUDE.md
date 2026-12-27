# CLAUDE.md — Gentle Mates Wiki (projet de fans)

Site statique (HTML/CSS/JS sans build) : **le contenu est dans `data/*.json`, l'apparence dans `css/` et `js/`, les images dans `images/`.**
Une mise à jour de contenu ne touche QUE `data/` (et ajoute éventuellement un fichier dans `images/`).

## Règles d'or
1. **Mise à jour de contenu = éditer uniquement `data/*.json`.** Ne jamais modifier `index.html`, `css/`, `js/`, `scripts/`, `.github/` pour une simple mise à jour.
2. **Ne jamais supprimer, renommer, écraser ni ré-encoder un fichier de `images/`.** Pour changer une photo : ajouter un nouveau fichier et changer le chemin dans le JSON.
3. **Jamais de Base64 / `data:` dans les JSON** : uniquement des chemins (`images/...`). Le validateur le refuse.
4. **Modifier le minimum** : ne réécrire que les lignes concernées (le JSON est formaté une fiche par bloc, les tableaux courts sur une ligne : conserver ce format, indentation de 2 espaces, UTF-8, pas de virgule finale).
5. **Après CHAQUE modification de données : `python3 scripts/validate.py`** (doit afficher `OK`). Corriger toute `ERREUR` avant de commit.
6. Ne rien inventer : dates, placements, gains viennent d'une source (Liquipedia, communiqué officiel). Date inconnue → laisser `""` (le site affiche « Non renseignée »). Dates au format `AAAA-MM-JJ`.
7. Ne pas toucher aux clés `auto` (matchs) ni aux fichiers `photo-*.json` à la main : ils sont gérés par les automatisations.

## Journal des modifications et passation (OBLIGATOIRE)
**Avant de travailler** : lire `JOURNAL.md` (état du projet et dernières modifications).
**Après CHAQUE modification** (données, code, style, images, workflows, documentation), dans le même travail :
1. Ajouter une entrée dans `JOURNAL.md`, en tête de la liste (la plus récente d'abord) :
```
### AAAA-MM-JJ HH:MM — Sujet court
- Auteur : nom de l'IA ou de la personne
- Modification : ce qui a changé et pourquoi (une ou plusieurs phrases)
- Fichiers : chemins touchés
- Vérification : ce qui a été testé, et ce qui ne l'a pas été
```
2. Heure de Paris, lue sur l'horloge (`TZ=Europe/Paris date '+%F %H:%M'`), jamais inventée.
3. Ne jamais effacer ni réécrire une ancienne entrée : une correction est une nouvelle entrée.
4. Mettre à jour la section « État actuel » de `JOURNAL.md` si elle change.

L'utilisateur parle français et met souvent les fichiers sur GitHub lui-même : lui fournir les fichiers un par un, avec leur emplacement, **`JOURNAL.md` compris**.

## Call of Duty Academy (`call-of-duty-academy`)
- Deux équipes à ne jamais mélanger : `Gentle Green` et `Gentle Pink` (champ `tm` des résultats, colonne équipe de `hist`), chacune avec son coach. Logos : `images/other/gentle-*.webp`.
- Avant l'annonce du 25/11/2026, elles jouaient sous un nom provisoire (`OrglessWIN`, `FriesInTheBag`) : ces résultats appartiennent à Gentle Mates (`"avant": true`). Ce n'était **pas** un rachat de roster.
- Les fiches gardent un lien Liquipedia nommé « Call of Duty » ; le code répartit selon l'équipe (`liquipedia.academy_team`, à compléter si les effectifs changent).
- Ne pas lancer `update-roster.yml` sur ce jeu : il ne gère pas deux équipes.

## Règles permanentes du site (`scripts/regles.py`)
- **Call of Duty : rien d'avant le 04/12/2024** venant des Los Angeles Guerrillas ou attribué à Gentle Mates (palmarès, roster, passages, lignes Guerrillas des fiches). Exception en attente de confirmation : l'équipe « Gentle Mates » de juillet-août 2024.
- `brawks`, `gotaga`, `squeezie` sont les cofondateurs (`staff`), jamais des joueurs Rocket League.
- La règle s'applique à chaque `lib.save` et à chaque import Liquipedia. Après la fusion d'une ancienne Pull Request ou une édition à la main, lancer le workflow `regles.yml`. Ne jamais réintroduire ces données.

## Une de l'accueil (`data/site.json > hero`, `js/hero.js`)
- `ids` : joueur mis devant ; `rotation` : un tableau par jour (positions en `[x, y visage, largeur visage, plan]` sur une scène de 1410 x 1207) ; `modeles` : positions si l'effectif change ; `jours_champion` : durée d'un titre S ou A.
- Photos : `scripts/hero_images.py` les prépare au déploiement (`images/hero/`, `data/hero-images.json`, non versionnés). Visage mal détecté : `hero.reglages`.
- Choix manuel : formulaire « Une de l'accueil » (`une.yml`, `scripts/une.py`, `hero.forcer`) ; il passe avant les vraies victoires.
- En local, lancer ce script avant de tester. Aperçus : `?une=rocket-league`, `?date=2026-12-20`.

## Application (PWA)
- `manifest.json`, `service-worker.js`, icônes et logo de chargement dans `images/app/`. Le logo du wiki ne sert qu'à ces usages.
- Nouveau fichier dans `css/`, `js/` ou `data/` : l'ajouter à `SOCLE` dans `service-worker.js`.

## Logos des anciennes équipes
- `data/equipes.json` : `"Nom exact de l'équipe": "fichier.png"`, image dans `images/teams/`. Valeur vide = pas de logo.

## En-têtes des jeux
- `data/site.json > entetes` : `"slug": {"image": "images/headers/….webp", "couleur": "#…"}`. Sans entrée : logo du jeu dans une bande rose.

## Architecture
```
index.html            squelette (en-tête, pied de page, 2 <dialog>) — ne pas modifier
css/                  base, layout, players, pages, home (chargés dans cet ordre : la cascade en dépend)
js/boot.js            charge data/*.json puis js/*.js dans l'ordre (liste SCRIPTS)
js/*.js               code d'affichage (routeur par hash #accueil, #jeux/valorant, #joueur/zen…)
data/                 TOUT le contenu (voir ci-dessous)
images/players/       <id>.webp, une photo par personne (id = clé dans persons.json)
images/logos/games/   <slug-du-jeu>.png      images/logos/sponsors/<slug>.webp
images/other/         logo, picto, filigrane CoD, calques de la une (hero-L/C/R.webp)
images/people/        <id>.jpg facultatif : portraits des dirigeants (clé de data/club.json > directors)
scripts/              validate.py, fetch_photos.py, fetch_matches.py, fetch_feeds.py, optimize_images.py, tests/
.github/workflows/    validate, fetch-matches, fetch-photos, fetch-feeds, deploy
```
Test local : `python3 -m http.server` puis http://localhost:8000 (ouvrir le fichier en `file://` ne marche pas : `fetch` est bloqué).

## Fichiers de données
| Fichier | Contenu |
|---|---|
| `persons.json` | 137 fiches, objet `{id: fiche}` |
| `games.json` | `games` (liste des jeux), `data` (rosters/palmarès par jeu), `notes`, sous-jeux « Fighting Games » |
| `matches.json` | `manual` (à la main) et `auto` (automatique) |
| `news.json`, `videos.json`, `media.json` | tableaux (vides au départ) |
| `club.json` | `sources` (références numérotées), `sources_extra`, `directors` (dirigeants) |
| `sponsors.json` | `now` et `old` (tableaux de sponsors) |
| `timeline.json` | chronologie `[date, titre, texte]` |
| `logos.json` | chemins des logos jeux/sponsors, listes `invert`/`invert2` (logos à inverser en CSS) |
| `site.json` | navigation, URL de don, chaîne YouTube, joueur « featured », chemins des images fixes, une de l'accueil |
| `flags.json` | drapeaux SVG par pays et traduction française du pays |
| `sources.json` | configuration des automatisations (jamais publié) |
| `photo-candidates.json`, `photo-credits.json` | gérés par `fetch_photos.py` (jamais publiés) |

### persons.json — une fiche
```json
"zen": {
  "id": "zen",                  // = la clé ; [a-z0-9-], jamais modifié après création
  "pseudo": "ZEN", "real": "Prénom Nom ou \"\"", "nat": "France",   // nat = clé de flags.json (anglais : France, Germany…)
  "type": "player",             // player | coach | staff
  "status": "Actuel",           // Actuel | Ancien   (seules valeurs valides)
  "join": "2024-03-22",         // date d'arrivée (AAAA-MM-JJ ou "")
  "games": ["VALORANT"],        // NOMS affichés des jeux (pas les slugs), identiques à games.json > games[i][1]
  "role": "Joueur",             // Joueur | Head Coach | Coach | Assistant Coach | Manager | Analyste | …
  "hist": [ ["VALORANT","","Joueur","","2024-03-22","","current",""] ],
  "lq": [ ["VALORANT","https://liquipedia.net/valorant/ZEN"] ],     // [jeu, URL Liquipedia]
  "bio": "", "stats": [], "photo": "images/players/zen.webp", "num": ""   // num = numéro de maillot ("" si inconnu)
}
```
`hist` = une ligne par passage, **8 colonnes** : `[jeu, équipe, rôle, précision, début, fin, état, équipe suivante]`
- jeu : nom affiché ; équipe : sous-équipe (`""` ou ex. `Paris Gentle Mates`) ; rôle : `Joueur` ou titre de coach/staff ;
- précision : `""`, `Loan`, `Substitute`, `Inactive`, `RFA`… ; début/fin : `AAAA-MM-JJ` (fin = `""` si toujours là) ;
- état : **`current` | `former` | `inactive`** ; équipe suivante : où la personne est partie (`""` si inconnu).

### games.json > data[slug] — un jeu
Slugs : `valorant, valorant-game-changers, rocket-league, fortnite, call-of-duty, call-of-duty-warzone, teamfight-tactics, fighting-games, age-of-empires-iv, counter-strike, league-of-legends` (2XKO est un alias de `fighting-games`, ne pas dupliquer).
Listes d'**ids de personnes** : `players` (roster actuel), `coaches`, `staff`, `former` (anciens), `inactive` (garder `[]` : fusionné dans `former`).
`titles` (victoires) et `results` (autres résultats) : `{d: date, p: placement affiché ("1er","2e"), t: tier ("S-Tier","Qualifier"…), c: compétition, u: lien Liquipedia, pl: joueurs, pr: dotation, s: score final, o: adversaire final, tm: équipe, raw: "1st", loc: lieu, mt: parcours [..]}`.
`awards` : `{d, t, c, a: distinction, pl}`. `teams` : `[{name, win: gains, created, disb: date de dissolution}]`. `src` : `[[libellé, url]]`.
Un titre = entrée dans `titles` ; un résultat non gagnant = entrée dans `results`. Copier la forme d'une entrée existante du même jeu.

### matches.json
`manual`: `{"game":"VALORANT","slug":"valorant","teams":["Gentle Mates","Adversaire"],"start":"2026-11-05T18:00:00+01:00","comp":"VCT …","url":"https://…"}`
`auto` : mêmes champs + `id` (`pandascore:123`) et `source` — rempli uniquement par `fetch_matches.py`.
`start` = ISO 8601 **avec fuseau**. Le site n'affiche que les matchs futurs (7 jours sur l'accueil).

### news.json / videos.json / media.json
news : `{"title","date":"2026-12-01","url","img":"images/other/xxx.webp","tag"}` — vidéos : `{"id":"<id YouTube>","title","date"}` — media : `{"src":"images/…","title","kind":"Artwork","added":"AAAA-MM-JJ","credit"}`.
Les images des actus (`img`) sont des fichiers à ajouter dans `images/other/`. Les photos des joueurs apparaissent automatiquement dans la page Média.

## Recettes
**Un joueur quitte son équipe** (ex. « passe-le dans les anciens, date de départ »)
1. `persons.json` : `status` → `"Ancien"` ; dans `hist`, sur la ligne du jeu : col. 6 (fin) = date, col. 7 (état) = `"former"`, col. 8 = équipe suivante si connue.
2. `games.json` > `data[slug]` : retirer son id de `players` et l'ajouter à `former`.
3. S'il joue plusieurs jeux, ne traiter que le jeu concerné ; `status` reste `Actuel` tant qu'une ligne `current` existe.
4. `python3 scripts/validate.py`.

**Ajouter un joueur** (ex. « avec son profil Liquipedia et sa photo »)
1. Choisir l'id (pseudo en minuscules, `[a-z0-9-]`, unique) ; ajouter la fiche dans `persons.json` en copiant une fiche existante (`status: "Actuel"`, `hist` avec état `current`, `lq` = lien fourni, `photo: ""`).
2. Ajouter l'id dans `games.json` > `data[slug].players` (ou `coaches` / `staff`).
3. Photo : si l'utilisateur fournit un fichier → le convertir en WebP (≤ 600 px de large) dans `images/players/<id>.webp` et mettre `"photo": "images/players/<id>.webp"`. Sinon lancer le workflow *Photos des joueurs* (`only_ids: <id>`) ; ne jamais copier une image dont les droits sont inconnus.
4. `validate.py`.

**Modifier un roster** : déplacer les ids entre `players` / `coaches` / `staff` / `former`, et mettre à jour `hist` de chaque personne (recette ci-dessus). Un id doit exister dans `persons.json`.
**Ajouter un match** : une entrée dans `matches.json > manual`. **Ajouter un résultat / titre** : une entrée dans `games.json > data[slug].titles|results`, placée comme les autres (le site trie par date).
**Ajouter une actualité / une vidéo** : une entrée en tête de `news.json` / `videos.json`. **Supprimer une fiche** : retirer l'id de `persons.json` ET de toutes les listes de `games.json` ; garder l'image (ne jamais supprimer d'image).
**Ajouter un jeu** (rare, touche le code d'affichage) : entrée dans `games.json > games` + `data`, logo `images/logos/games/<slug>.png` + `logos.json > games`.

## Automatisations (GitHub Actions)
Tout passe par **Pull Request**, sauf `fetch-matches.yml`, `palmares-auto.yml` et `profils-maj.yml`, qui publient directement les nouveautés sûres. Chaque script valide les données avant de publier ou d'ouvrir la PR.
- `profils-maj.yml` (à la demande, tout de suite ou à une heure choisie) : toutes les fiches depuis Liquipedia ; file dans `scripts/profils_file.json` ; cas douteux en Pull Request.
- `palmares-auto.yml` (chaque jour à 3 h 17, heure de Paris, ou à la main) : Liquipedia → `games.json` (titres, résultats, joueurs). Les cas douteux (conflit, incertitude, date future) vont dans une Pull Request. `data/sources.json > palmares` : `depuis` (`AAAA-MM-JJ`, vide = tout) et `ignorer` (codes refusés).
- `fetch-matches.yml` (toutes les 3 h) : PandaScore → `matches.json > auto`, publié directement puis déploiement. Secret `PANDASCORE_TOKEN` ; `data/sources.json > matches.pandascore` (`enabled`, `team_id` par section).
- `calendrier-liquipedia.yml` (chaque jour à 5 h 41) : tournois des jeux absents de PandaScore → `matches.json > auto` (`allday`, `end`), publication directe. Jeux dans `data/sources.json > matches.liquipedia`.
- `fetch-photos.yml` (lundi) : Liquipedia (liens `lq`). Variable `LIQUIPEDIA_USER_AGENT` obligatoire. Ne télécharge que les fichiers sous licence libre (`allowed_licenses`) ; les autres vont dans `photo-candidates.json` pour décision humaine (`accept_ids`). Ne remplace jamais une photo existante.
- `fetch-feeds.yml` (toutes les 6 h) : flux RSS / YouTube déclarés dans `data/sources.json > feeds` (ajout seulement).
- `validate.yml` : à chaque push / PR (JSON, références, doublons, Base64, poids des images, syntaxe JS, tests). `deploy.yml` : publication du site.
- **Hébergement : GitHub Pages uniquement** (`deploy.yml`, à chaque fusion sur `main` ou lancé à la main). Settings → Pages → Source : *GitHub Actions*. Aucun autre hébergeur n'est utilisé ; `wrangler.jsonc` et `.assetsignore` ne servent pas.
- `deploy.yml` ne publie que `index.html`, `css/`, `js/`, `data/` et `images/` (hors fichiers internes) : tout nouveau fichier ou dossier public doit être ajouté à son étape « Préparer le site ».
Respecter les limites d'API : ne pas augmenter les fréquences ni `--limit` sans raison.

## Formulaires de gestion (onglet Actions)
| Formulaire | Sert à |
|---|---|
| Profil · Informations générales | pseudo, nom, nationalité, naissance, numéro, bio, autres pseudos, lien Liquipedia |
| Profil · Situation actuelle | rejoindre un jeu, rôle / équipe, inactif, réactivation, départ, catégorie |
| Profil · Historique des équipes | dates, rôles, anciennes équipes ; saisie manuelle ou Liquipedia |
| Palmarès · Saisie manuelle | titres, résultats, distinctions (jeu ou profil) |
| Importer le palmarès et les résultats | Liquipedia : aperçu, sélection, puis Pull Request |
| Profil · Maintenance | fusion, id, doublons, rosters, champ avancé |

Champs ajoutés pour l'import (tous facultatifs) :
- `persons[id].career` : palmarès HORS Gentle Mates, forme d'une ligne de `titles`/`results`/`awards` + `k` (liste) et `g` (jeu). Les résultats Gentle Mates vont uniquement dans `games.json`.
- `persons[id].ext` : équipes autres que Gentle Mates `{g, team, role, start, end}` (`hist` reste réservé à Gentle Mates).
- `persons[id].sources` : provenance `{champ: {u, ret}}`.
- lignes de palmarès : `src` (page lue), `ret` (date de lecture), `to` (organisateur, dates, dotation), `ids` (personnes dont la participation est indiquée par Liquipedia).

Liquipedia : passer uniquement par `scripts/liquipedia.py` (API, limites, cache). Jamais de lecture des pages HTML du site.

## Ne pas casser le site
- Ne pas changer l'ordre de `SCRIPTS` dans `js/boot.js` ni l'ordre des `<link>` CSS.
- Les statuts, états et formats de date ci-dessus sont lus par le code : une valeur inattendue casse l'affichage.
- Les noms de jeux dans `persons.games` / `hist[0]` doivent correspondre exactement à `games.json > games[i][1]`.
- Si une page s'affiche vide : ouvrir la console du navigateur ; l'erreur nomme le fichier JSON fautif.
