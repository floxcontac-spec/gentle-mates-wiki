# Journal des modifications

Règles de tenue : voir `CLAUDE.md`. Heures de Paris.

## État actuel
- Les fichiers des entrées ci-dessous ont été remis à l'utilisateur, qui les ajoute lui-même sur GitHub : vérifier dans le dépôt qu'ils y sont.
- `palmares-auto.yml` et `profils-maj.yml` n'ont **pas encore été testés sur le vrai Liquipedia** (tests unitaires et simulations seulement). Commencer par un essai à blanc.
- Hypothèse à vérifier : les joueurs sont lus dans une colonne « Player » des pages de résultats (Fortnite notamment) ou sur la page du tournoi.
- Les publications automatiques des workflows ne sont pas inscrites dans ce journal : les voir dans l'historique Git.

## Modifications

### 2026-12-27 22:56 — Call of Duty Academy sur PandaScore
- Auteur : Claude
- Modification : identifiants de Gentle Green et Gentle Pink fournis par l'utilisateur. L'Academy passe de Liquipedia à PandaScore.
- Fichiers : `data/sources.json`
- Vérification : validation et tests en local. Pas testé avec la vraie API.

### 2026-12-27 22:51 — Calendrier : PandaScore configuré et tournois Liquipedia
- Auteur : Claude
- Modification : identifiants PandaScore fournis par l'utilisateur (VALORANT, VALORANT GC, Rocket League, Call of Duty). Les autres jeux affichent leurs tournois à venir ou en cours lus sur Liquipedia.
- Fichiers : `data/sources.json`, `scripts/calendrier_liquipedia.py`, `scripts/fetch_matches.py`, `scripts/validate.py`, `scripts/tests/test_calendrier.py`, `.github/workflows/calendrier-liquipedia.yml`, `js/calendar.js`, `js/pages.js`, `CLAUDE.md`
- Vérification : validation, tests et syntaxe JS en local. Pas testé avec le vrai Liquipedia ni sur GitHub ; affichage non vérifié en navigateur.

### 2026-12-27 22:40 — Matchs publiés automatiquement
- Auteur : Claude
- Modification : demande de l'utilisateur (aucune saisie ni validation à la main). Les matchs sont publiés directement, sans Pull Request ; PandaScore activé ; section Call of Duty ajoutée. L'option « derniers résultats » du formulaire est retirée. Il reste à créer le secret `PANDASCORE_TOKEN` et à renseigner les `team_id`.
- Fichiers : `.github/workflows/fetch-matches.yml`, `data/sources.json`, `CLAUDE.md`
- Vérification : validation et tests en local. Pas testé sur GitHub ni avec la vraie API PandaScore.

### 2026-12-27 20:20 — Chiffres clés animés et en-tête des jeux
- Auteur : Claude
- Modification : choix de l'utilisateur (cartes « avec les joueurs » et en-tête « bande verticale »). Image de Phoenix pour VALORANT.
- Fichiers : `js/chiffres.js`, `js/games.js`, `js/pages.js`, `js/boot.js`, `css/home.css`, `css/pages.css`, `data/site.json`, `images/headers/valorant.webp`, `service-worker.js`, `CLAUDE.md`
- Vérification : navigateur local, ordinateur et mobile. Pas testé en ligne.

### 2026-12-27 14:47 — News et vidéos : design « coupe maillot »
- Auteur : Claude
- Modification : design B choisi par l'utilisateur ; cartes de même taille ; flèches et balayage calés sur les cartes.
- Fichiers : `css/home.css`, `js/gallery.js`, `js/pages.js`
- Vérification : validation et navigateur local en trois largeurs. Pas testé sur téléphone réel ni en ligne.

### 2026-12-27 01:53 — Fil d'Ariane, logos d'équipes, jeux arrêtés, jeux de l'accueil
- Auteur : Claude
- Modification : demande de l'utilisateur. Fil d'Ariane retiré ; logos des anciennes équipes via `data/equipes.json` ; dernier roster affiché sur LoL et CS2 ; Call of Duty à la place de Game Changers sur l'accueil.
- Fichiers : `js/core.js`, `js/players.js`, `js/games.js`, `js/pages.js`, `js/boot.js`, `css/players.css`, `data/equipes.json`, `service-worker.js`, `CLAUDE.md`
- Vérification : validation et pages dans un navigateur local. Pas testé en ligne.

### 2026-12-27 00:41 — Logo du wiki : écran de chargement, favicon et PWA
- Auteur : Claude
- Modification : demande de l'utilisateur. Cœur du logo déplacé sur le premier i ; écran de chargement ; favicon ; installation sur l'écran d'accueil et mode hors connexion.
- Fichiers : `index.html`, `manifest.json`, `service-worker.js`, `images/app/`, `.github/workflows/deploy.yml`, `CLAUDE.md`
- Vérification : en local, sous un sous-chemin, avec coupure réseau. Pas testé sur iPhone ni en ligne.

### 2026-12-26 14:09 — Validation plus rapide
- Auteur : Claude
- Modification : demande de l'utilisateur. Tests lancés en parallèle, seulement si `scripts/` ou les workflows changent ; suppression de l'installation de Node (déjà présent).
- Fichiers : `.github/workflows/validate.yml`, `scripts/run_tests.py`
- Vérification : les 93 tests passent avec le nouveau lanceur, en local. Durée sur GitHub non mesurée.

### 2026-12-26 13:44 — Récapitulatif du formulaire « Une de l'accueil »
- Auteur : Claude
- Modification : problème signalé (aucun changement visible). La page du lancement affiche le choix reçu et enregistré.
- Fichiers : `scripts/une.py`
- Vérification : affichage et formulaire simulés en local, sans défaut trouvé. Cause sur le site en ligne non identifiée.

### 2026-12-26 12:56 — Photos de Nami et MarineLord, victoires Fortnite, relance du déploiement
- Auteur : Claude
- Modification : demande de l'utilisateur. Photos officielles pour la une ; une victoire Fortnite n'affiche que les vainqueurs encore au roster ; « Une de l'accueil » crée un commit à chaque lancement, même sans changement.
- Fichiers : `images/players/nami-2.webp`, `images/players/marinelord-2.webp`, `data/site.json`, `js/hero.js`, `.github/workflows/une.yml`
- Vérification : validation et captures en local. La cause de l'échec de déploiement avec `mixte-zen` n'est pas confirmée.

### 2026-12-26 12:50 — Corrections de la une
- Auteur : Claude
- Modification : demande de l'utilisateur. Grisé plus léger, joueurs descendus jusqu'en bas, cheveux sans effet miroir, MarineLord retourné, 5 joueurs maximum (Fortnite global retiré), nouvelle photo de Diamondcon imposée à la une, déploiement avec second essai.
- Fichiers : `js/hero.js`, `css/home.css`, `scripts/hero_images.py`, `scripts/une.py`, `data/site.json`, `.github/workflows/une.yml`, `.github/workflows/deploy.yml`
- Vérification : validation, tests et captures en local. La correction du déploiement n'est pas vérifiée sur GitHub.

### 2026-12-26 00:19 — Formulaire « Une de l'accueil »
- Auteur : Claude
- Modification : demande de l'utilisateur. Formulaire pour choisir le tableau ou des joueurs, avec simulation de victoire (mention « simulation », fin à minuit).
- Fichiers : `.github/workflows/une.yml`, `scripts/une.py`, `js/hero.js`, `CLAUDE.md`
- Vérification : script et affichage testés en local, validation. Le workflow n'a pas été lancé sur GitHub.

### 2026-12-26 00:05 — Une de l'accueil : rotation des rosters et champions
- Auteur : Claude
- Modification : demande et maquettes de l'utilisateur. Kurama n'est plus à la une. Un tableau différent chaque jour ; après un titre S ou A, l'équipe (ou le seul joueur en AoE / jeux de combat) est affichée 3 jours avec « Champion(s) ». Photos recadrées et contours créés au déploiement. Nouvelles photos de Rax et Diamondcon.
- Fichiers : `js/hero.js`, `js/pages.js`, `js/boot.js`, `css/home.css`, `data/site.json`, `data/persons.json`, `images/players/rax-2.webp`, `images/players/diamondcon-2.webp`, `scripts/hero_images.py`, `scripts/validate.py`, `.github/workflows/deploy.yml`, `.gitignore`, `CLAUDE.md`
- Vérification : validation, 93 tests, tous les tableaux, survol, clic et largeur mobile dans un navigateur local. Le déploiement GitHub n'a pas été testé. Les deux recrues jeux de combat ne sont pas dans les données.

### 2026-12-25 22:52 — Logos des sponsors
- Auteur : Claude
- Modification : logos en PNG transparent sur un fond sombre commun, logos foncés passés en blanc, fond bleu de Bitstack retiré. Visa et Logitech G refaits en haute définition depuis le paquet npm simple-icons (Visa sans la mention « Premier »). SCUF, Volvic Juicy et Lofi Girl restent en basse définition : fichiers à obtenir.
- Fichiers : `images/logos/sponsors/*.png`, `data/logos.json`, `css/pages.css`
- Vérification : validation et capture de la page dans un navigateur. Les anciens `.webp` ne sont plus utilisés.

### 2026-12-25 21:45 — Règles Call of Duty (04/12/2024) et cofondateurs
- Auteur : Claude
- Modification : demande de l'utilisateur. Suppression des données Call of Duty antérieures au 04/12/2024 liées aux Guerrillas ; brawks, gotaga et squeezie ne sont plus joueurs Rocket League (staff « Cofondateur »). Les données sont nettoyées par le workflow `regles.yml`, à lancer une fois. Conservés : l'équipe « Gentle Mates » 2024 et les passages des joueurs dans d'autres équipes (à confirmer).
- Fichiers : `scripts/regles.py`, `scripts/lib.py`, `scripts/import_liquipedia.py`, `scripts/tests/test_regles.py`, `.github/workflows/regles.yml`, `CLAUDE.md`
- Vérification : 93 tests et essai sur une copie des données du zip ; pas encore appliqué au dépôt.

### 2026-12-25 20:38 — Validation en échec (tests liés à la fiche Boaster)
- Auteur : Claude
- Modification : les tests d'import utilisaient la vraie fiche `boaster` et le vrai palmarès VALORANT ; toute mise à jour de ces données les faisait échouer. Ils créent maintenant leur propre fiche d'essai dans une copie temporaire.
- Fichiers : `scripts/tests/test_liquipedia_import.py`, `scripts/tests/test_profils_maj.py`
- Vérification : 90 tests sur les données du zip, avec Boaster mis à jour, puis avec toutes les fiches remplies. Pas vérifié sur les données actuelles du dépôt.

### 2026-12-25 01:00 — Page Call of Duty Academy du site officiel
- Auteur : Claude
- Modification : ajout de `call-of-duty-academy` aux pages de gentlemates.com lues par le script des photos officielles (page signalée par l'utilisateur).
- Fichiers : `scripts/fetch_official_photos.py`
- Vérification : tests unitaires ; page officielle non ouverte.

### 2026-12-24 23:13 — Ajout du jeu Call of Duty Academy
- Auteur : Claude
- Modification : nouveau jeu avec Gentle Green et Gentle Pink (8 joueurs, 2 coachs ; Diamondcon et Denza réutilisés), logos, un bloc par équipe, résultats dont ceux d'avant l'annonce, adaptation des mises à jour automatiques. Retiré de leurs fiches : les équipes provisoires listées comme « autres équipes ».
- Fichiers : `data/games.json`, `data/persons.json`, `data/logos.json`, `images/other/gentle-green.webp`, `images/other/gentle-pink.webp`, `js/games.js`, `js/players.js`, `scripts/liquipedia.py`, `scripts/import_liquipedia.py`, `scripts/palmares_auto.py`, `scripts/profils_maj.py`, `scripts/tests/test_profils_maj.py`, six workflows, `CLAUDE.md`
- Vérification : 90 tests, validation, page affichée dans un navigateur. Pages Liquipedia non lues directement (bloquées) : données issues d'extraits de recherche. Manquent : noms réels de Flames, Gwinn, Xotic ; Cups 3 et 4 de Pink. Exclu : « U18 Season 9 Kickoff » (à confirmer).

### 2026-12-24 13:12 — Correction de KeyError « career »
- Auteur : Claude
- Modification : la correction d'une distinction présente dans `games.json` visait la liste `career` de la fiche (plantage si la fiche n'en a pas, mauvaise ligne sinon). Elle vise maintenant `games.json`. Une erreur sur une fiche n'arrête plus les autres. Les publications faites avant ce correctif restent à vérifier (lignes `career` hors distinctions contenant un champ `a`, ou liens et niveau inattendus).
- Fichiers : `scripts/import_liquipedia.py`, `scripts/profils_maj.py`, `scripts/tests/test_profils_maj.py`
- Vérification : test reproduisant le cas ; pas testé sur GitHub.

### 2026-12-24 13:09 — Résumé GitHub trop volumineux
- Auteur : Claude
- Modification : erreur « GITHUB_STEP_SUMMARY upload aborted » (1498 Ko). Résumé limité à 900 Ko, texte de Pull Request à 60 000 caractères ; la mise à jour des fiches s'arrête à 600 Ko de résumé et lance elle-même une nouvelle exécution pour la suite. « continuer » accepte aussi de seuls cas douteux en attente. La cause exacte de l'exécution en échec n'est pas confirmée (journal non fourni).
- Fichiers : `scripts/import_liquipedia.py`, `scripts/profils_maj.py`, `scripts/tests/test_profils_maj.py`, `.github/workflows/profils-maj.yml`
- Vérification : tests unitaires ; pas testé sur GitHub.

### 2026-12-24 02:50 — Journal des modifications
- Auteur : Claude
- Modification : création de ce journal et ajout dans `CLAUDE.md` de l'obligation de le tenir, pour qu'une autre IA puisse prendre le relais.
- Fichiers : `JOURNAL.md` (nouveau), `CLAUDE.md`
- Vérification : relecture ; aucun code modifié.

### 2026-12-24 02:27 — Choix des jeux
- Auteur : Claude
- Modification : champ « jeux » (séparés par des virgules, vide = tous) pour les deux mises à jour automatiques.
- Fichiers : `scripts/palmares_auto.py`, `scripts/profils_maj.py`, `scripts/tests/test_profils_maj.py`, `.github/workflows/palmares-auto.yml`, `.github/workflows/profils-maj.yml`
- Vérification : 87 tests réussis, simulation avec de fausses pages.

### 2026-12-24 02:21 — Mise à jour complète des fiches
- Auteur : Claude
- Modification : passage sur toutes les fiches depuis Liquipedia, lancement immédiat ou à une heure choisie, traitement par lots, biographie rédigée à partir des données, cas douteux en Pull Request. Le script a été retouché à l’entrée suivante (choix des jeux).
- Fichiers : `scripts/profils_maj.py`, `scripts/profils_file.json`, `scripts/tests/test_profils_maj.py`, `.github/workflows/profils-maj.yml`, `CLAUDE.md`
- Vérification : tests et simulation sur les 155 fiches avec de fausses pages.

### 2026-12-24 02:09 — Palmarès automatique quotidien
- Auteur : Claude
- Modification : mise à jour chaque jour à 3 h 17 ou à la main, date de départ réglable, publication directe sauf cas douteux (Pull Request), ajout des joueurs des tournois.
- Fichiers : `scripts/palmares_auto.py`, `scripts/import_liquipedia.py`, `scripts/liquipedia.py`, `data/sources.json`, `scripts/tests/test_palmares_auto.py`, `.github/workflows/palmares-auto.yml`, `CLAUDE.md`
- Vérification : tests et simulation avec de fausses pages.
