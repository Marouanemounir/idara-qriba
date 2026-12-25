# Dictionnaire des données

Généré le 2026-12-22. Tables prêtes pour l'affichage dans `data/processed/` ; profil des sources brutes en fin de document.

Étiquettes de fiabilité : **officiel** (valeur publiée telle quelle), **calculé** (dérivée par nous d'une source officielle), **hypothèse** (correspondance ou valeur à valider), **indisponible**.

## Tables traitées

### `communes.parquet`

- Lignes : 1,503 · Colonnes : 34 · Lignes en double : 0
- Niveau géographique : commune (1 503 communes HCP, code géographique HCP)
- Encodage : UTF-8 (français et arabe vérifiés à la lecture)
- Clé : `code` (code HCP). `geo_source` : osm_contour / osm_lieu / siege_commune. `pauvrete_niveau_geo_*` dit à quel niveau le taux est publié.

| Colonne | Type | % vides | Exemple |
|---|---|---|---|
| `code` | str | 0.0 | 1511010 |
| `nom_fr` | string | 0.0 | Tanger |
| `nom_ar` | string | 0.0 | طنجة |
| `province_code` | str | 0.0 | 1511 |
| `province` | string | 0.0 | Tanger-Assilah |
| `province_ar` | string | 0.0 | عمالة طنجة-أصيلة |
| `province_type` | str | 0.0 | préfecture |
| `region_code` | str | 0.0 | 1 |
| `region` | string | 0.0 | Tanger-Tétouan-Al Hoceima |
| `region_ar` | string | 0.0 | جهة طنجة-تطوان-الحسيمة |
| `population` | int64 | 0.0 | 1275428 |
| `menages` | int64 | 0.0 | 362062 |
| `marocains` | int64 | 0.0 | 1268512 |
| `etrangers` | int64 | 0.0 | 6916 |
| `donnee_administration` | bool | 0.0 | False |
| `pauvrete_taux_2024` | float64 | 0.0 | 2.85111568298246 |
| `pauvrete_ipm_2024` | float64 | 0.5 | 0.012187743559479713 |
| `pauvrete_niveau_geo_2024` | str | 0.0 | moyenne pondérée de 4 arrondissements |
| `pauvrete_taux_2014` | float64 | 0.0 | 4.797025036041032 |
| `pauvrete_niveau_geo_2014` | str | 0.0 | moyenne pondérée de 4 arrondissements |
| `pauvrete_etiquette` | str | 0.0 | calcule |
| `lat` | float64 | 0.0 | 35.762568 |
| `lon` | float64 | 0.0 | -5.829506 |
| `geo_source` | str | 0.0 | osm_contour |
| `geo_match` | str | 0.0 | nom_fr_exact |
| `geo_a_valider` | bool | 0.0 | False |
| `geo_etiquette` | str | 0.0 | calcule |
| `geometrie_disponible` | bool | 0.0 | True |
| `osm_id` | str | 0.3 | relation/2758781 |
| `nb_douars` | float64 | 20.2 | 15.0 |
| `nb_douars_disperses` | float64 | 20.2 | 9.0 |
| `part_douars_disperses` | float64 | 20.2 | 0.6 |
| `population_douars` | float64 | 20.2 | 7450.0 |
| `population_etiquette` | str | 0.0 | officiel |

### `guichets.parquet`

- Lignes : 31,468 · Colonnes : 20 · Lignes en double : 0
- Niveau géographique : point (guichet), rattaché à une commune
- Encodage : UTF-8 (français et arabe vérifiés à la lecture)
- `type_guichet` est PROVISOIRE (mots-clés), à remplacer par la classification de Marouane. Filtrer `geolocalise & est_guichet_public` pour la carte.

| Colonne | Type | % vides | Exemple |
|---|---|---|---|
| `id` | str | 0.0 | GEO-00001 |
| `type_guichet` | str | 0.0 | eau_electricite |
| `type_source` | str | 0.0 | provisoire — mots-clés sur le nom (scrip |
| `est_guichet_public` | object | 15.0 | True |
| `nom` | str | 0.0 | Distribution d'eau et d'électricité Laay |
| `nom_ar` | str | 1.5 | توزيع الماء والكهرباء العيون |
| `administration` | str | 55.7 | Ministère de l'Economie et des Finances |
| `site_web` | str | 43.9 | http://www.one.org.ma/ |
| `commune_code` | str | 7.4 | 113210103 |
| `commune_nom` | string | 16.2 | Laâyoune |
| `commune_methode` | str | 0.0 | point_dans_contour |
| `commune_brut` | str | 0.4 | Commune Laayoune |
| `province_code` | str | 0.1 | 11321 |
| `province_brut` | str | 0.0 | Laayoune |
| `lat` | float64 | 44.5 | 27.15396 |
| `lon` | float64 | 44.5 | -13.197201 |
| `geolocalise` | bool | 0.0 | True |
| `coord_hors_maroc` | bool | 0.0 | False |
| `source` | str | 0.0 | data.gov.ma — Géoportail maps.service-pu |
| `date` | str | 0.0 | 2022-05 |

### `demarches.parquet`

- Lignes : 4,085 · Colonnes : 12 · Lignes en double : 0
- Niveau géographique : démarche (pas de niveau géographique)
- Encodage : UTF-8 (français et arabe vérifiés à la lecture)
- `liste_courante=True` : Idarati 2025 (arabe). Les listes 2016 FR/AR sont gardées pour la traduction et la comparaison.

| Colonne | Type | % vides | Exemple |
|---|---|---|---|
| `id` | str | 0.0 | IDA-0001 |
| `nom` | str | 0.0 | منح اعتماد مزاولة مهنة المرشد السياحي (I |
| `administration` | str | 0.0 | وزارة السياحة والصناعة التقليدية والاقتص |
| `frais_brut` | str | 6.7 | بالمجان |
| `lieu_depot_brut` | str | 0.7 | المندوبيات الجهوية و الإقليمية للسياحة |
| `lieu_delivrance_brut` | str | 3.2 | المندوبيات الجهوية و الإقليمية للسياحة |
| `frais_dh` | float64 | 22.1 | 0.0 |
| `frais_statut` | str | 0.0 | gratuit |
| `langue` | str | 0.0 | ar |
| `source` | str | 0.0 | Idarati (data.gov.ma) |
| `date_source` | str | 0.0 | 2025-10-28 |
| `liste_courante` | bool | 0.0 | True |

### `watiqa.parquet`

- Lignes : 1,181 · Colonnes : 9 · Lignes en double : 0
- Niveau géographique : commune (nom seul dans la source, sans province)
- Encodage : UTF-8 (français et arabe vérifiés à la lecture)

| Colonne | Type | % vides | Exemple |
|---|---|---|---|
| `commune_brut` | str | 0.0 | AARAB SEBBAH GHERIS |
| `demandes_traitees_2024` | int64 | 0.0 | 1 |
| `commune_code` | str | 2.8 | 82010301 |
| `match_method` | str | 0.0 | exact |
| `match_score` | float64 | 0.0 | 100.0 |
| `a_valider` | bool | 0.0 | False |
| `candidats_si_ambigu` | str | 99.0 | 30610307/85871107 |
| `source` | str | 0.0 | data.gov.ma — Demandes traitées par les  |
| `annee` | int64 | 0.0 | 2024 |

## Sources brutes (profil sommaire)

- `data_gov_ma\coordonnees-alphanumeriques-des-administrations-disponibles-sur-le-portail-maps-service-public-ma__donnees-geoportail-open-data-2022.xlsx` [Feuil1] : 17,500 lignes brutes × 24 colonnes, 37 % de cellules vides
- `data_gov_ma\demandes-traitees-par-les-collectivites-territoriales-sur-la-plateforme-watiqa__nombre-de-demandes-traitees-par-les-cts-en-2024-sur-la-plateforme-watiqa.xlsx` [Commune] : 1,184 lignes brutes × 2 colonnes, 0 % de cellules vides
- `data_gov_ma\liste-des-communes-dont-le-service-watiqa-ma-est-disponible__reseau-watiqa.xls` [Feuil1] : 164 lignes brutes × 3 colonnes, 55 % de cellules vides
- `data_gov_ma\liste-des-coordonnees-alphanumeriques-des-administrations-publiques__adresses-des-administrations-au-maroc.xlsx` [Administration] : 13,972 lignes brutes × 15 colonnes, 7 % de cellules vides
- `data_gov_ma\listes-des-actes-administratifs__-idarati.gov.ma-version-f.xlsx` [لائحة المساطر الإدارية] : 2,474 lignes brutes × 5 colonnes, 0 % de cellules vides
- `data_gov_ma\listes-des-demarches-administratives__liste-procedures-administratives-ar.xlsx` [Table1] : 818 lignes brutes × 5 colonnes, 5 % de cellules vides
- `data_gov_ma\listes-des-demarches-administratives__liste-procedures-administratives-fr.xlsx` [Table1] : 802 lignes brutes × 5 colonnes, 6 % de cellules vides
- `hcp\hcp_pauvrete_multidimensionnelle_2014_2024_mai2025.xls` [Ensemble] : 4,043 lignes brutes × 35 colonnes, 6 % de cellules vides
- `hcp\hcp_pauvrete_multidimensionnelle_2014_2024_mai2025.xls` [Urbain] : 4,043 lignes brutes × 35 colonnes, 59 % de cellules vides
- `hcp\hcp_pauvrete_multidimensionnelle_2014_2024_mai2025.xls` [Rural] : 4,043 lignes brutes × 35 colonnes, 24 % de cellules vides
- `hcp\hcp_population_legale_rgph2024.xlsx` [Population_légale] : 2,327 lignes brutes × 7 colonnes, 0 % de cellules vides
- `hcp\hcp_population_menages_douars_rgph2024_oct2025.xlsx` [خصائص السكان] : 33,196 lignes brutes × 23 colonnes, 0 % de cellules vides
- `hcp\hcp_population_menages_douars_rgph2024_oct2025.xlsx` [خصائص الأسر] : 33,196 lignes brutes × 24 colonnes, 0 % de cellules vides
- `hcp\hcp_population_menages_douars_rgph2024_oct2025.xlsx` [تعاريف] : 32 lignes brutes × 2 colonnes, 0 % de cellules vides
- `hdx\mar_admin_boundaries.xlsx` [mar_admin0] : 2 lignes brutes × 17 colonnes, 24 % de cellules vides
- `hdx\mar_admin_boundaries.xlsx` [mar_admin1] : 11 lignes brutes × 24 colonnes, 45 % de cellules vides
- `hdx\mar_admin_boundaries.xlsx` [mar_admin2] : 70 lignes brutes × 31 colonnes, 51 % de cellules vides
- `hdx\mar_admin_boundaries.xlsx` [mar_adminlines] : 136 lignes brutes × 17 colonnes, 58 % de cellules vides
- `hdx\mar_admin_boundaries.xlsx` [mar_adminpoints] : 81 lignes brutes × 8 colonnes, 49 % de cellules vides
