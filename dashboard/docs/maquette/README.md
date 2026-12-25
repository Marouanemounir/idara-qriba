# Maquette interactive du tableau de bord

Ouvrez [maquette.html](maquette.html) dans un navigateur. C'est un fichier autonome : les 1 503 communes, leurs contours et les guichets sont intégrés, et tous les calculs se font dans la page.

## Ce qui fonctionne

- **Filtres partagés** Région → Province ou préfecture → Démarche sur les quatre vues, chargés depuis les données. Ils sont conservés d'une vue à l'autre et dans l'adresse de la page (un lien copié rouvre le même état). Bouton « Réinitialiser ».
- **Périmètre actif** toujours affiché : « Maroc · 1 503 communes · 36,8 M hab. », ou la région ou la province choisie.
- **Carte** : 4 chiffres-clés, couverture du calcul, bascule temps / coût / habitants à plus de 1 h, légende à seuils fixes, zoom sur le filtre, calques prioritaires / guichets / population / pauvreté, 10 communes les plus éloignées, résumé de la commune cliquée et lien vers sa fiche.
- **Classement** : tri sur chaque colonne, recherche, export CSV, frais officiels distincts du coût d'accès, lignes surlignées si coûteuses et pas en ligne. « Simuler » ouvre le simulateur sur la démarche, avec les filtres actifs.
- **Simulateur** : en ligne, guichet mobile (avec le délai d'attente), relais de proximité. Gain par dossier en tête, avant / après, gains annuels, carte du gain, communes qui gagnent le plus. Taux d'usage et dossiers par an visibles, le reste dans « Hypothèses avancées ». Tout se recalcule à chaque changement.
- **Fiche commune** : toutes les communes du Maroc via la liste de choix, mini-carte, guichet compétent, temps, coût, population, pauvreté comparée à la province et au pays, 3 démarches les plus coûteuses. Format A4, imprimable en PDF.
- **Données et fiabilité** : statuts, méthodes et seuils, sources et limites connues.

## Captures

| Capture | Adresse |
|---|---|
| [01_carte_nationale.png](01_carte_nationale.png) | `#carte` |
| [02_carte_region.png](02_carte_region.png) | `#carte?r=8&c=83631507` |
| [03_classement.png](03_classement.png) | `#classement` |
| [04_simulateur_en_ligne.png](04_simulateur_en_ligne.png) | `#simulateur` |
| [05_simulateur_guichet_mobile.png](05_simulateur_guichet_mobile.png) | `#simulateur?sc=guichet_mobile` |
| [06_fiche_commune.png](06_fiche_commune.png) | `#fiche?r=8&c=83631507` |
| [07_donnees_fiabilite.png](07_donnees_fiabilite.png) | `#carte?src=1` |

Drâa-Tafilalet et Imilchil servent seulement à illustrer un filtre et une sélection.

## Ce qui est réel, et ce qui est un exemple

- **Réel :** noms, codes et contours des 1 503 communes, population 2024, pauvreté 2014 et 2024 à l'échelle de la commune, de la province et du pays (HCP), douars, guichets du Géoportail 2022, noms des démarches et frais officiels de 2016.
- **Exemple :** temps de trajet, coût d'accès, statut en ligne, score, volume de dossiers et gains simulés. Le trajet est la distance à vol d'oiseau jusqu'au guichet du bon type le plus proche, × 1,35 pour la route, à 45 km/h, plus 10 min d'accès. **Ce ne sont pas des résultats** ; le moteur de calcul les remplacera.

## Charte

Fond `#F6F7F4`, texte `#14201C`, couleur principale `#0F5C4D`, échelle de coût `#F3D9A4` → `#E3A33B` → `#C0601A` → `#8E2F12`. Polices Inter et Space Grotesk (chargées en ligne, sinon police système). Zones cliquables d'au moins 44 px.

## Régénérer

```powershell
.venv\Scripts\python.exe scripts\make_maquette.py
```

Le gabarit est `maquette_template.html` ; le script y intègre les données de `data/processed/`. Captures : Edge en mode headless, fenêtre de 1440 px de large, avec les adresses du tableau ci-dessus.
