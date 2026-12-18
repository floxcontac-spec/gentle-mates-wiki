# Gentle Mates Wiki — projet de fans

Site statique, sans build. Contenu dans `data/`, images dans `images/`, code dans `js/` et `css/`. Consignes pour les IA : voir **CLAUDE.md**.

## Mise en ligne (Cloudflare Workers + Static Assets, gratuit)
Le dépôt est prêt : `wrangler.jsonc` publie la racine du projet et `.assetsignore` en exclut tout ce qui n'est pas public (scripts, workflows, documentation, données internes).
Dans Cloudflare : Workers & Pages → Create → connecter le dépôt GitHub, *Build command* vide, *Deploy command* `npx wrangler deploy`. Le nom du Worker doit être `gentle-mates-wiki` (ou modifier `name` dans `wrangler.jsonc`).
Chaque fusion sur `main` redéploie le site. Les branches et Pull Requests reçoivent une URL de prévisualisation.
Accès restreint : Cloudflare Access (voir les instructions fournies avec la migration).
Alternative GitHub Pages : lancer à la main le workflow `deploy.yml`.

## À configurer une seule fois
1. Settings → Actions → General → *Allow GitHub Actions to create and approve pull requests* (cocher).
2. Settings → Secrets and variables → Actions :
   - **Variable** `LIQUIPEDIA_USER_AGENT` = `GentleMatesWiki/1.0 (contact : votre@email)` (obligatoire pour les photos).
   - **Secret** `PANDASCORE_TOKEN` = clé gratuite créée sur pandascore.co (matchs).
3. `data/sources.json` : passer `matches.pandascore.enabled` à `true` et renseigner le `team_id` PandaScore de chaque section.
4. Facultatif : `feeds.news` / `feeds.videos` dans `data/sources.json`, `donate_url` et `youtube_channel_id` dans `data/site.json`.
