<div align="center">

<img src="docs/captures/site_accueil.webp" alt="Page d'accueil d'Idara Qriba : « Quelle démarche, dans quelle commune ? »" width="840">

# Idara Qriba

**Le bon guichet, le trajet, le coût et les pièces, avant de partir.**

Un assistant pour les habitants et un tableau de bord pour les décideurs, sur les mêmes données ouvertes du Maroc.

[Le projet](#le-projet) · [Captures](#captures) · [Démarrage](#démarrage-rapide) · [Architecture](#architecture) · [API](#api) · [Fiabilité](#fiabilité-des-données) · [Limites](#limites-connues)

</div>

## Le projet

Pour une démarche administrative, un habitant loin des guichets perd du temps et de l'argent : mauvais bureau, pièce oubliée, deuxième trajet. Ce coût d'accès n'est pas mesuré, donc il manque aux décisions de mise en ligne des services.

Idara Qriba répond aux deux besoins avec un seul moteur de calcul :

| | Assistant | Tableau de bord |
|---|---|---|
| **Pour qui** | Les habitants | Les ministères, l'ADD et les communes |
| **Question** | Où aller, avec quoi, pour combien ? | Où et quoi mettre en ligne en premier ? |
| **Accès** | Site web, Telegram | Application web |
| **Langues** | Français et darija, à l'écrit ou à la voix | Français |

**Exemple.** Une personne née à Imilchil, et qui y habite, demande son casier judiciaire au tribunal d'Er-Rich, à 139 km et 2 h 55 de route. Le timbre coûte 10 DH, mais le dossier revient à **253 DH** avec le transport et le temps passé en route. L'assistant signale aussi que la demande peut se faire en ligne.

### En chiffres

| Couverture | |
|---|---|
| Communes | 1 503, et 41 arrondissements des grandes villes |
| Guichets localisés | 17 559 |
| Démarches avec une fiche complète | 109 |
| Démarches du catalogue officiel (réponse partielle) | 2 533 |
| Communes aux guichets vérifiés à la main | 319 (Drâa-Tafilalet et Fès-Meknès) |

## Captures

### L'assistant

<table>
<tr>
<td width="33%"><img src="docs/captures/mobile_accueil.webp" alt="Accueil sur téléphone"></td>
<td width="33%"><img src="docs/captures/mobile_reponse.webp" alt="Réponse en français pour un casier judiciaire à Imilchil"></td>
<td width="33%"><img src="docs/captures/mobile_darija.webp" alt="Réponse en darija pour une carte nationale à Ouarzazate"></td>
</tr>
<tr>
<td align="center">Accueil</td>
<td align="center">Réponse en français</td>
<td align="center">Réponse en darija</td>
</tr>
</table>

<img src="docs/captures/site_reponse.webp" alt="Réponse complète : trajet, guichet, pièces à apporter et détail du coût, chaque valeur avec son étiquette">

### Le tableau de bord

**Carte** : où l'éloignement des guichets pèse le plus.

<img src="docs/captures/tableau_carte.webp" alt="Carte des 1 503 communes selon le temps de trajet jusqu'au guichet">

<table>
<tr>
<td width="50%"><img src="docs/captures/tableau_classement.webp" alt="Classement des démarches selon leurs frais officiels et leur coût caché"></td>
<td width="50%"><img src="docs/captures/tableau_simulateur.webp" alt="Simulateur : gains si une démarche passe en ligne"></td>
</tr>
<tr>
<td><b>Classement</b> : quelles démarches mettre en ligne en premier</td>
<td><b>Simulateur</b> : ce que l'on gagne en ligne, avec un guichet mobile ou un relais</td>
</tr>
</table>

**Fiche commune** : population, pauvreté et accès aux guichets, à imprimer.

<img src="docs/captures/tableau_fiche.webp" alt="Fiche de la commune d'Imilchil">

## Démarrage rapide

**Il faut** : Windows, [Python 3.12](https://www.python.org/downloads/) et Git. Les données préparées sont déjà dans le dépôt.

**1. Récupérer le projet**

```powershell
git clone https://github.com/Marouanemounir/idara-qriba.git
cd idara-qriba
```

**2. Installer les deux environnements** (séparés, car leurs bibliothèques demandent des versions différentes)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
py -3.12 -m venv dashboard\.venv
dashboard\.venv\Scripts\python.exe -m pip install -r dashboard\requirements.txt
```

**3. Lancer** : double-cliquer sur `Lancer_Idara_Qriba.bat`. Pour tout arrêter : `Arreter_Idara_Qriba.bat`.

| Service | Adresse |
|---|---|
| Assistant | http://127.0.0.1:8000 |
| Tableau de bord | http://127.0.0.1:8501 |
| Documentation de l'API | http://127.0.0.1:8000/docs |

<details>
<summary><b>Lancer une seule partie</b></summary>

Assistant et moteur :

```powershell
.venv\Scripts\python.exe -m uvicorn idara.api:app --app-dir src --port 8000 --no-access-log
```

Bot Telegram (texte et vocal), avec `TELEGRAM_TOKEN` dans `.env` :

```powershell
.venv\Scripts\python.exe -X utf8 lancer_telegram.py
```

Tableau de bord seul : voir [dashboard/README.md](dashboard/README.md).

</details>

### Configuration

Sans aucune clé, l'assistant répond déjà aux questions écrites simples. Pour le reste, copier `.env.example` en `.env` et remplir ce qui est utile. Le fichier `.env` ne va jamais dans git.

| Variable | Rôle |
|---|---|
| `GROQ_API_KEY` | Comprendre les phrases plus libres ; obligatoire pour la voix |
| `MISTRAL_API_KEY` | Meilleure écoute de la darija, et secours pour la compréhension |
| `NVIDIA_API_KEY` | Deuxième secours pour la compréhension |
| `TELEGRAM_TOKEN` | Bot Telegram |
| `DASHBOARD_URL` | Lien du site vers le tableau de bord (rempli par le lanceur) |
| `API_BASE_URL`, `SITE_URL` | Côté tableau de bord : adresses du moteur et de l'assistant |

Les hypothèses de calcul se règlent dans [config/hypotheses.yaml](config/hypotheses.yaml).

## Architecture

```mermaid
flowchart LR
    H([Habitants]) --> S[Site web] & T[Bot Telegram]
    D([Décideurs]) --> B[Tableau de bord<br>Streamlit]
    S & T --> C[Compréhension<br>règles, puis modèle de langue]
    C --> M[Moteur de calcul<br>FastAPI]
    B --> M
    M --> F[(Fiches et catalogue<br>des démarches)]
    M --> G[(Communes, guichets<br>et trajets)]
```

- **Le modèle de langue ne fait que classer** la question : quelle démarche, quelle commune. Il n'écrit jamais la réponse, qui vient des fiches et du calcul.
- **Les trajets sont calculés à l'avance** par la route avec OSRM et OpenStreetMap.
- **Le tableau de bord marche sans le moteur** : il affiche alors la dernière sauvegarde, avec sa date.

### Calcul du coût

```
coût = frais + nombre de déplacements × (transport + temps perdu)
```

| Élément | Valeur par défaut | Nature |
|---|---|---|
| Frais | Fiche de la démarche | Officiel |
| Distance et durée | Trajet par la route jusqu'au guichet | Calculé |
| Transport | 0,5 DH/km en grand taxi partagé ou car, 6 DH au minimum | Hypothèse |
| Temps | 17,92 DH par heure (SMIG horaire 2026) | Hypothèse |
| Déplacements | 1 ou 2 selon la démarche | Hypothèse |

Détail et exemples : [docs/calcul_cout_dashboard.md](docs/calcul_cout_dashboard.md).

### Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `src/idara/` | Moteur, API, compréhension, voix, bots |
| `web/` | Site de l'assistant |
| `dashboard/` | Tableau de bord |
| `config/` | Hypothèses, régions, noms courants |
| `data/` | Données brutes, corrections sourcées, fiches et tables prêtes |
| `pipeline/` | Scripts qui fabriquent les données à partir des sources |
| `tests/` | Tests du moteur, du bot et du site |
| `docs/` | Rapports, dictionnaire de données, notes |

## API

| Route | Rôle |
|---|---|
| `GET /cout?commune=&demarche=` | Guichet, trajet et coût détaillé |
| `GET /carte?demarche=&zone=` | Une démarche sur toutes les communes |
| `GET /classement` | Communes ou démarches classées par coût d'accès |
| `GET /simuler?demarche=&scenario=` | Coût avant et après une mesure |
| `GET /fiche/{commune}` | Toutes les démarches d'une commune |
| `GET /communes`, `/demarches`, `/sources` | Listes, sources et hypothèses |

```powershell
curl.exe "http://127.0.0.1:8000/cout?commune=Imilchil&demarche=casier_judiciaire"
```

Tous les paramètres : [docs/notes_techniques.md](docs/notes_techniques.md#routes-de-lapi).

## Fiabilité des données

- **Une étiquette par valeur** : officiel, calculé, hypothèse ou indisponible.
- **Le guichet compétent, pas le plus proche.** S'il est inconnu, la réponse est « je ne sais pas ».
- **« À confirmer »** signale les guichets non vérifiés, donc tous ceux hors de Drâa-Tafilalet et de Fès-Meknès.
- **Source et date** accompagnent chaque fiche de démarche.

| Source | Utilisation |
|---|---|
| [Idarati](https://www.idarati.ma), portails de la Justice et de l'ANCFCC | Démarches, frais, pièces |
| [data.gov.ma](https://data.gov.ma) | Guichets, catalogue 2025, Watiqa |
| Haut-Commissariat au Plan (HCP) | Population, pauvreté, codes des communes |
| Décret n° 2.23.665 | Tribunal compétent de chaque commune |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Routes et guichets manquants |

Liste complète avec dates, licences et empreintes : [docs/downloads.md](docs/downloads.md).

### Vie privée

L'assistant ne demande que la démarche et la commune. Notre serveur n'enregistre ni les messages, ni les numéros, ni la voix (loi 09-08). Pour comprendre une phrase libre ou un vocal, il l'envoie à des services externes (Groq, Mistral, NVIDIA) ; la réponse parlée passe par Mistral ou Microsoft.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Pour les tests du tableau de bord, la même commande se lance depuis `dashboard/` avec son propre environnement. Les tests couvrent notamment la formule de coût, le guichet compétent et le « je ne sais pas ».

## Limites connues

- Le trajet part du centre de la commune, pas du douar. L'attente au guichet et celle du taxi ne sont pas comptées.
- Des guichets manquent dans les données ouvertes. Le passeport n'est calculé que pour 155 communes, et l'acte de naissance pour 608. Détail : [docs/couverture_guichets.md](docs/couverture_guichets.md).
- La traduction française des pièces et les textes en darija restent à relire.
- Le projet tourne en local : il n'est pas encore hébergé.
- WhatsApp est développé, mais Meta demande d'abord de vérifier l'entreprise.

## Documentation

| Document | Sujet |
|---|---|
| [Notes techniques](docs/notes_techniques.md) | API complète, voix, tribunaux, NARSA, arrondissements, recalcul des données |
| [Tableau de bord](dashboard/README.md) | Vues, moteur, données |
| [Rapport sur les données](docs/data_report.md) | Qualité des sources et choix des régions |
| [Dictionnaire de données](docs/data_dictionary.md) | Colonnes de chaque fichier |
| [WhatsApp](docs/whatsapp.md) | Installation du canal |

## Auteurs

Projet réalisé par Marouane Mounir et Hiba Ouafi.

| | Rôle |
|---|---|
| [Marouane Mounir](https://github.com/Marouanemounir) | Moteur de calcul, données, assistant |
| [Hiba Ouafi](https://github.com/hibahypen) | Tableau de bord |

Projet né au 3<sup>e</sup> Hackathon Open Data (ADD, ENSIAS Rabat, 21 et 22 décembre 2026), thème « Gouvernance et services publics ».

## Licences

Le code n'a pas encore de licence : sa réutilisation demande l'accord des auteurs. Les données gardent la licence de leur source, notamment l'ODbL pour data.gov.ma et OpenStreetMap. La police Alexandria est sous licence OFL.
