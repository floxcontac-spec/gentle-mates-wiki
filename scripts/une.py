name: Une de l'accueil
on:
  workflow_dispatch:
    inputs:
      tableau:
        description: Qui afficher (« automatique » = rotation normale)
        type: choice
        default: automatique
        options: [automatique, valorant, game-changers, rocket-league, fortnite-1, fortnite-2, call-of-duty, warzone, gentle-green, gentle-pink, tft, wawa-marinelord, mixte-zen, mixte-tft]
      joueurs:
        description: "Ou des joueurs précis, 5 max (ex : zen, pollo, nami). Remplace la liste."
        type: string
      victoire:
        description: Simulation victoire (s'arrête ce soir à minuit)
        type: boolean
        default: false
permissions:
  contents: write
  actions: write
jobs:
  une:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { ref: main }
      - name: Changer la une
        env:
          TABLEAU: ${{ inputs.tableau }}
          JOUEURS: ${{ inputs.joueurs }}
          VICTOIRE: ${{ inputs.victoire }}
        run: python3 scripts/une.py && python3 scripts/validate.py
      - name: Publier
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add data/site.json
          git commit --allow-empty -m "Une de l'accueil"
          # une commande par ligne : si l'envoi échoue, le lancement doit s'afficher en erreur
          git pull --rebase origin main
          git push origin HEAD:main
          gh workflow run deploy.yml --ref main
