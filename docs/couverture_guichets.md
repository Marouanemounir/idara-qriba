# Guichets connus, région par région

Fichier fabriqué par `pipeline/coverage_report.py`. Les pourcentages sont la part des habitants pour qui un guichet de ce type est dans les données ouvertes, avec une position valide :
dans leur commune (bureau communal, caïdat), ou dans leur province (police, NARSA, conservation foncière, CNSS).
**« Présent » ne veut pas dire « vérifié »** : seules Drâa-Tafilalet et Fès-Meknès ont été vérifiées à la main. Un trou veut dire « absent des données », pas « n'existe pas ».

| Région | Habitants | Communes | Bureau communal | Caïdat ou annexe | Police (CNIE) | NARSA | Conservation foncière | CNSS | Tribunal compétent |
|---|---|---|---|---|---|---|---|---|---|
| Région de Casablanca-Settat | 7 688 967 | 153 | 70 % | 52 % | 81 % | 62 % | 96 % | 91 % | 96 % |
| Région de Rabat-Salé-Kénitra | 5 132 639 | 114 | 60 % | 46 % | 89 % | 83 % | 100 % | 100 % | 75 % |
| Région de Marrakech-Safi | 4 892 393 | 251 | 49 % | 31 % | 75 % | 41 % | 74 % | 72 % | 92 % |
| Région de Fès-Meknès | 4 467 911 | 194 | 91 % | 78 % | 95 % | 50 % | 95 % | 64 % | 100 % |
| Région de Tanger-Tétouan-Al Hoceima | 4 030 222 | 146 | 66 % | 48 % | 80 % | 61 % | 80 % | 91 % | 97 % |
| Région de Souss-Massa | 3 020 431 | 175 | 66 % | 27 % | 73 % | 44 % | 80 % | 96 % | 84 % |
| Région de Béni Mellal-Khénifra | 2 525 801 | 135 | 53 % | 21 % | 85 % | 100 % | 100 % | 100 % | 83 % |
| Région de l'Oriental | 2 294 665 | 124 | 62 % | 14 % | 68 % | 46 % | 72 % | 66 % | 99 % |
| Région de Drâa-Tafilalet | 1 655 623 | 125 | 38 % | 14 % | 80 % | 18 % | 63 % | 100 % | 100 % |
| Région de Laâyoune-Sakia El Hamra | 451 028 | 20 | 90 % | 58 % | 96 % | 0 % | 66 % | 82 % | 98 % |
| Région de Guelmim-Oued Noun | 448 685 | 53 | 49 % | 17 % | 21 % | 65 % | 44 % | 65 % | 58 % |
| Région de Dakhla-Oued Ed-Dahab | 219 965 | 13 | 79 % | 75 % | 89 % | 0 % | 89 % | 89 % | 100 % |

Les 113 trous par province sont dans `docs/trous_guichets.csv`, les plus peuplés d'abord.
