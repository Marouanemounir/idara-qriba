# WhatsApp (bac à sable 360dialog)

Chemin d'un message : WhatsApp → 360dialog → tunnel Cloudflare → `idara.whatsapp` (port 8001) → 360dialog → WhatsApp.
Twilio n'offre pas d'essai gratuit au Maroc, d'où ce choix.

## Une seule fois
1. Depuis le téléphone de la démo, envoyer `START` au +55 11 4673-3492 (https://wa.me/551146733492?text=START).
2. Mettre la clé reçue dans `.env`, ligne `D360_API_KEY=`. Jamais dans un chat ni dans git.
3. Installer cloudflared : `winget install --id Cloudflare.cloudflared`.

## À chaque démonstration
```powershell
.venv\Scripts\python.exe -X utf8 lancer_whatsapp.py
```
Attendre `PRÊT`, puis écrire au même numéro (+55 11 4673-3492) depuis le téléphone lié à la clé.
La commande ouvre le tunnel et enregistre elle-même la nouvelle adresse chez 360dialog. Laisser le terminal ouvert et empêcher la mise en veille. `Ctrl+C` pour arrêter.

## Limites du bac à sable
- **25 envois au total**, essais compris. Au-delà, erreur 429 et plus de réponse.
- **Un seul téléphone**, celui qui a envoyé `START`.
- Environnement de test seulement : le dire au jury. Une vraie mise en service demande un compte WhatsApp Business.

Source : https://docs.360dialog.com/docs/get-started/sandbox (consultée le 21/12/2026).

## En cas de panne
| Affichage du terminal | Que faire |
|---|---|
| `clé refusée` (401) | Vérifier `D360_API_KEY` dans `.env` et relancer |
| `téléphone non lié à la clé` (403) | Écrire depuis le téléphone qui a envoyé `START` |
| `quota … épuisé` (429) | Passer au plan B |
| Rien ne s'affiche quand on écrit | Relancer la commande |
| Rien ne marche | Plan B : chat web sur http://localhost:8000 |

Si la clé a fuité, envoyer `NEW KEY` au même numéro : l'ancienne est coupée aussitôt.

## Vie privée
- Notre serveur n'écrit ni numéro ni message, sur le disque ou dans le journal.
- Le contexte (codes de la commune et de la démarche, langue) reste 10 minutes en mémoire vive, sous une empreinte du numéro. Il disparaît à l'arrêt.
- WhatsApp et 360dialog ont leurs propres règles : ne pas dire que « rien n'est stocké nulle part ».
- Les phrases que les règles locales ne comprennent pas partent vers Groq ou NVIDIA, numéros masqués.
- Le webhook est protégé par une adresse secrète, tirée au hasard à chaque lancement.
