# Essais de la page d'installation et du serveur des conseils

Faux compte Nuvio, faux stockage Cloudflare, adresses et clés inventées : aucun appel au vrai Nuvio.

```sh
cd essais && mkdir -p donnees/base donnees/kids donnees/nika
for f in base/base.bin accueil.json kids/accueil.json kids/index.json nika/manifest.json; do curl -s -o donnees/$f https://maxndash-sketch.github.io/ma-tele/$f; done
npm i playwright          # ou PLAYWRIGHT=/chemin/vers/playwright/index.js ; Chrome attendu dans /usr/bin/google-chrome
node installation.mjs     # parcours normal, deux fois
node pannes.mjs           # erreurs au milieu, session expirée, double clic
node cas-limites.mjs      # sauvegarde refusée, profil ajouté entre-temps, réglages, profil enfant
node restauration.mjs     # panne, relance, puis retour à la première sauvegarde
```

`HTML=` et `W=` permettent d'essayer une autre page ou un autre serveur (par exemple la version compacte de Cloudflare).

`node serveur.mjs` essaie l'installation faite par le serveur lui-même : essai à blanc, installation, pannes, retour en arrière, copies qui suivent leur modèle, collections mises à jour, influence des proches.

`serveurs/` contient la version compacte de chaque serveur, celle qui est mise en place chez Cloudflare :
`npx esbuild nuvio-perso.js --minify --charset=utf8 --format=esm --outfile=serveurs/nuvio-perso.js`

Sans accès au site, `node base-fausse.mjs` crée dans `donnees/` une petite base inventée : `node serveur.mjs` tourne alors en entier hors ligne (120 contrôles).

`python3 essais/base.py` (après `essais/generer.py`) vérifie le drapeau « animé » de la base.

`python3 essais/generer.py` fait tourner tout le calcul des listes avec des titres inventés, sans réseau : à lancer avant chaque envoi qui touche aux programmes Python.
