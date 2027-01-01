# rejeu-saison-gaston

maj : 31/12/2026 · branche : epic-23-gaston-autonome · US : développement suivi dans `epic-24` · INC-028 à 031

## Objectif
La saison 2026 (135 phrases) échoue sur Telegram : obtenir ce que demande la fiche de recette, avec « une logique humaine ».
Dossier : `docs/epic-24-un-seul-lecteur/` (3e passage à la main : 64 ✅ · 21 🟠 · 50 ❌ ; audit : `AUDIT_ET_PLAN_UN_SEUL_LECTEUR.md`).

## État (mesure de la saison)
- `rejouer_saison.py --simule` : 100 % (fiches tirées des attendus) ; `--ancien` : 73 % (avant l'US-395).
- Essai de lecture : saison 94 puis 97 %, phrases nouvelles 92 % (Large 4, réflexion basse).
- Rien de branché sur Telegram ni la PWA : le prochain passage attend l'US-396 (voir `epic-24`).

## Réserves de la QA de l'US-394
Revues par le porteur le 31/12. À garder en tête :
- Étape 75 : la récolte de salade sans variété (65) n'est pas imputée aux variétés.
- Ancien chemin : « donné » est encore un mot de la vente ; un don dit aujourd'hui sur Telegram se note « Vente »
  (résolu quand l'US-396 sera active).

## À décider (porteur)
Attendus ambigus (56, 59, 65, 88, 97, 113, 114, 127) ; sort des US-345, 382, 383 ; verdicts 127 (❌) et 91 (🟠) ;
INC-028 et 030 ; session Telegram de test à fermer.

## Décisions du porteur (recette)
- Son verdict prime ; une étape réussie après reformulation est 🟠.

## Pièges
- Ne jamais lire ni afficher les phrases nouvelles (`reformulations_gaston/`, hors dépôt, ni les réponses des rapports
  « reformulations »). Ne pas retoucher les attendus au vu d'un résultat.

## Prochaine étape
Après l'US-396 : recette du porteur sur les étapes 11 à 41.

## À lire pour reprendre
`docs/epic-24-un-seul-lecteur/AUDIT_ET_PLAN_UN_SEUL_LECTEUR.md` ; `docs/contextes/epic-24.md`.
