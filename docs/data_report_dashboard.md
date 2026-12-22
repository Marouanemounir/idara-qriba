# Rapport données — tableau de bord Idara Qriba

*Préparé le 21 décembre 2026, mis à jour le 22 décembre 2026, couverture nationale (12 régions, 75 provinces et préfectures, 1 503 communes).*

## Résumé

1. **Référentiel complet** : 1 503 communes HCP (RGPH 2024), 12 régions, 75 provinces. La population totale égale exactement le chiffre national (36 828 330).
2. **Coordonnées** : 1 496 communes sur 1 503 sont localisées (99,5 %), dont 1 488 avec leur contour OpenStreetMap. 7 communes n'ont pas de coordonnées.
3. **Contours** : `communes.geojson` (0,9 Mo) contient 1 488 communes et permet une carte colorée, en plus des bulles.
4. **Pauvreté** : un taux 2024 et 2014 pour les 1 503 communes. Il est officiel pour 1 498 communes, et calculé pour 5 grandes villes publiées seulement par arrondissement.
5. **Validées à la main** : les 11 communes appariées par un nom approché ont été vérifiées le 22 décembre 2026 et acceptées. Les décisions et leurs motifs sont dans `data/manual/communes_validees.csv`. Il ne reste aucune commune « à valider ».
6. **Régions les moins bien couvertes** : Tanger-Tétouan-Al Hoceima (3 communes sans coordonnées), Rabat-Salé-Kénitra (2), puis Casablanca-Settat et l'Oriental (1 chacune).
7. **Guichets** : le Géoportail de 2022 compte 17 477 points géolocalisés. Seuls 6 018 sont des guichets publics, et leur type (commune, police, tribunal…) est déduit de mots-clés **provisoires**. 616 communes, soit 6,3 millions d'habitants, n'ont aucun guichet public **dans ce fichier**. Cela ne veut pas dire qu'elles n'en ont pas sur le terrain : le fichier date de 2022 et il est incomplet (par exemple, toute commune a un siège, mais seules 614 communes ont un bureau de commune recensé).
8. **Watiqa 2024** : 1 131 communes sur 1 181 appariées avec certitude, couvrant 55 527 des 56 865 demandes traitées. 50 lignes restent à valider ou ne sont pas appariées.
9. **Démarches** : la liste Idarati du 28/10/2025 (2 471 démarches, en arabe) est la liste courante. 1 923 sont gratuites, et 201 ont plusieurs montants, donc aucun montant unique.
10. **Pour la carte** : les bulles et le choroplèthe sont possibles partout. Les temps de trajet restent à calculer (Marouane). L'absence d'un guichet dans le fichier ne prouve pas son absence sur le terrain, donc il faut afficher « données de guichets incomplètes ».

## Ce qui est utilisable

| Table | Lignes | Contenu clé | Fiabilité |
|---|---|---|---|
| `communes.parquet` | 1 503 | code HCP, noms FR/AR, province, région, population, ménages, pauvreté 2014 et 2024, lat/lon, douars | Population **officiel** ; pauvreté **officiel**, ou **calculé** pour 5 villes ; coordonnées **calculé**, ou **indisponible** pour 7 communes |
| `communes.geojson` | 1 487 | contours simplifiés (tolérance d'environ 400 m), propriété `code` | OSM (ODbL) |
| `guichets.parquet` | 31 468 | 17 477 points géolocalisés (Géoportail 2022) et 13 972 adresses sans coordonnées | Type **provisoire** |
| `demarches.parquet` | 4 085 | Idarati 2025 (`liste_courante=True`) et listes 2016 FR/AR | Frais bruts **officiel**, frais en DH **calculé** |
| `watiqa.parquet` | 1 181 | demandes traitées en 2024 par commune | Nombre **officiel**, rattachement **calculé** ou **hypothèse** |

**Bonus disponible** : la base des douars du HCP (octobre 2025) est rattachée à 1 199 communes rurales, soit 31 222 douars sur 33 189. On y trouve, par commune, le nombre de douars et la part de douars dispersés. Cela mesure directement la dispersion de l'habitat, sans coordonnées de douars.

## Ce qui est cassé ou incomplet

- **7 communes sans coordonnées** : Sebt Azzinate, Ain Lahsan, Dar Bni Karrich, Bsara, Souk El Arbaa, El Ganzra et Ras El Ain Chaouia. Des candidats OpenStreetMap figurent dans `docs/communes_a_valider.csv`, par exemple « Souk el Arbaa du Gharb » ou « El Kansera ». Pour les placer, ajoutez une ligne par commune dans `data/manual/communes_validees.csv`, puis relancez `build_communes.py`.
- **HDX COD-AB** (CC BY-IGO) : contours jusqu'aux provinces seulement, et sans les provinces du Sud (10 régions, 69 provinces). **Non utilisé.**
- **Pas de contours officiels des communes** trouvés sur data.gov.ma ni sur hcp.ma. Les contours viennent d'OpenStreetMap (ODbL), dont le découpage peut différer légèrement de celui du HCP.
- **Guichets** : 2 479 points géolocalisés ne sont pas classés. Les bureaux de commune ne couvrent que 652 communes, alors que chaque commune a un siège. La liste « adresses des administrations » n'a pas de coordonnées.
- **Watiqa** : le fichier ne donne que le nom de la commune, sans province. 12 noms sont ambigus, car ils existent dans plusieurs provinces, et 21 ne sont pas appariés (par exemple Inzegane ou Marmouch).
- **Frais** : 274 démarches Idarati ont plusieurs montants ou un texte sans chiffre ; aucun montant n'est déduit pour elles.
- **Base des douars** : 78 couples province et commune restent non appariés. Il n'y a pas de coordonnées de douars.
- **Overpass API** : refus (406), puis saturation (502). L'extrait Geofabrik l'a remplacé.

## Conséquences pour la carte

1. **Afficher le choroplèthe** à partir de `communes.geojson`, avec des bulles de secours pour les 8 communes localisées sans contour. Aucune région n'est codée en dur.
2. **Marquer à l'écran** toute commune qui serait de nouveau « à valider », avec l'étiquette « hypothèse ». Il n'y en a aucune aujourd'hui.
3. **Prévoir l'étiquette « indisponible »** pour les communes sans coordonnées dans les chiffres-clés, au lieu de les exclure sans le dire.
4. **Ne jamais présenter l'absence d'un guichet dans le fichier comme un fait.** Pour les démarches à déposer à la commune, supposer le siège de la commune au centre de celle-ci, avec l'étiquette « hypothèse ».
5. **Remplacer `type_guichet`** par la classification de Marouane avant de calculer les distances.

## Décisions prises (à confirmer)

- Correspondance de province ajoutée à la main : « El Kelâat Es-Sraghna » (OSM) = « El Kelâa Des-Sraghna » (HCP).
- Pour Tanger, Fès, Rabat, Salé et Marrakech : taux de pauvreté de la commune = moyenne des arrondissements pondérée par la population 2024, étiqueté **calculé**.
- Un appariement approché n'est jamais appliqué sans être marqué ; une correspondance ambiguë n'est jamais appliquée.
- Les listes 2016 sont gardées à côté d'Idarati, avec `liste_courante=False`.

## Reproduire

```powershell
.venv\Scripts\python.exe scripts\extract_osm_admin.py   # environ 3 min
.venv\Scripts\python.exe scripts\build_hierarchy.py
.venv\Scripts\python.exe scripts\build_guichets.py
.venv\Scripts\python.exe scripts\build_communes.py
.venv\Scripts\python.exe scripts\build_tables.py
.venv\Scripts\python.exe scripts\make_docs.py
```

Les sources, URL, sommes SHA-256 et licences sont dans `docs/downloads.md`. Le profil des colonnes est dans `docs/data_dictionary.md`. La page de contrôle est `docs/controle_carte.html`.
