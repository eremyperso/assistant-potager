# rejeu-saison-gaston

maj : 27/12/2026 · branche : epic-23-gaston-autonome · US : aucune

## Objectif
Évaluer le bot et Gaston sur la saison 2026 (135 gestes imposés). Deux voies : à la main sur Telegram (en cours) et rejeu
automatique de Gaston avec un juge, « la même chose » que G2 (demande du porteur, 27/12).
Tout est dans `docs/TESTS SAISON 2026/` (README), commité le 27/12, non poussé.

## 2e passage à la main (le porteur joue, Claude note)
- Fichier : `SCENARIO_SAISON_2026_resultats_telegram_manuel.md`. **En pause à 74/135** (46 ✅ / 3 🟠 / 25 ❌),
  reprise à l'étape 75.
- Méthode : le porteur dicte « n ok / ko + raison » ; cocher, noter sa raison sans l'interpréter, tenir le total, donner
  l'étape suivante ; signaler un écart avec l'attendu au lieu de trancher ; ne rien corriger.
- 27/12 (porteur) : Telegram, car Gaston dans la PWA est trop limité ; « 1 sachet » noté « 1 graine » est accepté ✅
  (❌ au 1er passage).
- En suspens : points 72, 27 et haricots, écrits en tête du fichier de résultats.
- Constats à retenir : un semis direct sans quantité connue bloque les récoltes en pièces (0 plant), « 1 sachet » les
  bloque à 1 (radis, carottes) ; les récoltes de salades ne semblent pas retirées des batavia (non vérifié en base).
- Nom du potager du 2e passage non donné : rien n'est recoupé en base.

## 1er passage (messages reformulés par Claude)
41 / 55 / 39 après recoupement en base (« Jardin des Antilles »). Détail : le rapport comparatif du même dossier.

## Rejeu automatique (aucun passage réel)
- `tools/rejouer_saison.py`, `tools/jeu_evaluation/saison.py`, `tests/corpus/scenario_saison_2026.json`,
  `tests/test_saison_rejeu.py` (30 verts).
- `--simule` (factice parfait) : 61 % du premier coup, 73 % au final. `--verifier` : 3 refus connus (33, 75, 125).
- Sans modèle : Gaston ne propose ni levée, vente, perte en pépinière, déplacement, clôture, protection, paillage,
  amendement, désherbage, taille, tuteurage, ni correction ; « Confirmer » une mise en godet est refusé.
- Choix de Claude à confirmer : Gaston Small 4, juge Large 3, seuils 80 / 85 %, potager jetable de `potager_test`.
- 27/12 (porteur) : 135 gestes exactement ; on ne corrige rien dans Gaston, on constate (`gaston-autonome`).

## Idée non décidée
Faire jouer un jardinier débutant par un petit modèle (Haiku), 30 gestes, 2 reformulations au plus : proposé par Claude
le 27/12, le porteur a préféré tester à la main.

## À décider (porteur)
1. Accord pour un passage automatique : 851 appels au plus, ≈ 1,20 $. Sans réponse.
2. Seuils 80 / 85 % hors d'atteinte (plafond ≈ 73 %) : les garder ou lire les écarts ?
3. Session Telegram de test affichée en clair le 27/12 : à terminer dans Telegram puis recréer. Fait ou non : inconnu.

## Pièges
- `.env.test` n'active pas le moteur `capacites` : l'outil le force. Clé de mesure lue dans `.env.dev`.
- Ne jamais afficher un `.env`, même masqué.
- Un attendu changé dans le scénario ne suit pas dans le JSON ; un message changé, si.

## Prochaine étape
Étape 75 du passage à la main : `le 01/07/26 fin des salades feuille de chene, jai tout enlevé` (attendu : fin de culture
salades, Planche salades ; dire qu'il n'y a plus rien est accepté).

## À lire pour reprendre
- Le fichier de résultats : l'en-tête, puis les lignes à partir de l'étape 75.
- Pour l'automatique seulement : `docs/domaines/evaluation-compagnon.md`, « Rejeu d'une saison imposée ».
