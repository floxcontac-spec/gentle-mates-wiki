# Gentle Mates Wiki — projet de fans

Site statique, sans build. Contenu dans `data/`, images dans `images/`, code dans `js/` et `css/`. Consignes pour les IA : voir **CLAUDE.md**.

## Mise en ligne (GitHub Pages)
Le site est hébergé uniquement sur GitHub Pages, via le workflow `.github/workflows/deploy.yml`.

- Activation (une seule fois) : Settings → Pages → Source : **GitHub Actions**.
- Chaque fusion sur `main` redéploie le site. On peut aussi le lancer à la main : Actions → *Déploiement GitHub Pages* → **Run workflow**.
- Seuls `index.html`, `css/`, `js/`, `data/` et `images/` sont publiés (hors fichiers internes de `data/`).
- En cas d'échec passager, relancer avec **Re-run all jobs** et consulter [githubstatus.com](https://www.githubstatus.com).

## À configurer une seule fois
1. Settings → Actions → General → *Allow GitHub Actions to create and approve pull requests* (cocher).
2. Settings → Secrets and variables → Actions :
   - **Variable** `LIQUIPEDIA_USER_AGENT` = `GentleMatesWiki/1.0 (contact : votre@email)` (obligatoire pour les photos).
   - **Secret** `PANDASCORE_TOKEN` = clé gratuite créée sur pandascore.co (matchs).
3. `data/sources.json` : passer `matches.pandascore.enabled` à `true` et renseigner le `team_id` PandaScore de chaque section.
4. Facultatif : `feeds.news` / `feeds.videos` dans `data/sources.json`, `donate_url` et `youtube_channel_id` dans `data/site.json`.
