# Dictionnaire de données

Généré par `pipeline/build_interim.py`. Les parquet de `data/interim` gardent les valeurs en texte.
« Vide » compte aussi `N-D`. « Encodage suspect » compte les cellules avec le caractère U+FFFD ou des séquences de type `Ã©`.

## idarati_2025

- Fichier : `data/raw/data_gov_ma/listes-des-actes-administratifs/-idarati.gov.ma-version-f.xlsx`
- Feuilles : لائحة المساطر الإدارية
- Lignes : 2471 ; lignes strictement en double : 8 ; encodage suspect : 0
- Mise à jour de la source : 28/10/2025

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| nom | texte | 0.0% | 2141 | منح اعتماد مزاولة مهنة المرشد السياحي (Invest) |
| administration | texte | 0.0% | 106 | وزارة السياحة والصناعة التقليدية والاقتصاد الاجتما |
| frais | texte | 0.0% | 399 | بالمجان |
| lieu_depot | texte | 0.1% | 570 | المندوبيات الجهوية و الإقليمية للسياحة |
| lieu_delivrance | texte | 0.0% | 562 | المندوبيات الجهوية و الإقليمية للسياحة |

## demarches_fr_2016

- Fichier : `data/raw/data_gov_ma/listes-des-demarches-administratives/liste-procedures-administratives-fr.xlsx`
- Feuilles : Table1
- Lignes : 799 ; lignes strictement en double : 108 ; encodage suspect : 0
- Mise à jour de la source : 31/12/2016

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| nom | texte | 0.0% | 646 | Acte d'individualité |
| administration | texte | 0.0% | 35 | Ministère de l’interieur |
| frais | texte | 17.8% | 169 | Néant |
| lieu_depot | texte | 2.5% | 351 | Les services chargés des certificats administratif |
| lieu_delivrance | texte | 9.1% | 333 | Le président de la commune ou son représentant Le  |

## demarches_ar_2016

- Fichier : `data/raw/data_gov_ma/listes-des-demarches-administratives/liste-procedures-administratives-ar.xlsx`
- Feuilles : Table1
- Lignes : 815 ; lignes strictement en double : 128 ; encodage suspect : 0
- Mise à jour de la source : 31/12/2016

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| nom | texte | 0.0% | 631 | شهادة الكفاءة المهنية لعون فاحص |
| administration | texte | 0.0% | 31 | وزارة التجهيز والنقل واللوجستيك |
| frais | texte | 16.0% | 165 | مجانا. |
| lieu_depot | texte | 1.0% | 330 | مديرية سلامة النقل عبر الطرق. |
| lieu_delivrance | texte | 7.2% | 293 | مصلحة مؤسسات تعليم السياقة والمراقبة التقنية |

## geoportail_2022

- Fichier : `data/raw/data_gov_ma/coordonnees-alphanumeriques-des-administrations-disponibles-sur-le-portail-maps-service-public-ma/donnees-geoportail-open-data-2022.xlsx`
- Feuilles : Feuil1
- Lignes : 17499 ; lignes strictement en double : 4 ; encodage suspect : 0
- Mise à jour de la source : 05/2022

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| Nom français | texte | 0.0% | 14368 | Distribution d'eau et d'électricité Laayoune |
| Nom arabe | texte | 0.0% | 13362 | توزيع الماء والكهرباء العيون |
| Adresse (fr) | texte | 0.1% | 10389 | Boulevard Mekka, CP 70000, Laayoune |
| Telephone | mixte (96% num.) | 62.8% | 5576 | (masqué) |
| Autre telephone | mixte (80% num.) | 93.2% | 873 | (masqué) |
| Fax | mixte (89% num.) | 82.0% | 2553 | (masqué) |
| Site web | texte | 81.4% | 745 | http://www.one.org.ma/ |
| Email | texte | 92.2% | 747 | (masqué) |
| WKT | texte | 0.1% | 17262 | POINT(-13.197201 27.15396) |
| Numéro (fr) | mixte (84% num.) | 91.8% | 513 | 5 |
| Nom de rue (fr) | texte | 40.5% | 5043 | Boulevard Mekka |
| Quartier (fr) | texte | 33.4% | 2630 | Quartier Administratif |
| Boite postale (fr) | mixte (89% num.) | 98.2% | 280 | 10105-10100212 0 |
| Code postal (fr) | numérique | 32.2% | 1011 | 70000 |
| Ville ou Commune (fr) | texte | 15.0% | 694 | Laayoune |
| Commune (fr) | texte | 0.6% | 1746 | Commune Laayoune |
| Province (fr) | texte | 0.1% | 87 | Laayoune |
| Adresse (ar) | texte | 0.1% | 11995 | شارع مكة ,حي إداري , ر.ب 70000 ,العيون |
| Numéro (ar) | mixte (85% num.) | 91.7% | 495 | 5 |
| Nom de rue (ar) | texte | 40.6% | 4212 | شارع مكة |
| Quartier (ar) | texte | 35.6% | 2284 | حي إداري |
| Ville ou Commune (ar) | texte | 15.0% | 633 | العيون |
| Commune (ar) | texte | 1.2% | 1437 | جماعة العيون |
| Province (ar) | texte | 0.1% | 113 | العيون |

## adresses_administrations

- Fichier : `data/raw/data_gov_ma/liste-des-coordonnees-alphanumeriques-des-administrations-publiques/adresses-des-administrations-au-maroc.xlsx`
- Feuilles : Administration
- Lignes : 13969 ; lignes strictement en double : 174 ; encodage suspect : 0
- Mise à jour de la source : voir ligne 2 du fichier

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| nom_fr | texte | 0.0% | 11238 | Bank Al Maghrib Al Hoceima |
| nom_ar | texte | 3.3% | 9695 | بنك المغرب الحسيمة |
| organisme de tutelle | texte | 0.2% | 57 | (masqué) |
| adresse | texte | 0.0% | 9530 | Boulevard Mohammed V Angle Bd. Abdelkrim Khattabi, |
| telephone1 | numérique | 68.9% | 4055 | (masqué) |
| telephone2 | mixte (73% num.) | 95.1% | 652 | (masqué) |
| fax | mixte (94% num.) | 87.4% | 1648 | (masqué) |
| siteweb | texte | 82.9% | 467 | http://www.bkam.ma |
| email | texte | 94.2% | 505 | (masqué) |
| province | texte | 0.0% | 139 | Al Hoceima |
| commune | texte | 0.0% | 850 | Commune Al Hoceima |
| lien_portailar | texte | 99.1% | 121 | http://www.service-public.ma/ar/home?p_p_id=mmspse |
| adressear | texte | 0.0% | 8046 | شارع محمد الخامس ملتقى شارع عبد الكريم الخطابي, ر. |
| provincear | texte | 1.8% | 402 | الحسيمة |
| communear | texte | 1.8% | 546 | جماعة الحسيمة |

## watiqa_2024

- Fichier : `data/raw/data_gov_ma/demandes-traitees-par-les-collectivites-territoriales-sur-la-plateforme-watiqa/nombre-de-demandes-traitees-par-les-cts-en-2024-sur-la-plateforme-watiqa.xlsx`
- Feuilles : Commune
- Lignes : 1181 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 2024

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| commune | texte | 0.0% | 1181 | AARAB SEBBAH GHERIS |
| demandes_traitees | numérique | 0.0% | 149 | 1 |

## watiqa_reseau

- Fichier : `data/raw/data_gov_ma/liste-des-communes-dont-le-service-watiqa-ma-est-disponible/reseau-watiqa.xls`
- Feuilles : Feuil1
- Lignes : 163 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : publié 12/2017

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| region | texte | 90.2% | 16 | Oriental |
| province | texte | 77.3% | 37 | BERKANE |
| commune | texte | 0.0% | 163 | BERKANE |

## cnss_agences_2011

- Fichier : `data/raw/data_gov_ma/les-listes-des-agences-cnss/agences-cnss-2011.xls`
- Feuilles : Feuil1, Feuil2, Feuil3
- Lignes : 92 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 2011

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| N° DE L'AGENCE | mixte (90% num.) | 0.0% | 92 | 03 |
| NOM DE LA DELEGATION | texte | 0.0% | 91 | BEN MSIK SIDI OTHMAN |
| ADRESSE | texte | 0.0% | 90 | Boulevard 10 Mars N°2 Sidi Othmane |
| CODE POSTAL | numérique | 27.2% | 63 | 20000 |
| nan | numérique | 98.9% | 1 | 20030 |

## poste_agences_geo

- Fichier : `data/raw/data_gov_ma/liste-des-agences-de-poste-maroc-avec-coordonnees-spatiales/agences-de-pm-avec-coordonnes-spatiales.xls`
- Feuilles : agences ABB, centres courriers et messagerie
- Lignes : 1754 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : publié 12/2017

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| CODE_MECANO | numérique | 0.0% | 1754 | 82010 |
| RESEAU | texte | 0.0% | 1754 | BENI MELLAL BD LAAYOUNE |
| COMMUNE | texte | 0.0% | 1237 | BENI MELLAL |
| PROVINCE | texte | 0.0% | 61 | BENI MELLAL |
| NOM_REGION | texte | 0.0% | 10 | SETTAT |
| ADRESSE | texte | 0.0% | 1754 | BOULEVARD LAAYOUNE 23015 BENI MELLAL |
| XX | numérique | 0.0% | 1566 | -6.353 |
| XY | numérique | 0.0% | 1483 | 32.34 |

## poste_agences_2011

- Fichier : `data/raw/data_gov_ma/liste-des-agences-postales/liste-des-agences-de-poste-fev-2011-barid-al-maghrib-1.xls`
- Feuilles : Feuil1, Feuil2, Feuil3
- Lignes : 943 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 02/2011

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| CODE AGENCE | numérique | 0.0% | 943 | 78000 |
| NOM AGENCE | texte | 0.0% | 943 | ZAG |
| REGION | texte | 0.0% | 10 | AGADIR |
| VILLE/COMMUNE | texte | 0.0% | 208 | ZAG |
| ADRESSE | texte | 0.0% | 939 | Avenue Hassan II 81006 Zag |
| TEL DCA | numérique | 7.5% | 870 | (masqué) |
| FAX | numérique | 66.3% | 318 | (masqué) |

## codes_postaux_2018

- Fichier : `data/raw/data_gov_ma/codes-postaux-des-localites/codes-postaux-localites-2018.xlsx`
- Feuilles : Autres Localités
- Lignes : 1770 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 2018

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| REGION_POSTALE | texte | 0.0% | 13 | BENI MELLAL KHENIFRA |
| PROVINCE | texte | 0.0% | 79 | AZILAL |
| LOCALITE | texte | 0.0% | 1758 | ABACHKOU |
| NOUVEAU CODE POSTAL | numérique | 0.0% | 1770 | 22472 |

## codes_postaux_villes_2018

- Fichier : `data/raw/data_gov_ma/codes-postaux-des-localites/codes-postaux-des-villes-2018.xlsx`
- Feuilles : Listes des villes multicode
- Lignes : 34 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 2018

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| REGION_POSTALE | texte | 0.0% | 10 | SOUSS MASSA |
| PROVINCE | texte | 0.0% | 33 | AGADIR IDA OUTANANE |
| LOCALITE | texte | 0.0% | 34 | AGADIR |

## codes_postaux_2011_xls

- Fichier : `data/raw/data_gov_ma/codes-postaux-des-localites/codes-postaux-des-localites-postemaroc-fev-2011.xls`
- Feuilles : T_CP_AUTRE_LOCALITE
- Lignes : 1325 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 02/2011

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| REGION_POSTALE | texte | 0.0% | 10 | AGADIR |
| PROVINCE | texte | 0.0% | 59 | AGADIR IDA OU TANAN |
| LOCALITE | texte | 0.0% | 1325 | AKSRI |
| NOUVEAU CODE POSTAL | numérique | 0.0% | 1325 | 80322 |

## population_2024

- Fichier : `data/raw/hcp/population_legale_rgph2024.xlsx`
- Feuilles : Population_légale
- Lignes : 2321 ; lignes strictement en double : 127 ; encodage suspect : 0
- Mise à jour de la source : 01/09/2024

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| nom_fr | texte | 0.0% | 2182 | Ensemble du territoire national |
| marocains | numérique | 0.0% | 2128 | 36680178 |
| etrangers | numérique | 0.0% | 344 | 148152 |
| population | numérique | 0.0% | 2129 | 36828330 |
| menages | numérique | 0.0% | 1953 | 9275038 |
| nom_ar | texte | 0.0% | 2175 | مجموع التراب الوطني |
| code | numérique | 0.3% | 2016 | 1 |

## pauvrete_2024

- Fichier : `data/raw/hcp/pauvrete_multidimensionnelle_2025.xls`
- Feuilles : Ensemble, Urbain, Rural
- Lignes : 4037 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 05/2025

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| nom | texte | 0.0% | 2012 | Ensemble du territoire national |
| code | numérique | 0.1% | 2017 | 0 |
| niveau | texte | 0.4% | 8 | national |
| annee | numérique | 0.1% | 2 | 2024 |
| ipm | numérique | 0.5% | 4004 | 0.024789337068796158 |
| taux_pauvrete | numérique | 0.4% | 4006 | 6.7524004089707095 |
| intensite | numérique | 0.5% | 3981 | 36.711888402210455 |
| taux_vulnerabilite | numérique | 0.4% | 4008 | 8.058326524273502 |
| col_8 | numérique | 0.4% | 3157 | 0.083804662344664 |
| col_9 | numérique | 0.4% | 4000 | 16.959952954680286 |
| col_10 | numérique | 0.4% | 3995 | 4.770239073028011 |
| col_11 | numérique | 0.4% | 4008 | 14.633446601717928 |
| col_12 | numérique | 0.4% | 3995 | 2.779270115718731 |
| col_13 | numérique | 0.4% | 3997 | 8.33856560590667 |
| col_14 | numérique | 0.4% | 4006 | 12.097248334187338 |
| col_15 | numérique | 0.4% | 3989 | 10.652456271048251 |
| col_16 | numérique | 0.4% | 3940 | 5.088057651513092 |
| col_17 | numérique | 0.4% | 3989 | 1.985329890130904 |
| col_18 | numérique | 0.5% | 2669 | 0.21772697567939758 |
| col_19 | numérique | 0.5% | 3998 | 30.352577209472656 |
| col_20 | numérique | 0.5% | 3976 | 14.684679985046387 |
| col_21 | numérique | 0.5% | 3996 | 32.78218078613281 |
| col_22 | numérique | 0.5% | 3947 | 1.6748218536376953 |
| col_23 | numérique | 0.5% | 3940 | 4.275594234466553 |
| col_24 | numérique | 0.5% | 3976 | 5.499845504760742 |
| col_25 | numérique | 0.5% | 3933 | 5.644855976104736 |
| col_26 | numérique | 0.5% | 3782 | 3.242755651473999 |
| col_27 | numérique | 0.5% | 3961 | 1.624962329864502 |
| col_28 | numérique | 0.5% | 3999 | 30.57030487060547 |
| col_29 | numérique | 0.5% | 3998 | 47.466861724853516 |
| col_30 | numérique | 0.5% | 4002 | 21.96283531188965 |
| col_31 | texte | 50.1% | 4 | --- |
| col_32 | mixte (96% num.) | 50.1% | 1938 | 18.387237496251846 |
| col_33 | mixte (96% num.) | 50.1% | 1938 | 50.220712453504206 |
| col_34 | mixte (96% num.) | 50.1% | 1938 | 31.392047739898242 |

## douars_2024

- Fichier : `data/raw/hcp/douars_rgph2024.xlsx`
- Feuilles : خصائص السكان, خصائص الأسر, تعاريف
- Lignes : 33189 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 10/2025

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| Code géographique du douar | numérique | 0.0% | 33189 | 510301201001 |
| Région | texte | 0.0% | 12 | طنجة - تطوان - الحسيمة |
| Préfecture / Province | texte | 0.0% | 73 | الحسيمة |
| Cercle | texte | 0.0% | 213 | بني بوفراح |
| Commune rurale | texte | 0.0% | 1263 | بني بوفراح |
| Fraction | texte | 0.0% | 4645 | السواحل |
| Douar | texte | 0.0% | 25577 | اجنانات |
| Type de douar | texte | 0.0% | 3 | دوار مجزأ |
| Nombre de ménages | numérique | 0.0% | 889 | 116 |
| Population | numérique | 0.0% | 2428 | 415 |
| Marocaine | mixte (68% num.) | 0.0% | 74 | 100 |
| Etrangère | mixte (68% num.) | 0.0% | 74 | 0 |
| Masculin | mixte (68% num.) | 0.0% | 11491 | 46.265060240963855 |
| Féminin | mixte (68% num.) | 0.0% | 11491 | 53.734939759036145 |
| Moins de 15 ans | mixte (68% num.) | 0.0% | 12962 | 22.650602409638555 |
| 15-59 ans | mixte (68% num.) | 0.0% | 12142 | 56.144578313253014 |
| 60 ans et plus | mixte (68% num.) | 0.0% | 12739 | 21.204819277108435 |
| التسجيل بالحالة المدنية (%) Enregistrement au livret d'état civil | mixte (68% num.) | 0.0% | 175 | 98.8 |
| Population de 15 ans et plus | mixte (68% num.) | 0.0% | 1842 | 321 |
| Célibataire | mixte (68% num.) | 0.0% | 10717 | 38.940809968847354 |
| Marié | mixte (68% num.) | 0.0% | 11069 | 56.074766355140184 |
| Divorcé | mixte (68% num.) | 0.0% | 5985 | 1.8691588785046729 |
| Veuf | mixte (68% num.) | 0.0% | 7995 | 3.115264797507788 |

## douars_menages_2024

- Fichier : `data/raw/hcp/douars_rgph2024.xlsx`
- Feuilles : خصائص السكان, خصائص الأسر, تعاريف
- Lignes : 33189 ; lignes strictement en double : 0 ; encodage suspect : 0
- Mise à jour de la source : 10/2025

| Colonne | Type | Vide | Valeurs distinctes | Exemple |
|---|---|---|---|---|
| Code géographique du douar | numérique | 0.0% | 33189 | 510301201001 |
| Région | texte | 0.0% | 12 | طنجة - تطوان - الحسيمة |
| Préfecture / Province | texte | 0.0% | 73 | الحسيمة |
| Cercle | texte | 0.0% | 213 | بني بوفراح |
| Commune rurale | texte | 0.0% | 1263 | بني بوفراح |
| Fraction | texte | 0.0% | 4645 | السواحل |
| Douar | texte | 0.0% | 25577 | اجنانات |
| Type de douar | texte | 0.0% | 3 | دوار مجزأ |
| Nombre de ménages | numérique | 0.0% | 889 | 116 |
| Population | numérique | 0.0% | 2428 | 415 |
| Villa ou niveau de villa | mixte (68% num.) | 0.0% | 1503 | 0.8620689655172413 |
| Appartement | mixte (68% num.) | 0.0% | 900 | 0 |
| Maison marocaine traditionnelle | mixte (68% num.) | 0.0% | 2943 | 0 |
| Maison marocaine moderne | mixte (68% num.) | 0.0% | 7427 | 71.55172413793103 |
| Maison sommaire ou bidonville | mixte (68% num.) | 0.0% | 2168 | 0 |
| Logement en dur rural | mixte (68% num.) | 0.0% | 7384 | 24.137931034482758 |
| Logement en pisé rural | mixte (68% num.) | 0.0% | 6469 | 3.4482758620689653 |
| Autres | mixte (68% num.) | 0.0% | 2445 | 0 |
| Distance moyenne des logements à la route goudronnée (km) | mixte (68% num.) | 0.0% | 15985 | 0.3706896551724139 |
| Distance moyenne des logements à la route carrossable (km) | mixte (68% num.) | 0.0% | 14159 | 0.10344827586206898 |
| Distance moyenne des logements à l’école primaire (km) | mixte (68% num.) | 0.0% | 17512 | 1.0431034482758617 |
| Distance moyenne des logements au collège (km) | mixte (68% num.) | 0.0% | 19343 | 4.318965517241382 |
| Distance moyenne des logements au lycée (km) | mixte (68% num.) | 0.0% | 19672 | 4.318965517241382 |
| Distance moyenne des logements au centre de santé/hôpital (km) | mixte (68% num.) | 0.0% | 19524 | 4.318965517241382 |
