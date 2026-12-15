# Gentle Mates Wiki — projet de fans

Site statique, sans build. Contenu dans `data/`, images dans `images/`, code dans `js/` et `css/`. Consignes pour les IA : voir **CLAUDE.md**.

## Mise en ligne (gratuit)
**GitHub Pages** : créer le dépôt, pousser ce dossier sur `main`, Settings → Pages → Source : *GitHub Actions*. Le workflow `deploy.yml` publie à chaque fusion.
**Cloudflare Pages** : connecter le dépôt, *build command* vide, *output directory* `/`. Le fichier `_headers` règle le cache.

## À configurer une seule fois
1. Settings → Actions → General → *Allow GitHub Actions to create and approve pull requests* (cocher).
2. Settings → Secrets and variables → Actions :
   - **Variable** `LIQUIPEDIA_USER_AGENT` = `GentleMatesWiki/1.0 (contact : votre@email)` (obligatoire pour les photos).
   - **Secret** `PANDASCORE_TOKEN` = clé gratuite créée sur pandascore.co (matchs).
3. `data/sources.json` : passer `matches.pandascore.enabled` à `true` et renseigner le `team_id` PandaScore de chaque section.
4. Facultatif : `feeds.news` / `feeds.videos` dans `data/sources.json`, `donate_url` et `youtube_channel_id` dans `data/site.json`.
