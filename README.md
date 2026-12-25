# Ma télé

Trois addons Nuvio/Stremio statiques (catalogues seulement, aucune source vidéo), recalculés deux fois par jour :

| Addon | Lien |
|---|---|
| Ma télé : Top France films et séries, films à la télé cette semaine | `https://maxndash-sketch.github.io/ma-tele/manifest.json` |
| Accueil Kids : films et dessins animés, recherche limitée à une liste de titres jeunesse | `https://maxndash-sketch.github.io/ma-tele/kids/manifest.json` |
| Accueil Nika : animés dont un épisode vient de sortir, isekai d'abord | `https://maxndash-sketch.github.io/ma-tele/nika/manifest.json` |

- Retirer un titre de Kids : l'ajouter dans `donnees/kids-retirer.txt`.
- `donnees/` garde l'historique hebdomadaire des tops (il fait monter les nouveautés et descendre les titres installés) et la liste des titres enfants.
- État du dernier calcul : `https://maxndash-sketch.github.io/ma-tele/etat.json`.
- Commentaires (« Film le plus vu sur Netflix cette semaine ») : `classements.py`, d'après le top 10 hebdomadaire officiel de Netflix France, les tops du jour des autres plateformes et le classement hebdomadaire JustWatch France.
