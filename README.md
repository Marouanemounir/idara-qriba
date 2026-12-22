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

## Données d'exemple et API

Tant que le moteur de calcul n'est pas branché, l'application utilise `core/mock_engine.py`. Ce module répond exactement comme le contrat d'API. Ses temps de trajet sont des estimations grossières : distance à vol d'oiseau jusqu'au guichet le plus proche du bon type, × 1,35, à 45 km/h. Ils s'affichent tous comme « exemple ».

Pour brancher l'API, copiez `.env.example` en `.env` et renseignez `API_BASE_URL`. Le bandeau « données d'exemple » disparaît alors, et les pastilles reprennent les étiquettes envoyées par l'API. Si l'API ne répond pas, l'application revient aux données d'exemple et le signale.

Le dossier `mock/` contient une réponse d'exemple par endpoint, pour le développement du moteur :

```powershell
.venv\Scripts\python.exe scripts\export_mock.py
```

### Ajouts proposés au contrat

Le tableau de bord sait s'en passer, mais ils évitent des calculs en double :

- `GET /carte` : `temps_min` et `cout_dh` par commune ; `kpis.temps_median_min`, `kpis.population_totale`, `kpis.communes_prioritaires`.
- `GET /fiche/{code}?demarche=` : la démarche utilisée pour le bloc « accès au guichet ».
- `POST /simuler` : paramètres `dossiers_an`, `nb_guichets` et `attente_min` ; réponse `communes_desservies` et `dossiers_an`.
- Étiquettes par champ plutôt que par commune : la population est officielle, le temps de trajet est calculé.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Ils vérifient que les réponses suivent le contrat. Avec `API_BASE_URL` défini, les mêmes tests interrogent la vraie API.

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
