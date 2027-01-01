# Plan d'organisation : épics 20, 23 et 24

*01/01/2027. Validé par le porteur le 01/01/2027. « Acquis » = décidé avant ce plan.*

## Le principe

Un seul moteur, un seul chantier à la fois. L'épic 24 construit le moteur ; l'épic 23 l'ouvre à tout le potager dans la PWA ;
l'épic 20 fournit les mesures pour les questions. Tant que le 24 n'est pas dans la PWA, on ne développe rien dans le 23 ni le 20.

| Épic | Rôle | Statut |
|---|---|---|
| **24** Un seul lecteur | Comprendre et noter, Telegram puis PWA | **Actif, seul** |
| **23** Gaston autonome | Ce que la PWA ne sait pas encore faire, sur le moteur du 24 | En attente de l'US-401 |
| **20** Compagnon, porte G2 | Jeu de 110 cas et juge, pour les questions | G2 fermée sous sa forme actuelle ; le jeu resservira |

Pourquoi fermer G2 : elle note le moteur actuel de la PWA, que l'US-401 doit remplacer.

## Étape 0. Remettre au propre (urgent)

1. **Fait le 01/01.** Commiter les US-395 et 396 (v3.167.0) ; à part : dossier de la saison déplacé, fiches d'incident, outils locaux.
2. **Fait le 01/01.** Pousser la branche `epic-23-gaston-autonome` : sauvegarde, sans déploiement (seul un push sur `dev` déploie).
3. **Avant toute fusion dans `dev`** : renommer les variables `GROQ_…` en `IA_…` dans le `.env` du serveur, et y mettre
   `IA_MODEL` et la clé Mistral. Sans `IA_GROQ_API_KEY`, l'application ne démarre pas. Récupérer aussi le commit 2d8c72d de `dev`.
4. Fusionner dans `dev`, réingérer l'aide. Branche `epic-24-un-seul-lecteur` ouverte le 01/01, avant la fusion.
5. Jira : l'épic 24 existe, US-392, 394, 395 et 396 y sont rattachées. Reste à marquer les US absorbées et à y créer 397 à 401 et 403.

## Étape 1. Finir l'épic 24 (environ 36 points, US-391 comprise)

Six US rédigées le 01/01 dans `backlog/`, à relire par le porteur. S'y ajoute l'US-391, qui reste à l'épic 23.

| Ordre | US | Ce que le jardinier y gagne | Points |
|---|---|---|--:|
| 1 | 397 | Une quantité inconnue reste inconnue, le stock est juste (réduite : l'US-402 en a fait une partie) | 5 |
| 2 | 398 | Un soin ou une récolte se rattache à la bonne culture | 8 |
| 3 | 399 | Des réponses justes aux questions et aux bilans | 5 |
| 4 | 400 | Recette de la saison : au moins 130 étapes sur 135 | 3 |
| 5 | 401 | La PWA passe sur le même moteur, puis arrêt pour essai | 5 |
| 6 | 391 (épic 23) | Les boutons des écrans se confirment dans la PWA, plus sur Telegram | 5 |
| 7 | 403 | Les anciens moteurs sont retirés, sans changement visible | 5 |

- **Arrêt après 400** : le porteur juge Telegram avant que l'on touche à la PWA.
- L'US-401 du plan d'origine est coupée en deux : 401 (brancher la PWA) et 403 (retirer l'ancien moteur).
- **US-391 avancée juste après la 401** (porteur, 01/01) : sinon les boutons des écrans se confirmeraient encore sur Telegram. Telegram reste
  utilisable ; il devient facultatif.
- Les US-395 et 396 ont été validées sur 5 essais, pas sur les étapes 11 à 41 prévues : c'est l'US-400 qui fera la vraie preuve.

## Étape 2. Reprendre l'épic 23, réduit

| US | Sort |
|---|---|
| 345, 381, 382, 383 | Absorbées par le 24 (acquis, plan du 29/12) |
| 388 | Absorbée par l'US-399 (acquis, même plan) |
| 344 | Codée sur l'ancien moteur : pas de second contrôle ; remplacée par l'US-401 |
| 380 | Gardée, réduite à une liste de contrôle, à faire à la reprise, après l'US-403 |
| 391 | Gardée, **avancée à l'étape 1**, entre 401 et 403 |
| 384, 385, 387 | Gardées, réduites : le moteur comprend déjà création de parcelle, correction, annulation, rappel et carnet |
| 386, 389 | Gardées telles quelles |
| 390 | Gardée, dernière : recette de la PWA sans Telegram |

Ordre : 380 → 384 → 385 → 387 → 386 → 389 → 390. L'US-379 (copier les réponses) est indépendante.

## Étape 3. Épic 20

- US-346 et 347 : absorbées par le 24 (acquis).
- Après l'US-401, rejouer les cas de questions du jeu d'évaluation sur le nouveau moteur, avec accord écrit (payant). Les anciens
  scores ne serviront pas de comparaison.
- Le mode d'emploi et le mode « libre » attendent l'US-401 : ils portent sur le moteur qui change.

## Plus tard, à ne pas perdre de vue

La production date du 24/08/2026 : `dev` a 231 commits d'avance sur `main`, et les migrations v31 à v85 sont à passer. Sa mise à
niveau est un chantier à part, à préparer après l'étape 1.
