# rejeu-saison-gaston

maj : 30/12/2026 · branche : epic-23-gaston-autonome · US : 392, 394 (étape 1 faite) ; 393 absorbée par 394 · INC-028 à 031

## Objectif
Comprendre pourquoi la saison 2026 (135 phrases) échoue sur Telegram, puis obtenir ce que demande la fiche de recette, avec « une
logique humaine ». Dossier : `docs/TESTS SAISON 2026/`.

## État (rien de branché dans l'application)
- 3e passage à la main (potager 33, `potager_dev`) : 64 ✅ · 21 🟠 · 50 ❌, dont 6 non jouées.
- Audit et plan : `AUDIT_ET_PLAN_UN_SEUL_LECTEUR.md`. Le bot n'a pas de quoi noter ce que le modèle comprend ; le moteur PWA relit
  aussi par mots-clés.
- Essai de lecture (modèle + état du potager + 5 échanges + fiche `noter`) : `tools/essai_lecture.py`,
  `tools/jeu_evaluation/lecture.py`. Rapports hors git : `rapports_evaluation/lecture_20261230_*`.
- **US-394, étape 1 développée le 30/12** (PIA-386, En cours) : fiche `app/services/operations/contrat.py`, branchée au seul banc ;
  tests `test_us_394_contrat_lecture.py`. Aucun appel payant. CA8 à CA14 et CA20 : après le GO seulement.
- US-392 et 394 (étape 1) commitées, non poussées.
- **US-392 développée**, sauf CA3, CA4, CA8 (porteur). `--verifier` : 0 défaut ; plafond simulé : 73 %, inchangé.
- **Large 4 réflexion basse**, renoté : 90 % sur la saison (96 avant), 93 % sans les 8 étapes à trancher ; phrases nouvelles 82 %.
  7 fautes venaient de l'ancienne fiche, qui n'avait qu'une case de quantité.
- Les 49 phrases nouvelles ont servi : plus une preuve.

## Décisions du porteur
- Aucun contrôle greffé, aucune réécriture de ce que le modèle a compris, aucune condition sur les mots ; d'autres formulations
  doivent marcher.
- Récolte au-delà du stock ou stock inconnu : **noter et signaler**.
- **Large 4, réflexion basse** ; il s'appuie sur les messages récents et peut poser une question.
- **US-402** livrée (ea41d2a). 135 phrases inchangées ; attendus : US-392, CA10 à 16.
- Poids et nombre dits ensemble (végétatives) : le **nombre** seul est noté. Effet sur la
  saison : étapes 74, 76, 77, 90, 96, 110, 112, 30,5 kg non comptés (76,5 au lieu de 107 ; pommes de terre 0 kg).
- « C'est fini » sur une culture soldée (75, 78, 125) : « déjà terminée depuis… ».
- Pas de rendement par pied pour le moment.
- Un seul essai payant, sur la fiche définitive, puis arrêt (US-394, CA15 à 19). Seuils de GO, à ne plus changer : 90 % sur la saison à
  chaque passage, 85 % sur des phrases nouvelles.
- Même Gaston sur Telegram et PWA : exigences à mettre dans 395 et 401 (audit, § 7).
- Chaque US demande son GO ; aucun code sans GO. Son verdict prime ; reformulé = 🟠.
- Chaque essai payant redemande un accord écrit.

## À décider (porteur)
1. Accord écrit : 275 appels ≈ 1,76 $, puis environ 50 ≈ 0,32 $ (prix fort). AVANT l'essai : seuils avec ou sans les 8 étapes à
   trancher ? Conseil : avec (la référence les comptait), les deux chiffres affichés.
2. Attendus ambigus (US-392, CA3 et CA4) : 56, 59, 65, 88, 97, 113, 114, 127. Reportés par le porteur.
3. Sort des US-345, 382, 383 (recouvertes par 394) ; nom de l'épic 24.
4. Verdicts : 127 en ❌ (déjà compté), 91 en 🟠 (encore ✅). Jira ; INC-028 et 030 à mettre à jour.
5. Session Telegram de test : fermée ?

## Non prouvé
Stabilité de Large 4 ; réponse à ses questions ; phrases dites trop tard ; parcours complet (carte, « oui », écriture) ; modèle de la
production.

## Pièges
- Ne jamais lire ni afficher les reformulations ; ne pas retoucher les attendus au vu d'un résultat.

## Prochaine étape
Accord obtenu : `essai_lecture.py --modeles mistral/mistral-large-4-0 --passages 2 --reflexion low --accord 275`, puis les 40
phrases nouvelles (`--reformulations`, `--passages 1`, volume selon leur nombre), que le porteur fait écrire. Puis ARRÊT (CA19).

## À lire pour reprendre
`backlog/US-394_contrat-operations-typees.md` ; `app/services/operations/contrat.py` ; audit § 7.
