Run ARGS=(--game "$IN_GAME")
  ARGS=(--game "$IN_GAME")
  [ "$IN_OFFICIAL" = "true" ] && ARGS+=(--official)
  [ "$IN_APPLY" = "true" ] && ARGS+=(--apply)
  [ "$IN_DEP" = "true" ] && ARGS+=(--departures)
  [ -n "$IN_LEAVE" ] && ARGS+=(--leave-date "$IN_LEAVE")
  [ -n "$IN_ACCEPT" ] && ARGS+=(--accept "$IN_ACCEPT")
  python3 scripts/update_roster.py "$IN_URL" "${ARGS[@]}"
  shell: /usr/bin/bash -e {0}
  env:
    pythonLocation: /opt/hostedtoolcache/Python/3.12.16/x64
    PKG_CONFIG_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib/pkgconfig
    Python_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
    Python2_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
    Python3_ROOT_DIR: /opt/hostedtoolcache/Python/3.12.16/x64
    LD_LIBRARY_PATH: /opt/hostedtoolcache/Python/3.12.16/x64/lib
    LIQUIPEDIA_USER_AGENT: GentleMatesWiki/1.0 (contact: flox.contac@gmail.com)
    IN_URL: https://liquipedia.net/tft/Gentle_Mates
    IN_GAME: teamfight-tactics
    IN_OFFICIAL: true
    IN_APPLY: true
    IN_DEP: true
    IN_LEAVE: 
    IN_ACCEPT: 
Liquipedia — Gentle Mates : 0 membre(s) actuel(s) :
Aucun joueur lu sur la page Liquipedia : rien n'est modifié (structure non comprise). Envoyer l'adresse pour adaptation.
Error: Process completed with exit code 1
