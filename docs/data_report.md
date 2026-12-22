# Rapport de décision : données et zone géographique

*21 décembre 2026. Tout est recalculable avec les scripts de `pipeline/`.*

## Résumé
1. **Recommandation : option (b), Drâa-Tafilalet + Fès-Meknès**, plus une carte nationale limitée aux tribunaux, à la CNSS et à la conservation foncière.
2. **Utilisable partout** : population, pauvreté et limites des communes, toutes reliées par le code HCP (1 502 polygones sur 1 503 communes).
3. **Utilisable** : 17 473 administrations sur 17 499 ont des coordonnées qui tombent dans une commune.
4. **Utilisable** : le routage. OSRM calcule 3,1 millions de trajets, soit tout le pays, en 51 secondes sur ce PC.
5. **Cassé** : la liste Idarati 2025 ne contient aucune démarche communale pour l'habitant (acte de naissance, légalisation).
6. **Périmé** : la liste de 2016 contient ces démarches, mais ses frais ont changé (passeport : 300 DH en 2016, 500 DH en 2025).
7. **Incomplet** : en Drâa-Tafilalet, le fichier ne donne que 5 guichets d'autorité locale, 4 de police et aucun centre d'immatriculation.
8. **Absent partout** : les pièces à fournir et les règles de compétence territoriale. Il faut les saisir à la main, avec leur source.
9. **Argument pour le pitch** : pour 18 % des communes, le tribunal le plus proche est dans une autre province, alors que la leur en a un (18 % aussi pour la CNSS).
10. **À faire d'abord** : 5 fiches officielles, et la liste des caïdats et commissariats de Drâa-Tafilalet.

## 1. Tableau par région
| Région | communes | population | guichets géolocalisés | dont types clés | % communes avec ≥1 guichet | % communes avec ≥1 guichet clé | % (province × type clé) couverts | pauvreté 2024 (%) | Watiqa 2024 | Watiqa / 10 000 hab. | % noms appariés | distance santé rurale (km) | % siège localisé | score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fès-Meknès | 194 | 4 467 911 | 2 646 | 516 | 86,1 | 82,5 | 76,2 | 9,0 | 9 317 | 20,9 | 96,7 | 8,8 | 86,6 | 85,5 |
| Béni Mellal-Khénifra | 135 | 2 525 801 | 793 | 122 | 61,5 | 40,7 | 97,1 | 9,8 | 3 846 | 15,2 | 99,4 | 7,6 | 91,1 | 82,1 |
| Souss-Massa | 175 | 3 020 431 | 1 017 | 140 | 60,0 | 52,0 | 64,3 | 5,7 | 3 700 | 12,2 | 99,6 | 6,8 | 94,9 | 77,7 |
| Casablanca-Settat | 153 | 7 688 967 | 4 670 | 439 | 66,0 | 49,7 | 68,3 | 4,3 | 10 422 | 13,6 | 93,3 | 6,7 | 90,8 | 75,5 |
| Drâa-Tafilalet | 125 | 1 655 623 | 495 | 83 | 56,0 | 36,0 | 68,6 | 7,7 | 2 623 | 15,8 | 100,0 | 7,0 | 83,2 | 71,9 |
| Rabat-Salé-Kénitra | 114 | 5 132 639 | 3 074 | 229 | 65,8 | 36,0 | 87,8 | 5,7 | 8 442 | 16,4 | 70,7 | 7,1 | 86,0 | 70,1 |
| Guelmim-Oued Noun | 53 | 448 685 | 232 | 38 | 62,3 | 49,1 | 39,3 | 4,9 | 938 | 20,9 | 99,1 | 5,9 | 92,5 | 70,0 |
| Oriental | 124 | 2 294 665 | 904 | 118 | 62,9 | 39,5 | 51,8 | 8,4 | 6 702 | 29,2 | 99,9 | 9,4 | 86,3 | 69,4 |
| Laâyoune-Sakia El Hamra | 20 | 451 028 | 388 | 42 | 55,0 | 20,0 | 42,9 | 2,4 | 661 | 14,7 | 100,0 | 12,2 | 100,0 | 65,7 |
| Dakhla-Oued Ed-Dahab | 13 | 219 965 | 116 | 12 | 38,5 | 15,4 | 42,9 | 2,5 | 212 | 9,6 | 100,0 | 55,0 | 100,0 | 64,6 |
| Tanger-Tétouan-Al Hoceima | 146 | 4 030 222 | 1 271 | 150 | 50,0 | 30,1 | 67,9 | 7,1 | 3 888 | 9,6 | 63,6 | 8,9 | 76,0 | 59,4 |
| Marrakech-Safi | 251 | 4 892 393 | 1 867 | 205 | 44,2 | 27,1 | 60,7 | 7,9 | 4 871 | 10,0 | 58,3 | 7,3 | 90,4 | 59,1 |

**Lecture**
- *Types clés* : commune, autorité locale, police, tribunal, CNSS, conservation foncière, immatriculation.
- *Couverture en démarches* : les fiches sont nationales, donc on mesure la part des couples (province × type clé) ayant au moins un guichet.
- *Score* : moyenne simple de quatre colonnes (communes avec un guichet clé, couverture province × type, noms appariés, siège localisé). Les poids égaux sont une **hypothèse**.
- *Noms appariés* : le taux est bas à Marrakech, Rabat et Tanger à cause d'anciens noms d'arrondissements (« Menara Gueliz », « Rabat Hassan »). La jointure par coordonnées évite ce problème : ces régions sont donc sous-notées.
- *Distance santé rurale* : distance moyenne des logements au centre de santé, publiée par le HCP par douar, pondérée ici par la population.
- *Pauvreté* : taux régional officiel du HCP. *Watiqa* : demandes traitées, rattachées par le nom de la commune (55 622 sur 56 865).

## 2. Quelle zone choisir ?

| Option | Pour | Contre |
|---|---|---|
| (a) Drâa-Tafilalet seule | Besoin fort, histoire simple | Guichets clés trop incomplets ; pas de point de comparaison |
| **(b) Drâa-Tafilalet + Fès-Meknès** | Besoin fort d'un côté, meilleures données de l'autre ; le contraste parle au jury | Environ deux fois plus de vérifications |
| (c) Pays entier | Limites, population et trajets déjà prêts | Les trous du fichier passeraient pour des déserts administratifs |

Temps médian par la route vers le guichet le plus proche **de la même province**, d'après les guichets présents dans le fichier :

| Région | CNSS | Conservation foncière | Tribunal de 1re instance |
|---|---|---|---|
| Drâa-Tafilalet | 73 min | 82 min | 81 min |
| Fès-Meknès | 34 min | 40 min | 40 min |

**Attention** : les communes dont la province n'a aucun guichet de ce type dans le fichier sont exclues de ces médianes. En Drâa-Tafilalet : Tinghir (tribunal, conservation foncière) et Zagora (conservation foncière). En Fès-Meknès : cinq provinces sur neuf pour la CNSS, trois pour le tribunal, une pour la conservation foncière. La comparaison est donc indicative.

**Conséquence pour le bot** : un guichet absent du fichier n'est pas un guichet inexistant. Sans guichet vérifié, il répond « je ne sais pas ».

## 3. Ce que disent les données

### Démarches
| | Idarati 2025 (arabe) | Liste 2016 (français) |
|---|---|---|
| Lignes / noms distincts | 2 471 / 2 141 | 799 / 646 |
| Lieux de dépôt distincts | 570 | 351 |
| Lieu de dépôt vide | 0,1 % | 2,5 % |
| Frais vides | 1 ligne | 142 lignes |
| Gratuit | 1 923 | 321 |
| Montant unique lisible | 289 | 183 |
| Plusieurs montants | 132 | 44 |
| Texte sans montant exploitable | 126 | 109 |

- **Idarati 2025 par type de lieu de dépôt** : organisme public ou administration centrale 38,5 %, service déconcentré 32,8 %, enseignement 21,5 %, consulat 2,1 %, tribunal 1,3 %, autorité locale 0,7 %, province 0,6 %. La seule ligne classée « commune » concerne la paie du personnel communal.
- **Premières administrations** : CNSS (232), Office des changes (135), Transport (114), ONSSA (105), Santé (105).
- **À corriger par toi** : `docs/correspondance_lieux_depot.csv`, colonne `correction`. Le classement est automatique, par mots-clés.
- **Bonnes candidates dès maintenant** (lieu et frais dans Idarati 2025) : passeport biométrique (500 DH ; annexe administrative ou caïdat) et carte nationale (75 DH, ou 50 DH pour les moins de 12 ans ; DGSN).

### Guichets (Géoportail, mai 2022)
- Coordonnées : 17 473 valides, 22 absentes, 4 hors de tout polygone communal (Dakhla et Tanger, probablement en bord de mer). Aucune hors du Maroc.
- 126 guichets tombent dans une autre province que celle déclarée : à vérifier avant usage. D'autres erreurs restent possibles : le « Caïdat Agdz » est placé à Taznakht.
- 13 050 lignes restent dans « autre » (surtout écoles, pharmacies, mosquées, arrêts). 2 094 sont de type clé.
- Doublons probables (même type à moins de 100 m) : 102 lignes CNSS sur 234, 90 conservations foncières sur 198. **Il ne faut pas publier de nombre de guichets sans dédoublonnage.**
- Aucune région n'a une couverture complète.

### Watiqa
- 1 181 communes, 56 865 demandes traitées en 2024. Médiane : 10 par commune ; maximum : 7 932 (Casablanca).
- Le fichier n'a ni code ni province : la seule clé est le nom de la commune.
- L'autre liste Watiqa (163 communes, publiée en 2017) est dépassée.

### Population, pauvreté, douars (HCP)
- 1 503 communes et 41 arrondissements, tous avec code, population et taux de pauvreté 2024. Le total retombe sur la population officielle (36 828 330).
- **La base des douars est téléchargeable** (Excel) : 33 189 douars, comme annoncé. Le HCP masque les distances de 10 560 douars, soit 32 % (moins de 30 ménages ou faible déclaration) : ils sont exclus de la moyenne régionale. Elle contient les distances à la route, à l'école et au centre de santé, mais **pas de coordonnées**.

### Limites des communes
OpenStreetMap contient le code HCP des communes. Seule Sidi Mohamed Benmansour manque. Sur HDX, le jeu actuel s'arrête aux provinces. Rien trouvé sur data.gov.ma.

## 4. Appariement des noms
Nombre de libellés distincts :

| Source | Exact | Normalisé | Approché, à valider | Homonymes, à valider | Non apparié |
|---|---|---|---|---|---|
| Watiqa 2024 | 1 046 | 89 | 23 | 12 | 11 |
| Watiqa réseau | 157 | 6 | 0 | 0 | 0 |
| Géoportail | 1 541 | 105 | 48 | 0 | 58 |
| Adresses des administrations | 802 | 77 | 23 | 0 | 44 |
| Agences postales | 935 | 57 | 26 | 0 | 227 |

- *Normalisé* : sans accents, casse, articles ni espaces, avec les variantes beni/bni, ouled/oulad et my/moulay.
- Contrôle : sur 14 844 guichets, le nom et les coordonnées désignent la même commune dans 98,1 % des cas.
- Liste complète, avec les non appariés : `docs/appariement_communes.csv`. Aucun cas « à valider » n'est utilisé dans les calculs.

## 5. Routage
Préparation du graphe : 6 minutes, 4,7 Go de mémoire au maximum. Le serveur utilise ensuite environ 1 Go.

| Commune | Guichet CNSS le plus proche | Vol d'oiseau | Route | Temps |
|---|---|---|---|---|
| Imilchil | Tinghir | 71 km | 126 km | 158 min |
| M'semrir | Tinghir | 33 km | 81 km | 98 min |
| M'hamid El Ghizlane | Zagora | 60 km | 97 km | 120 min |
| Et-Taous | Arfoud | 43 km | 50 km | 50 min |
| Tazarine | Zagora | 55 km | 101 km | 113 min |

- Durées mesurées : 5 secondes pour Drâa-Tafilalet (261 750 trajets), 51 secondes pour le pays (3 145 188 trajets).
- En Drâa-Tafilalet, la route fait en médiane 1,55 fois le vol d'oiseau.
- **Temps en voiture, sans arrêt**, selon les vitesses d'OpenStreetMap. Un trajet en taxi ou en car, avec l'attente, sera plus long. Aucun temps n'a été comparé à un trajet réel.
- Les résultats sont dans `data/processed/distances.parquet` : la démo n'aura pas besoin de Docker.

**Exemple pour le pitch** : depuis Imilchil (province de Midelt), le tribunal de première instance le plus proche du fichier est à Kasba Tadla, dans une autre région (169 min). Celui de sa province, à Midelt, est à 246 min. Lequel est compétent ? C'est la question à laquelle le bot doit répondre, et il faut une source officielle pour cela.

## 6. Limites à connaître
- **Compétence** : « même province » n'est qu'une approximation. Le vrai ressort (tribunal, caïdat, conservation foncière) n'est dans aucun fichier.
- **Point de départ** : c'est le chef-lieu de la commune, pas le douar. Pour une démarche faite à la commune, le trajet calculé est donc proche de zéro, ce qui est faux pour un habitant éloigné.
- Pour 177 communes, le point de départ est un simple point intérieur du polygone (hypothèse). Pour 35 communes, il est à plus de 2 km d'une route connue.
- **Ancienneté** : guichets de 2022, Poste et CNSS de 2011 à 2017.
- **Licences** : data.gov.ma et OpenStreetMap sont en ODbL (citation obligatoire, partage à l'identique des bases dérivées). Le HCP n'affiche pas de licence sur ses pages : à demander.

## 7. Ce qui manque et questions à poser

**Au Data Clinic**
1. Existe-t-il une version plus récente du fichier Géoportail, avec tous les caïdats, annexes et commissariats ?
2. Existe-t-il un export Idarati avec les pièces à fournir et les délais ?
3. Pourquoi les démarches des communes manquent-elles dans la liste d'octobre 2025 ?
4. Peut-on obtenir les coordonnées des douars du RGPH 2024 ?
5. Sous quelle licence le HCP publie-t-il ses fichiers Excel ?

**À un fonctionnaire**
1. Pour un passeport ou une carte nationale, l'habitant doit-il aller au guichet de sa résidence, ou à n'importe lequel ?
2. Dans une commune rurale sans commissariat, où demande-t-on la carte nationale ?
3. Combien de déplacements faut-il en pratique : un pour le dépôt et un pour le retrait ?
4. Quelles démarches provoquent le plus d'allers-retours inutiles ?
