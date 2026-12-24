# Calcul du coût, version du 22/12/2026 (bot et tableau de bord)

**Formule :** `coût = frais + nb_déplacements × (transport + temps perdu)`

- **Transport (aller-retour)** = 2 × le plus grand de (km aller × 0,5) et 6 DH. Si km aller < 1 : 0 DH (à pied).
- **Temps perdu (aller-retour)** = 2 × (minutes aller ÷ 60) × 17,92 DH
- **Frais** et **nb_déplacements** (1 ou 2) : dans la fiche de chaque démarche (`data/fiches/`).
- **km et minutes** : `route_km` et `minutes` de `data/processed/distances.parquet`.

| Valeur | Montant | Étiquette | Origine |
|---|---|---|---|
| Tarif au km, une place en grand taxi partagé ou en car | 0,5 DH | hypothèse | médiane arrondie de 16 trajets connus (`data/corrections/tarifs_transport.csv`) |
| Prix minimum d'un trajet | 6 DH | hypothèse | plus petit tarif officiel trouvé (Martil-M'diq) |
| Heure perdue | 17,92 DH | hypothèse | SMIG horaire 2026 |
| Voiture personnelle ou taxi entier (comparaison) | 3 DH/km, sans minimum | hypothèse | indemnité kilométrique, égale à 6 places × 0,5 |

**Exemple à retrouver (carte nationale, Imilchil) :** 138,26 km et 173,8 min à l'aller, 75 DH de frais, 2 déplacements.
Transport = 2 × 138,26 × 0,5 = 138,26. Temps = 2 × 173,8 ÷ 60 × 17,92 = 103,81. Total = 75 + 2 × (138,26 + 103,81) = **559,13 DH** (1 941,72 DH en voiture).

**Avec l'API, rien à recalculer :** `/cout`, `/carte`, `/classement` et `/simuler` donnent déjà ce résultat. Ajouter `&transport=individuel` pour la voiture. `tarif_km` et `valeur_heure` restent réglables.

**À respecter à l'écran**
- Guichet inconnu : coût `null`, donc gris et « indisponible », jamais 0.
- Frais variables (NARSA, urbanisme) : pas de total.
- Écrire « estimation », et préciser que l'attente au guichet et l'attente du taxi ne sont pas comptées.
- Remplacer les anciens chiffres à 3 DH/km (exemple : Imilchil, 1 942 DH devient 559 DH).
