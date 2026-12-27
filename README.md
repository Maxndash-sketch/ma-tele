# Ma télé

Trois addons Nuvio/Stremio statiques (catalogues seulement, aucune source vidéo), recalculés trois fois par jour :

| Addon | Lien |
|---|---|
| Ma télé : Top France films et séries, films à la télé cette semaine, plateformes des chaînes (TF1+, M6+, france.tv, Arte) | `https://maxndash-sketch.github.io/ma-tele/manifest.json` |
| Accueil Kids : films et dessins animés pour enfants | `https://maxndash-sketch.github.io/ma-tele/kids/manifest.json` |
| Accueil Nika : animés dont un épisode vient de sortir, isekai d'abord | `https://maxndash-sketch.github.io/ma-tele/nika/manifest.json` |

- Retirer un titre de Kids : l'ajouter dans `donnees/kids-retirer.txt`. En ajouter un que le filtre écarte à tort : `donnees/kids-ajouter.txt`.
- **Un titre, un seul endroit** : aucune répétition entre les lignes d'un même accueil ; sur Nika, un titre rangé dans une case n'est pas non plus dans une ligne. `controle.py` compte les doublons dans le journal.
- Collections Kids (`kids.py`), une case par thème ou par service ; dans une collection, un titre n'est que dans une seule case :
  - « Mes mondes préférés » : treize thèmes écrits dans `donnees/kids-mondes.txt` (une ligne par titre, modifiable à la main). Les suites des sagas y entrent seules ; un titre introuvable en France est mis de côté tout seul. Soixante titres au plus.
  - « Mes univers » : toute la filmographie d'un studio, d'après Wikidata relu chaque semaine (`donnees/kids-studios.json`), complétée ou corrigée dans `donnees/kids-mondes.txt`.
  - « Mes chaînes » : les titres les plus suivis de chaque service, recalculés à chaque passage. Titres à ne jamais y montrer : section `[chaines]` du même fichier.
  - « Pour les grands » : `donnees/kids-grands.txt`.
  - Chaque affiche porte ses plateformes, un résumé court et une grande image, lus soixante par soixante sur JustWatch grâce à `donnees/kids-numeros.json`. En cas de panne, la version en ligne sert de secours.
  - Couvertures et animations : `images/kids/`, dessinées par `outils/images-kids.py`.
  - Les anciennes cases de héros (Toy Story, Madagascar, L'Âge de glace, Shrek, Harry Potter) restent publiées pour les télés qui affichent encore l'ancienne collection : `ANCIENNES` dans `kids.py`, à retirer ensuite.
- `donnees/` garde l'historique hebdomadaire des tops (il fait monter les nouveautés et descendre les titres installés) et la liste des titres enfants.
- État du dernier calcul : `https://maxndash-sketch.github.io/ma-tele/etat.json`.
- Commentaires (« Film le plus vu sur Netflix cette semaine ») : `classements.py`, d'après le top 10 hebdomadaire officiel de Netflix France, les tops du jour des autres plateformes et le classement hebdomadaire JustWatch France.
- Ligne « Sur TF1+, M6+, france.tv et Arte » : `chaines.py`, d'après les tops du jour par service ([fp-crawler](https://github.com/0xConstant1/fp-crawler), copie des tops FlixPatrol) et les tendances JustWatch de chaque service. Elle privilégie la création française et ne répète pas les lignes Top France.
- Ligne « Nouveau sur tes plateformes » et listes « Bientôt retirés » : `nouveautes.py`, d'après la liste quotidienne des arrivées de JustWatch France. Chaque titre indique sa plateforme, sa date d'arrivée et, quand la plateforme la communique (Prime Video, Disney+, HBO Max, france.tv, Arte), sa date de fin. Une série n'est annoncée comme bientôt retirée que si toutes ses saisons partent.
- `cinema.py` : la case « Ciné à la maison », films passés en salle et déjà visibles chez soi en France (location, achat ou abonnement, d'après JustWatch). Les précommandes sont écartées.
- `donnees/enfant-plus.txt` : titres choisis à la main pour les cases d'un profil partagé avec un enfant (`famille.py`). Un titre peut y être dans plusieurs cases, contrairement à Kids.
- Âge de départ des titres pour enfants : `niveau()` dans `kids.py`, d'après la classification américaine (la seule qui sépare les tout-petits), corrigé à la main dans `donnees/kids-ages.txt`. Sert à la collection Kids « Selon l'âge » et au profil partagé avec un enfant (`kids/ages.json`).
- Collection « univers » (dragons et royaumes, fantastique tout neuf, trash et gore, comédies horrifiques, comédies, pépites) : `univers.py`. Titres choisis dans `donnees/univers.txt`, complétés par les recommandations de JustWatch, les sous-genres de Wikidata et les sorties récentes. Images : `outils/images-univers.py`.
- Listes « c-… » de `nuvio-perso.js` : « Ciné à la maison », « Replay des chaînes » et les cases de l'enfant passent par le serveur, qui les classe pour chaque profil (goûts, déjà vus) à partir des listes publiées ici.
- `gouts.py` : base publique de ressemblances entre environ 2 200 animés (genres, thèmes, recommandations AniList), dans `nika/gouts.json` et `nika/fiches.json`. Aucune donnée personnelle. `nika/fiches.bin` et `nika/listes.bin` regroupent les mêmes fiches et les mêmes listes pour que `nika-perso.js` les recopie sans les décoder.
- `nika-perso.js` : petit serveur Cloudflare privé qui lit l'historique du profil Nika, retire ce qui est terminé et classe le reste par ressemblance puis par date. L'historique et la connexion restent dans le compte Cloudflare (espace KV lié sous le nom `K`), jamais dans ce dépôt. Déclencheur : `8,10,12,14 */3 * * *`.
- La liste Kids (environ 2 900 titres : dessins animés familiaux, films familiaux tous publics) est refaite chaque jour ; `kids/index.json` la publie en un seul fichier, et `kids/recherche.bin` la même liste déjà préparée pour le serveur de recherche.
- `controle.py` vérifie chaque calcul avant publication. S'il trouve un titre adulte dans la recherche Kids, ou une case Kids de moins de douze titres, avec un doublon, un titre hors liste ou un titre retiré, rien n'est publié et GitHub envoie un courriel ; même chose si une source reste en panne deux calculs de suite.
- `recherche-kids.js` : la recherche Kids, un petit serveur Cloudflare gratuit. Elle accepte les fautes de frappe et ne cherche que dans `kids/recherche.bin` (ou `kids/index.json` si ce fichier manque). Les règles de découpage des mots sont écrites deux fois, à l'identique : `norm`, `mots`, `son` ici, `norm_js`, `mots_js`, `son_js` dans `kids.py`. Le code en ligne se modifie dans le tableau de bord Cloudflare (Workers → recherche-kids → Edit code).
- Le même serveur répond aussi sous `/nika` : recherche « animés seulement » pour le profil Nika, dans `nika/recherche.bin` (environ 5 000 séries et films, écrits par `animes.py` d'après AniList, Fribb/anime-lists, JustWatch et Wikidata). Les deux listes ne se mélangent jamais : fichiers, mémoire et numéros de format séparés, vérifiés par `essais/recherche.mjs`. Un animé que le rapprochement automatique manque : `donnees/nika-liens.txt`.
- `genres.py` : cases « Par genre » (13 genres), d'après JustWatch et les genres officiels d'IMDb. Un titre n'est que dans un seul genre.
- `base.py` : base publique de ressemblances entre environ 16 600 films et séries, refaite chaque lundi (`base/base.bin`). Aucune donnée personnelle.
- `nuvio-perso.js` : serveur Cloudflare privé des conseils « Pour toi » et « Parce que tu as vu… », par profil. L'historique et la connexion restent dans le compte Cloudflare. Déclencheur : `*/30 * * * *`.
- `installer.html` : page servie par ce serveur pour copier une configuration d'un profil ou d'un compte à l'autre.

## Sélection du jour

`outils/choisir.py` vérifie les titres proposés chaque jour par Claude (trouvés, visibles en France, ni vus ni déjà proposés, catalogue enfants seulement pour Kids). Les choix et les historiques restent dans l'espace privé du serveur, jamais ici.
