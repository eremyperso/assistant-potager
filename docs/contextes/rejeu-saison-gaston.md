# rejeu-saison-gaston

maj : 31/12/2026 · branche : epic-23-gaston-autonome · US : 392, 394 (CA8-14 et 20 développés), 395 et 396 (rédigées) ; 393 absorbée par 394 · INC-028 à 031

## Objectif
La saison 2026 (135 phrases) échoue sur Telegram : obtenir ce que demande la fiche de recette, avec « une logique humaine ».
Dossier : `docs/TESTS SAISON 2026/` (3e passage à la main : 64 ✅ · 21 🟠 · 50 ❌ ; audit : `AUDIT_ET_PLAN_UN_SEUL_LECTEUR.md`).

## État (rien de branché sur Telegram ni la PWA)
- Commité (a261855, non poussé) : US-392 sauf CA3, CA4, CA8 ; US-394 CA1-CA7 (`app/services/operations/contrat.py`).
- **Commité le 31/12, non poussé, v3.166.0** : US-394 CA15-CA18, puis CA8-CA14 et CA20 (`etat.py`, `verification.py`, `proposition.py`,
  `migration_v85`, don hors ventes). QA : GO avec réserves. Migration jouée sur `potager_test` seulement.
- `rejouer_saison.py --simule` : 100 % (fiches tirées des attendus) ; `--ancien` : 73 %. Étape 75 nommée (stock).
- Essai de lecture : saison 94 puis 97 %, phrases nouvelles 92 % (Large 4, réflexion basse).
- GO (CA19) transmis au lancement du développement du 31/12 ; case non cochée.
- Jira : US-394 = PIA-386, mise à jour et passée en « Revue en cours » le 31/12 ; non rattachée à un épic (l'épic 24
  n'existe pas dans Jira).
- Suite complète : 24 échecs, aucun dû à l'US (21 déjà sur HEAD, 2 passent seuls, 1 lit `rapports_evaluation/`).

## Réserves de la QA (à confirmer par le porteur)
- Déplacer TOUS les godets en disant le nombre : le nombre n'est pas gardé (règle US-241), la proposition l'affiche.
- Unité remise à la graphie du carnet (« sachet » devient « sachets ») ; nom connu écrit comme au carnet.
- Plants achetés d'une variété qui a des godets : le stock les retire du lot (signalé sur la proposition).
- Étape 75 : la récolte de salade sans variété (65) n'est pas imputée aux variétés ; la fin s'écrit au lieu de « déjà terminée ».
- Ancien chemin : « donné » est encore un mot de la vente (`utils/actions.py`) ; un don dit aujourd'hui se note « Vente ».

## US-395 et 396 (rédigées le 31/12, non commitées, Jira non créé)
Choix du PO à valider : ajout d'un geste à la demande en attente (395 CA8) ; « oui » partiel (CA10) ; péremption 30 min (CA11) ;
un retour au modèle (CA2) ; pas de repli (CA17) ; réglage inactif par défaut (396 CA5) ; recette sans seuil (CA20).

## Décisions du porteur
- Aucun contrôle greffé, aucune réécriture de ce que le modèle a compris, aucune condition sur les mots.
- Récolte au-delà du stock ou stock inconnu : noter et signaler.
- Large 4, réflexion basse ; il s'appuie sur les messages récents et peut poser une question.
- Poids et nombre dits ensemble (végétatives) : le nombre seul est noté.
- Don : même stock qu'une vente, trace « Don » dans l'historique, sans symbole d'argent (affiché, pas vu à l'écran).
- Même Gaston sur Telegram et PWA : exigences à mettre dans les US 395 et 401 (audit, § 7).
- Chaque US demande son GO ; son verdict prime ; reformulé = 🟠. Chaque essai payant : accord écrit.

## À décider (porteur)
Attendus ambigus (56, 59, 65, 88, 97, 113, 114, 127) ; sort des US-345, 382, 383 ; nom de l'épic 24 ; verdicts 127 (❌)
et 91 (🟠) ; INC-028 et 030 ; session Telegram de test à fermer.

## Pièges
- Ne jamais lire ni afficher les phrases nouvelles (`reformulations_gaston/`, hors dépôt, ni les réponses des rapports
  « reformulations »). Ne pas retoucher les attendus au vu d'un résultat.
- Les services d'écriture relisent la phrase par mots-clés : ne jamais la leur passer (`texte=None`, trace posée après).

## Prochaine étape
Jouer `migration_v85.sql` sur la base de dev avant de relancer bot ou API ; faire
valider les US-395 et 396, créer leurs tickets, puis développer la 395 après GO.

## À lire pour reprendre
`backlog/US-394_contrat-operations-typees.md` ; `app/services/operations/proposition.py` ; audit § 7.
