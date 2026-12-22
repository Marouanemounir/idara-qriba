# Maquette du tableau de bord (vue nationale)

Écrans de référence pour l'application Streamlit. Ouvrez [maquette.html](maquette.html) dans un navigateur : les onglets passent d'une vue à l'autre, et le bouton « Données et fiabilité » ouvre le panneau des sources.

| Capture | Vue |
|---|---|
| [01_carte_nationale.png](01_carte_nationale.png) | Écran d'accueil : tout le Maroc, 4 chiffres-clés, carte à seuils fixes, calque « prioritaires », 10 communes les plus éloignées |
| [02_carte_region.png](02_carte_region.png) | Même vue avec une région filtrée : écart au Maroc sur chaque chiffre-clé, zoom sur la région, commune sélectionnée |
| [03_classement.png](03_classement.png) | Classement des démarches : barre frais officiels / coût caché, habitants à plus de 1 h, ligne surlignée si coûteuse et pas en ligne |
| [04_simulateur_en_ligne.png](04_simulateur_en_ligne.png) | Simulateur « en ligne » : gain par dossier en premier, volume de dossiers visible, carte du gain par commune |
| [05_simulateur_guichet_mobile.png](05_simulateur_guichet_mobile.png) | Simulateur « guichet mobile », avec le délai d'attente |
| [06_fiche_commune.png](06_fiche_commune.png) | Fiche commune A4 : mini-carte, comparaison avec la province et le Maroc, tableau des 3 démarches |
| [07_donnees_fiabilite.png](07_donnees_fiabilite.png) | Panneau « Données et fiabilité » |

## Règles de lecture appliquées

- **Une question en titre** de chaque vue, et un rappel du périmètre dans la barre de filtres (« Maroc · 1 503 communes »).
- **Une pastille par chiffre** pour son niveau de fiabilité (officiel, calculé, hypothèse, indisponible, exemple), avec l'étiquette au survol. Un seul bandeau signale les données d'exemple.
- **Durées en heures et minutes** (« 3 h 42 ») et seuils de carte fixes : moins de 30 min, 30 min à 1 h, 1 h à 2 h, plus de 2 h.
- **Commune prioritaire** = à plus de 1 h du guichet **et** parmi les 25 % de communes les plus pauvres (taux officiel HCP 2024).

## Ce qui est réel, et ce qui est un exemple

- **Réel :** noms, codes et contours des 1 503 communes, population 2024, pauvreté 2014 et 2024 à l'échelle de la commune, de la province et du pays (HCP), douars, noms des démarches et frais officiels de 2016.
- **Exemple :** temps de trajet, coût par dossier, statut en ligne, score, volume de dossiers et tous les gains simulés. Ils sont tirés par `scripts/make_maquette.py` de la distance à vol d'oiseau jusqu'à la commune la plus peuplée de la province. **Ce ne sont pas des résultats** : cette méthode surestime fortement les trajets dans les grandes provinces du Sud.

Drâa-Tafilalet et Imilchil servent seulement à illustrer un filtre et une sélection. L'application démarre sur tout le Maroc et n'a aucune région codée en dur.

## Charte

Fond `#F6F7F4`, texte `#14201C`, couleur principale `#0F5C4D`, échelle de coût `#F3D9A4` → `#E3A33B` → `#C0601A` → `#8E2F12`. Polices Inter et Space Grotesk. Zones cliquables d'au moins 44 px.

## Régénérer

```powershell
.venv\Scripts\python.exe scripts\make_maquette.py
```

Captures : Edge en mode headless, fenêtre de 1440 px de large, avec l'ancre de la vue (`#carte`, `#carte-region`, `#classement`, `#simulateur`, `#simulateur-mobile`, `#fiche`, `#sources`).
