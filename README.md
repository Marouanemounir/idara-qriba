# Idara Qriba

Le bon guichet, le trajet, le coût et les pièces d'une démarche, avant de partir.

## Tout lancer
Double-cliquer sur **`Lancer_Idara_Qriba.bat`** : site et moteur sur http://127.0.0.1:8000, tableau de bord sur http://127.0.0.1:8501. `Arreter_Idara_Qriba.bat` arrête les deux.

| Partie | Pour qui | Dossier |
|---|---|---|
| Site et bot | Habitants | `web/`, `src/idara/` |
| Tableau de bord (Hiba) | Ministères, ADD, communes | `dashboard/`, voir [son README](dashboard/README.md) |
| Moteur de calcul | Les deux | `src/idara/`, `data/` |

Deux environnements Python séparés, car leurs bibliothèques demandent des versions différentes. Celui du tableau de bord :
```powershell
py -3.12 -m venv dashboard\.venv
```
```powershell
dashboard\.venv\Scripts\python.exe -m pip install -r dashboard\requirements.txt
```

Liens entre les deux : `DASHBOARD_URL` (site vers tableau de bord, liens cachés si vide) et `SITE_URL` (tableau de bord vers site ; par défaut, l'adresse du moteur).

## Lancer le site seul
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
| `/carte?demarche=&zone=toutes` | Les 1 503 communes, sans formes, utilisé par le tableau de bord. Seulement le guichet compétent : jamais de guichet de remplacement. `a_confirmer` est rempli hors des deux régions vérifiées |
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
- `data/fiches/` : les 28 fiches les plus demandées, écrites à la main, avec leur source et leur date.
- `config/fiches_officielles.yaml` : les 81 autres fiches complètes (voir plus bas).

## WhatsApp
Application séparée (`src/idara/whatsapp.py`, port 8001), lancée par `lancer_whatsapp.py`. Guide : [docs/whatsapp.md](docs/whatsapp.md).

## Site web (25/12/2026)
Page de chat : `web/index.html`, `web/app.css`, `web/app.js`, servis par l'API (`/` et `/static`). En français ou en darija, sans dépendance à un autre site.
- Logos et police : `web/assets/`, fabriqués par `pipeline/build_web_assets.py` à partir des deux logos à la racine. Police Alexandria (arabe et latin), licence libre OFL jointe.
- La fiche affichée reprend le champ `resultat` de `/chat` : mêmes valeurs et mêmes étiquettes que le texte du bot.
- « Toutes les démarches » envoie l'identifiant de la fiche, car certains titres officiels ne sont pas reconnus comme message.

## Vocal (chat web)
Bouton « Parler » sur http://localhost:8000 : question orale en darija ou en français, réponse écrite et lue à voix haute (`src/idara/voice.py`).
- Écoute : Voxtral (`voxtral-small-transcribe-3-1`, si `MISTRAL_API_KEY`) écrit la darija telle qu'elle est dite ; Whisper `large-v3` sur Groq (`GROQ_API_KEY` obligatoire) vérifie que quelqu'un parle et sert de secours. Voix : `edge-tts`, client gratuit non officiel des voix marocaines de Microsoft, pour la démo seulement.
- Voix clonée (Mistral `voxtral-mini-tts-3-1`, 13 $ par million de caractères au 22/12/2026) : `MISTRAL_API_KEY` dans `.env`, puis un enregistrement de 10 à 30 s d'une personne **qui a donné son accord** dans `data/voix_reference/` (exclu de git), puis `pipeline/try_mistral.py`. En cas de panne, la voix précédente reprend.
- Voix darija préparée : `pipeline/build_voice.py` enregistre dans `data/processed/voix/` les phrases des questions de `config/questions_demo.txt` (modèle `medmac01/darija_xtt_2.0`, licence non indiquée par l'auteur : démo seulement). Une réponse dont une phrase manque garde la voix en ligne.
  Le service hébergé gratuit s'arrête après quelques phrases par jour : `build_voice.py --colab` écrit `colab/voix_darija.ipynb` à lancer sur Google Colab (GPU T4 gratuit), puis `build_voice.py --import voix.zip` garde les meilleures prises.
- Voix d'homme au lieu de la voix de femme : `VOIX_DARIJA=ar-MA-JamalNeural` dans `.env`.
- Essais du 22/12/2026 sur des audios de synthèse : MoulSot v0.3 (démo en ligne, sans carte graphique) 22 s et Imilchil mal reconnu, Whisper 1 s et correct. Voix XTTS darija en ligne : 1 échec sur 3 et mots déformés. À réévaluer avec un serveur à carte graphique.
- L'audio n'est ni enregistré ni journalisé chez nous, mais la voix part chez Groq et le texte lu chez Microsoft.
- Le micro ne marche que sur `localhost` ou en HTTPS.
- Telegram (`TELEGRAM_TOKEN`, donné par @BotFather) : `.venv\Scripts\python.exe -X utf8 lancer_telegram.py`. Un vocal reçoit une note vocale avec un texte court (guichet, coût, pièces, source) ; un texte reçoit la réponse complète. Pas d'adresse publique à ouvrir.
- WhatsApp par Meta (`WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`) : un vocal reçoit une réponse écrite et une réponse audio. `lancer_whatsapp.py` enregistre l'adresse tout seul ; `--360dialog` force le canal de secours, en texte seul. Essai du 22/12/2026 : messages reçus, mais Meta bloque les réponses tant que l'entreprise n'est pas vérifiée (erreur 131031).
- WhatsApp : le bac à sable 360dialog ne laisse pas télécharger les vocaux reçus (essai du 22/12/2026, codes 401 et 404). Le bot y demande d'écrire.

## Tribunaux
9 tribunaux absents des données ouvertes ont été ajoutés d'après le décret 2.23.665 (`data/corrections/`). Le tribunal affiché est celui du ressort de la commune.
Ordre pour tout recalculer : `build_processed.py`, `add_offices.py`, `region_stats.py`, `add_national_courts.py`, `build_distances.py`, `add_national_courts.py` encore (la première fois pour placer les tribunaux, la seconde pour leurs trajets), `add_arrondissements.py` (OSRM doit tourner sur le port 5000).
Pour confirmer un tribunal : mettre `sûr` dans la colonne `confiance` de `tribunaux_ajoutes.csv`.

## Guichets OpenStreetMap
14 guichets absents des données ouvertes (8 caïdats ou annexes, 6 postes de police) viennent d'OpenStreetMap : `data/corrections/guichets_osm.csv`. Gendarmeries et points sans nom sont exclus. Même colonne `confiance` que pour les tribunaux.

## Couverture nationale (version 2, 22/12/2026)
- 109 fiches complètes (28 au départ), 1 503 communes et 41 arrondissements. Guichets vérifiés dans 319 communes (Drâa-Tafilalet, Fès-Meknès) ; ailleurs, chaque guichet porte « à confirmer ». `couverture_nationale: false` dans `config/app.yaml` revient aux deux régions. Le tableau de bord reste sur les deux régions vérifiées.
- Tribunal compétent : `data/corrections/ressort_national.csv`, 1 063 communes au nom exactement identique dans le décret 2.23.665 (la même méthode redonne les 319 communes validées sans écart), puis `pipeline/add_national_courts.py` après `build_distances.py`. 32 sièges sont placés au centre de leur commune. Sans correspondance exacte : « je ne sais pas ».
- Frais variables (NARSA, urbanisme) : pas de total inventé, seulement le coût des déplacements.
- Compréhension : règles locales, Groq, puis Mistral (`mistral-small-latest`) et NVIDIA en secours. Quand un secours comprend, le bot demande confirmation.
- Sans fiche complète : certificat de résidence, mariage, RSU (voir le catalogue officiel ci-dessous).

## Catalogue officiel (24/12/2026)
Sans fiche complète, le bot cherche dans la liste officielle d'Idarati (2 533 démarches, 2 209 titres), propose 5 titres au plus, et la personne choisit. La réponse donne l'administration, les frais et le lieu de dépôt s'ils sont connus, et le lien. Pièces, délai, trajet et coût : « je ne sais pas ».
- Titres, administrations et liens : liste publique du portail (`data/raw/idarati_liste/`). Frais et lieux : fichier ouvert du 28/10/2025 (ODbL). 74 démarches n'ont pas de frais dans nos données.
- Titres français : `catalogue_fr.csv` (traduction automatique, 2 137 titres, non relue) et `catalogue_fr_communes.csv` (72 titres écrits par un assistant IA, à relire). Le titre arabe officiel est toujours affiché avec.
- Mots de tous les jours à ajouter : `config/alias_demarches.yaml`.
- Recalculer : `build_catalogue.py` ; après une mise à jour du fichier ouvert, `translate_titles.py` d'abord.

## Fiches complètes ajoutées (25/12/2026)
81 démarches des habitants (CNSS, état civil, urbanisme, permis et véhicules, conservation foncière) ont maintenant les pièces, le guichet, les frais, le délai et le coût : 109 fiches complètes au total.
- Source : fiches publiques d'Idarati, 81 seulement, avec l'accord d'un membre de l'ADD rapporté par l'équipe. Garder une trace écrite de cet accord.
- `config/fiches_officielles.yaml` règle chaque fiche, `data/corrections/pieces_fr.csv` contient les 293 pièces en français (**traduites par un assistant IA, à relire**). Le texte arabe officiel est affiché aux questions en arabe.
- Le portail coupe certains textes longs à 255 caractères : la traduction finit alors par « … ».
- `nb_deplacements` est notre hypothèse : 1 si le dossier est seulement déposé ou réglé tout de suite, 2 s'il faut revenir.
- Recalculer : `download_procedures.py`, `build_sheets.py`, puis `build_catalogue.py`. `build_sheets.py` s'arrête si une pièce n'est pas traduite ou si un montant n'est pas dans le texte officiel ; les tests vérifient aussi les délais et les numéros d'imprimés.
- Le bot trouve ces fiches par le catalogue et par la ligne `aussi` (façons courantes de demander). Il liste encore les 28 principales, et seules celles-ci sont envoyées au modèle de langue.
- API : `/demarches`, `/fiche/{commune}` et `/classement?par=demarche` gardent les 28 fiches ; `toutes=true` donne les 109. `/cout` et `/carte` acceptent toutes les fiches.

## Toutes les communes et les arrondissements (25/12/2026)
- Sidi Mohamed Benmansour (Kénitra), la seule commune sans position, part maintenant du village du même nom dans OpenStreetMap (`data/corrections/points_ajoutes.csv`).
- 41 arrondissements : Tanger, Fès, Rabat, Salé, Casablanca, Marrakech. État civil et caïdat : seulement un guichet situé dans l'arrondissement, sinon « adresse absente » (5 sans bureau connu, 4 sans annexe connue). Tribunal : celui de la ville. Tout est « à confirmer », même à Fès.
- Le point de départ est le quartier du même nom dans OpenStreetMap (35), sinon le centre des services publics de l'arrondissement (6, hypothèse).
- Sans la ville, le bot demande confirmation (« Agdal » : Fès ou Rabat ?). Autres noms : `config/arrondissements.yaml`.
- Les arrondissements restent hors du tableau de bord : leurs habitants sont déjà comptés dans la ville.
- Faux guichets écartés (`NOT_A_DESK` dans `build_processed.py`) : confédération de transporteurs, bureau d'autorisations de marchandises, polycliniques CNSS, salle sportive, médiathèque.
- Guichets connus par région : `docs/couverture_guichets.md` et `docs/trous_guichets.csv` (`pipeline/coverage_report.py`).

## Centres NARSA (25/12/2026)
- La NARSA ne publie pas de liste avec adresses que nous ayons trouvée : 44 provinces restent sans centre connu, le bot y répond « je ne sais pas ».
- Ajoutés : Kénitra, Settat, Berkane, Guercif, Chtouka-Aït Baha (OpenStreetMap, « position à confirmer », dans `guichets_osm.csv`) ; Ouarzazate et Agadir étaient dans les données ouvertes mais mal classés.
- `data/corrections/narsa_presence.csv` : 7 provinces où des marchés publics de 2026 prouvent des locaux NARSA, sans adresse. À compléter en premier.
- `data/corrections/ressort_narsa.csv` : Fahs-Anjra et M'diq-Fnideq dépendent de Tanger ou de Tétouan (Cour des comptes, 2018), sans que le texte dise lequel. Écrire `sûr` dans `confiance` pour l'utiliser.

## Coût de transport (22/12/2026)
- Par défaut : une place en grand taxi partagé ou en car, 0,5 DH/km, 6 DH au minimum, 0 DH à moins de 1 km (à pied). La réponse montre aussi l'argent à sortir, et le prix en voiture personnelle ou taxi entier (3 DH/km).
- 0,5 DH/km est l'arrondi de la médiane de 16 trajets connus (`data/corrections/tarifs_transport.csv`) : 2 tarifs officiels locaux et 14 estimations de guides. Nous n'avons pas trouvé de tarif national au km.
- API : `transport=partage` (défaut) ou `transport=individuel` sur `/cout`, `/carte`, `/classement` et `/simuler` ; `tarif_km` reste prioritaire.
- Nous ne savons pas si une ligne directe existe entre deux communes : attente du départ et correspondances ne sont pas comptées.

## Limites
- Départ du centre de la commune, pas du douar. Attente au guichet non comptée.
- Caïdats, postes de police et mairies manquent dans certaines communes : le bot le dit.
- Le français des pièces est notre traduction du texte arabe officiel.
