# epic-24

maj : 02/01/2027 · branche : epic-24-un-seul-lecteur (fusionnée) · US : 394 à 396 livrées, 397 à suivre

## Objectif
Un seul lecteur : un modèle remplit une fiche typée, le code contrôle et écrit après accord, même
Gaston sur Telegram et PWA. Fini quand la recette de la saison passe (voir `rejeu-saison-gaston`).

## État
- US-394, 395, 396 (v3.167.0) : fusionnées dans `dev` (PR #211) et déployées le 01/01 (confirmé par le porteur).
  Essai du porteur sur Telegram en local (02/01, 5 essais relevés en base, vocal compris après le correctif de
  `transcrire`, commité dans 4e98209) : concluant. Bot de dev distant : non vérifié. PWA : rien de branché, rien testé.
- US-392 : CA3, CA4, CA8 restent (porteur) ; PIA-384 encore « À faire ». US-394 à 396 : PIA-386 à 388.
  PIA-387 : sa description doit dire 30 min au lieu de 60 s (non vérifié).
- Suite complète (01/01) : 27 échecs, non dus à ces US.
- US-397 à 401 et 403 rédigées (31 points), non commitées, hors Jira, à relire par le porteur.
- Non commité aussi : carnet, contextes, plan, audit, US-391, `EMAIL_FROM_NOM` entre guillemets dans `.env.example`
  (le runbook prod a encore la forme sans guillemets, ligne 553 ; correction proposée).

## Décisions
Du porteur :
- 02/01 — US-395 : tous les choix du PO validés (ajout à la demande en attente, un seul retour au modèle — vu par
  2 appels sur 3 messages, contenu non lu —, pas de repli, recette sans seuil, nom « Un seul lecteur »).
- 02/01 — US-396 validée (CA17 rendu) : « Confirmer » masqué si rien n'est écrivable ; parcelle devinée sans
  ambiguïté, proposée s'il y en a plusieurs ; boutons des messages spontanés à l'ancien lecteur.
- 02/01 — Recette du 01/01 jouée à l'aveugle, sans protocole : ses écarts sont abandonnés, rien à retrouver.
- Aucun contrôle greffé, aucune réécriture de ce que le modèle a compris, aucune condition sur les mots.
- Large 4, réflexion basse ; il s'appuie sur les messages récents et peut poser une question.
- Récolte au-delà du stock ou stock inconnu : noter et signaler. Poids et nombre dits (végétatives) : le nombre seul.
- Don : même stock qu'une vente, trace « Don », sans symbole d'argent.
- Chaque US demande son GO ; chaque essai payant, un accord écrit.
- Un « oui » note les gestes prêts, les autres attendent ; demande périmée après 60 s.
- 31/12 — aucun retour à l'ancien lecteur.
- 31/12 — quatre réglages de modèle ; analyse approfondie sur Large 4 (jamais essayée en réel, 6 000 jetons par tour).
- 01/01 — `GROQ_…` → `IA_…` ; `IA_REFLEXION_LECTURE` low, `IA_REFLEXION_ANALYSE` medium (non essayé).

## À décider (porteur)
Avant 400 : attendus 56, 59, 65, 88, 97, 113, 114, 127 (65 et 113 utiles avant 398). Avant 399 : récoltes non
rattachées au bilan. Avant 401 : copie des cartes PWA vers Telegram. Choix du PO à relire : 398 CA6, CA9, CA10.

## Pièges
- **Avant la prod** : son `.env` doit passer aux noms `IA_…` (sans `IA_GROQ_API_KEY`, pas de démarrage), avoir
  `IA_MODEL` (sinon gpt-oss chez Groq) et la clé Mistral (vocaux sur Voxtral).
- Les services d'écriture relisent la phrase par mots-clés : ne pas la leur passer.
- `llm.passerelle` permis au seul `moteur.py`.

## Prochaine étape
Sur GO du porteur : commiter les documents en attente et ouvrir une branche depuis `origin/dev` pour l'US-397
(proposé, pas encore accepté). L'US-397 commence par CA1 : rejouer les cas sans appel payant et ne développer que
ce qui est encore faux. Ensuite 398, 399, 400 (arrêt : le porteur juge Telegram), 401, 391, 403 ;
ordre dans `docs/PLAN_D_ORGANISATION.md` (validé le 01/01).

## À lire pour reprendre
- `backlog/US-397_quantite-inconnue-noter-signaler.md`
- `docs/domaines/README.md` (choisir la fiche selon les fichiers touchés)
- `app/services/operations/moteur.py`, au besoin
