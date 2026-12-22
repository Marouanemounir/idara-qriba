# Idara Qriba

Le bon guichet, le trajet, le coût et les pièces d'une démarche, avant de partir.

## Lancer
```powershell
.venv\Scripts\python.exe -m uvicorn idara.api:app --app-dir src --port 8000 --no-access-log
```
Chat : http://127.0.0.1:8000 ; documentation de l'API : http://127.0.0.1:8000/docs

Les clés Groq et NVIDIA sont facultatives : copier `.env.example` en `.env`, puis les y coller.

## Tester
```powershell
.venv\Scripts\python.exe -m pytest -q
```

## Pour le tableau de bord
| Route | Rôle |
|---|---|
| `/cout?commune=&demarche=` | Calcul détaillé. Réglages : `nb_deplacements`, `tarif_km`, `valeur_heure` |
| `/fiche/{commune}` | Toutes les démarches d'une commune |
| `/communes`, `/demarches`, `/sources` | Listes, sources et hypothèses |

| `/carte?demarche=&zone=regions` | GeoJSON prêt à afficher. `zone=national` : une forme par province, vue grossière |
| `/classement?demarche=` | Communes les plus pénalisées. Options : `region` (8 ou 3), `critere` (`cout`, `minutes`), `limite` |
| `/classement?par=demarche` | Démarches classées par coût d'accès, hors frais |
| `/simuler?demarche=&scenario=` | Coût avant et après. Scénarios : `en_ligne`, `un_deplacement`, `guichet_local`. Options : `region`, `communes`, `demandes_pour_1000_hab` |

- `commune` accepte un code HCP ou un nom.
- Identifiants de `demarche` : `passeport`, `cnie`, `cnss`, `acte_naissance`, `acte_deces`, `casier_judiciaire`, `certificat_propriete`.
- `tarif_km` et `valeur_heure` marchent sur `/cout`, `/carte`, `/classement` et `/simuler`.
- Une valeur manquante vaut `null` avec l'étiquette `indisponible`, jamais 0. Sur la carte, l'afficher en gris.
- Les moyennes sont pondérées par la population, sur les seules communes calculées : afficher toujours `communes_calculees`.
- Le gain annuel reste `indisponible` tant que `demandes_pour_1000_hab` n'est pas fourni : nous n'avons aucune donnée de volume.

## Où régler quoi
- `config/hypotheses.yaml` : tarif au km, valeur de l'heure.
- `config/app.yaml` : régions actives.
- `data/fiches/` : une fiche par démarche, avec sa source et sa date.

## WhatsApp
Application séparée (`src/idara/whatsapp.py`, port 8001), lancée par `lancer_whatsapp.py`. Guide : [docs/whatsapp.md](docs/whatsapp.md).

## Tribunaux
9 tribunaux absents des données ouvertes ont été ajoutés d'après le décret 2.23.665 (`data/corrections/`). Le tribunal affiché est celui du ressort de la commune.
Ordre pour tout recalculer : `build_processed.py`, `add_offices.py`, `build_distances.py` (OSRM doit tourner sur le port 5000).
Pour confirmer un tribunal : mettre `sûr` dans la colonne `confiance` de `tribunaux_ajoutes.csv`.

## Guichets OpenStreetMap
14 guichets absents des données ouvertes (8 caïdats ou annexes, 6 postes de police) viennent d'OpenStreetMap : `data/corrections/guichets_osm.csv`. Gendarmeries et points sans nom sont exclus. Même colonne `confiance` que pour les tribunaux.

## Limites
- Départ du centre de la commune, pas du douar. Attente au guichet non comptée.
- Caïdats, postes de police et mairies manquent dans certaines communes : le bot le dit.
- Le français des pièces est notre traduction du texte arabe officiel.
