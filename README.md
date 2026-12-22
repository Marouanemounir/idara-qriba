# Idara Qriba — tableau de bord

Tableau de bord pour les ministères, l'ADD et les communes : il mesure ce que coûte vraiment une démarche administrative (trajet, temps, argent) aux habitants éloignés des guichets, commune par commune, pour tout le Maroc.

## Lancer l'application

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

## Moteur de calcul et données d'exemple

Le tableau de bord se branche sur l'API du moteur de calcul (dépôt `idara-qriba`). Copiez `.env.example` en `.env` et renseignez son adresse :

```
API_BASE_URL=http://127.0.0.1:8000
```

Au démarrage, `core/engine_data.py` lit pour chaque démarche le trajet que le moteur calcule par commune (temps et distance par la route, jusqu'au guichet compétent), ses frais et ses hypothèses (tarif au km, valeur de l'heure, nombre de déplacements). Les chiffres-clés, le classement, le simulateur et la fiche sont ensuite calculés sur ces trajets, avec la même formule de coût que le moteur : leurs valeurs par défaut sont celles du moteur. Une commune que le moteur ne calcule pas reste en gris, est exclue des chiffres, et la ligne « Couverture du calcul » dit combien de communes portent les moyennes.

Sans `API_BASE_URL`, ou si l'API ne répond pas, l'application revient à `core/mock_engine.py` : trajets estimés à vol d'oiseau, tous affichés comme « exemple », avec un bandeau.

### Ce qu'il faut côté moteur pour la vue nationale

- **Activer les 12 régions** dans `config/app.yaml` (un fichier par région dans `config/regions/`). Les trajets routiers existent déjà pour 1 502 communes.
- **Étendre le ressort des tribunaux** (décret 2.23.665) au-delà de Drâa-Tafilalet et Fès-Meknès : sans lui, le casier judiciaire n'est calculé que pour 319 communes sur 1 503.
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
