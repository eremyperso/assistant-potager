# compagnon-gestes-et-corrections

maj : 27/12/2026 · branche : aucune dédiée · US : US-345 (à avancer ou non)

## Objectif
Noter, corriger et annuler un geste sans erreur ni doublon, à la voix comme à l'écrit.

## État
- Fait (commité) : `/corriger` trouve une fin de culture ; une correction refusée quitte le mode ; récolte acceptée
  après une fin de culture (v3.152.1) ; culture cherchée sans accents ni pluriel.
- Non vérifié : `/corriger` + « fin de culture aubergine » sur Telegram ; culture jamais récoltée ; corpus réingéré
  (`recoltes-et-pertes.md`) et CA13 reporté dans Jira PIA-304.

## Décisions (porteur)
- 16/12 — envoyer aux questions tout ce que le parseur ne lit pas : non retenu.
- 17/12 — correction et annulation attendent US-345 ; ni regex ni correctif intermédiaire (deux rustines retirées).
- 17/12 — « terminé la culture … » répondu « déjà noté » sans outil ni carte : abandonné.

## À décider (porteur)
- 27/12 — Récolte sur une culture seulement semée (événement 590, potager 15 : 800 g de tomates, semis du 26/11) :
  refuser ou avertir ? Reproduit : `valider_evenement` ne contrôle que `culture_deja_plantee` (un semis suffit), et une
  récolte pesée ou reproductrice échappe au stock. Sans parcelle ni série, le geste sort au Journal (`/historique`)
  mais dans aucun carnet de culture (`series_et_bilans` vide).
- Qui lit la phrase en premier ? `actif` (règles et parseur d'abord : gestes fiables, moins chers), `prioritaire`
  (actuel en dev : agent d'abord), ou `prioritaire` + filet parseur → carte (à développer). Repli sans code :
  `AGENT_MODE=actif` + redémarrage.
- Bouton « Annuler » sur le Journal et sous un geste confirmé ?
- Écarts Telegram / PWA (`ECARTS_GESTES_TELEGRAM_PWA.md`) : 14 écarts, lots A à D, cadrage attendu.

## Pièges
- « annule la dernière fin de culture » peut proposer de supprimer la dernière récolte : lire la carte.
- « annule la fin de culture du poivron » peut répondre « je propose » sans carte.
- `annuler_action` n'est offert au modèle que si la phrase contient annul / supprim / effac / retir / enlev.
- `choix_nommes` (`app/services/agent/contexte_court.py`) lit la parcelle « Est » dans « c'est » : à corriger.
- En `prioritaire`, « j'ai perdu 1 patisson » a été pris pour une question (le parseur seul le lit).
- L'agent SQL ne lit que les 12 derniers mois (US-042 CA3).

## Restes
- Porteur : 20 à 30 façons de corriger ou d'annuler, sans les montrer à Claude (jeu de juge).
- `levee`, `deplacement`, `vendu`, `perte_godet` absents de la consigne de recherche (non essayés).
- Une perte datée après une fin de culture reste refusée ; étage savoir : fiche hors sujet sur « qui es-tu ? ».

## Prochaine étape
Décision du porteur sur US-345.

## À lire pour reprendre
- `app/bot/correction.py` · `docs/domaines/commandes-bot.md`
- Détail d'origine : [archive](../CARNET_HISTORIQUE.md#migration-contextes-2412), « Cadrage du 17/12 » et suivants
