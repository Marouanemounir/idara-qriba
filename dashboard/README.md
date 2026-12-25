# Idara Qriba — tableau de bord

Tableau de bord pour les ministères, l'ADD et les communes : il mesure ce que coûte vraiment une démarche administrative (trajet, temps, argent) aux habitants éloignés des guichets, commune par commune, pour tout le Maroc.

## Lancer pour la démonstration

Double-cliquez sur **`Lancer_Idara_Qriba.bat`**, à la racine du dépôt commun. Il démarre le moteur de calcul avec le site, puis le tableau de bord, et ouvre les deux. `Arreter_Idara_Qriba.bat` arrête les deux.

Ce dossier vient du dépôt `idara-qriba-dashboard` de Hiba Ouafi, importé avec son historique le 25/12/2026.

**Hors connexion** :
- Le moteur et le tableau de bord tournent en local : aucune connexion n'est nécessaire. La police Alexandria, la même que celle du site, est servie par l'application (`static/`).
- Si le moteur ne démarre pas, le tableau de bord affiche les derniers résultats valides du moteur, sauvegardés dans `data/engine_snapshot/moteur.json`, avec un bandeau « résultats sauvegardés le … ». Il n'affiche jamais de valeurs d'exemple à leur place.
- Dernier secours si Streamlit ne démarre pas : `docs/maquette/maquette.html`, qui s'ouvre dans n'importe quel navigateur.

## Lancer l'application (développement)

Depuis ce dossier `dashboard/` :

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501.

## Les quatre vues

| Vue | Question | Contenu |
|---|---|---|
| Carte | Où l'éloignement des guichets pèse-t-il le plus ? | 4 chiffres-clés (avec l'écart au Maroc quand une région est filtrée), carte des communes par temps, coût, habitants à plus de 1 h ou pauvreté, communes prioritaires, guichets, communes les plus éloignées |
| Classement | Quelles démarches mettre en ligne en premier ? | Frais officiels et coût caché, tableau triable, alerte « coûteuse et pas en ligne », export CSV, passage au simulateur |
| Simulateur | Que gagne-t-on si… ? | Scénarios « en ligne », « guichet mobile » (avec le délai d'attente) et « relais de proximité » (simulation), curseurs d'hypothèses, gains par dossier et par an, carte des gains |
| Fiche commune | — | Population, pauvreté comparée à la province et au Maroc, accès au guichet, 3 démarches les plus coûteuses, pistes, fiche à imprimer |

La barre de filtres (région, province, démarche) est commune aux vues. Aucune région n'est écrite en dur : la liste vient de l'API.

## Fiabilité des chiffres

Chaque chiffre porte une pastille : **officiel**, **calculé**, **hypothèse**, **indisponible** ou **exemple**. Le bouton « Données et fiabilité » liste les sources, leur date et leurs limites.

## Calcul du coût

Le tableau de bord applique la même formule que le moteur de calcul :

- **coût estimé** = frais + nb_déplacements × (transport aller-retour + temps perdu aller-retour) ;
- **transport aller-retour** = 2 × max(km aller × 0,5 DH ; 6 DH), et 0 DH sous 1 km (à pied) ;
- **temps perdu aller-retour** = 2 × (minutes aller ÷ 60) × 17,92 DH.

Hypothèses, affichées comme telles : 0,5 DH/km pour une place en grand taxi partagé ou en car (médiane de 16 trajets connus), 6 DH au minimum par trajet, 17,92 DH/h (SMIG horaire 2026). Pour comparer : voiture personnelle ou taxi entier, 3 DH/km sans minimum. Les frais et le nombre de déplacements (1 ou 2) viennent de la fiche de chaque démarche. Frais variables : pas de total. Guichet inconnu : commune en gris, « indisponible », jamais 0. L'attente au guichet et l'attente du taxi ne sont pas comptées.

Avec les hypothèses par défaut, le tableau de bord reprend le coût exact du moteur (calculé sur des km et des minutes non arrondis). Exemple : Imilchil, CNIE, 559,13 DH (1 941,72 DH en voiture).

## Moteur de calcul et données d'exemple

Le tableau de bord se branche sur l'API du moteur de calcul (à la racine de ce dépôt). Copiez `.env.example` en `.env` et renseignez son adresse :

```
API_BASE_URL=http://127.0.0.1:8000
```

Au démarrage, `core/engine_data.py` lit pour chaque démarche le trajet que le moteur calcule par commune (temps et distance par la route, jusqu'au guichet compétent), ses frais et ses hypothèses (tarif au km, valeur de l'heure, nombre de déplacements). Les chiffres-clés, le classement, le simulateur et la fiche sont ensuite calculés sur ces trajets, avec la même formule de coût que le moteur : leurs valeurs par défaut sont celles du moteur. Une commune que le moteur ne calcule pas reste en gris, est exclue des chiffres, et la ligne « Couverture du calcul » dit combien de communes portent les moyennes.

Chaque chargement réussi est sauvegardé, daté, dans `data/engine_snapshot/moteur.json`. Si l'API ne répond plus, l'application reprend cette sauvegarde et l'annonce dans un bandeau. Sans sauvegarde, elle s'arrête sur un message plutôt que d'afficher des chiffres inventés.

Seulement sans `API_BASE_URL` (développement), l'application utilise `core/mock_engine.py` : trajets estimés à vol d'oiseau, tous affichés comme « exemple », avec un bandeau.

Quand une commune n'est pas calculée, l'infobulle de la carte, le panneau de la commune et la fiche donnent le motif, déduit de la règle de compétence de la démarche (ressort non rattaché, aucun guichet du bon type dans la commune ou la province).

### Ce qu'il faut côté moteur pour la vue nationale

- **Fait** : le moteur donne les 1 503 communes par `/carte?zone=toutes`. Hors de Drâa-Tafilalet et de Fès-Meknès, chaque guichet porte la mention « à confirmer », affichée sur la carte et dans la fiche.
- **Ressort des tribunaux** : le moteur l'applique désormais à tout le pays ; le casier judiciaire est calculé pour 1 382 communes sur 1 503.
- Passeport (155 communes) et actes d'état civil (608) : la règle « guichet dans la commune » laisse beaucoup de communes en gris, faute de guichet recensé. C'est voulu (aucun repli sur un guichet non compétent), mais à dire au jury.

Le dossier `mock/` contient une réponse d'exemple par endpoint du contrat initial :

```powershell
.venv\Scripts\python.exe scripts\export_mock.py
```

## Tests

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Ils vérifient que les réponses suivent le contrat, et que le passage au moteur (trajets du moteur, communes en gris, retour aux données d'exemple) fonctionne sans serveur.

## Données

Les tables de `data/processed/` sont produites par les scripts de `scripts/`. Voir [docs/data_report_dashboard.md](docs/data_report_dashboard.md) et [docs/data_dictionary.md](docs/data_dictionary.md). La maquette de référence est dans [docs/maquette/](docs/maquette/README.md).

## Structure

```
app.py               en-tête, navigation, filtres
views/               carte, classement, simulateur, fiche
core/api.py          client de l'API, avec repli sur les données d'exemple
core/mock_engine.py  réponses d'exemple conformes au contrat
core/reference.py    tables de référence (communes, guichets, démarches, pauvreté)
core/maps.py         cartes des communes
core/ui.py           thème, formats, pastilles de fiabilité
mock/                une réponse d'exemple par endpoint
tests/               conformité au contrat
scripts/             préparation des données
```
