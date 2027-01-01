# epic-24

maj : 01/01/2027 · branche : epic-23-gaston-autonome · US : 394 (78ce925), 395 et 396 commitées le 01/01

## Objectif
Un seul lecteur : un modèle remplit une fiche typée, le code contrôle et écrit après accord, même
Gaston sur Telegram et PWA. Fini quand la recette de la saison passe (voir `rejeu-saison-gaston`).

## État
- Commité, non poussé : US-392 sauf CA3, CA4, CA8 ; US-394 (v3.166.0, PIA-386).
- **US-395, commitée** (« sans notes ») : `operations/moteur.py`, `message_modele.py`. PIA-387 en revue ; sa
  description doit encore dire 30 min au lieu de 60 s (non vérifié).
- **US-396, commitée, v3.167.0** : `app/bot/lecteur.py`, seul chemin des messages libres. QA GO avec réserves (avant
  le retrait du réglage),
  PIA-388 en revue. ÉPIC 24 dans Jira, 392, 394, 395, 396 rattachées (vu le 01/01) ; 392 (PIA-384) encore « À faire ». Ses fichiers dépendent de l'US-395.
- Suite complète (01/01) : 27 échecs, aucun dû à ces changements (comparé au commit précédent).
- Recette du 01/01 jouée à l'aveugle, sans protocole (porteur) : écarts abandonnés, rien à retrouver. US-396 : CA17 rendu, choix validés ; vocal corrigé (`passerelle.transcrire`), commité. PWA compagnon : rien testé, modifications encore à faire.

## Décisions
Du porteur :
- 02/01 — 395 CA2 (un seul retour au modèle) validé sur le nombre d'appels : 2 appels pour 3 messages de la recette (contenu du 2e non lu).
- 02/01 — US-396 validée (CA17) après 5 essais Telegram : « Confirmer » masqué si rien n'est écrivable ; parcelle devinée sans ambiguïté, proposée s'il y en a plusieurs ; boutons des messages spontanés à l'ancien lecteur.
- Aucun contrôle greffé, aucune réécriture de ce que le modèle a compris, aucune condition sur les mots.
- Large 4, réflexion basse ; il s'appuie sur les messages récents et peut poser une question.
- Récolte au-delà du stock ou stock inconnu : noter et signaler. Poids et nombre dits (végétatives) : le nombre seul.
- Don : même stock qu'une vente, trace « Don », sans symbole d'argent (pas vu à l'écran).
- Chaque US demande son GO. Chaque essai payant : accord écrit.
- Un « oui » note les gestes prêts, les autres attendent ; demande périmée après 60 s.
- 31/12 — aucun retour à l'ancien lecteur : réglage retiré, ancien chemin des messages libres supprimé.
- 31/12 — quatre réglages de modèle (courant, fort, transcription, voix) ; analyse approfondie sur Large 4. Fait ;
  jamais essayé sur le vrai modèle pour l'analyse (6 000 jetons par tour).
- 01/01 — variables `GROQ_…` renommées `IA_…` ; réflexion séparée : `IA_REFLEXION_LECTURE` (low) et
  `IA_REFLEXION_ANALYSE` (medium, gardé par le porteur, non essayé).

## À décider (porteur)
Rien d'ouvert côté produit (02/01 : choix du PO de l'US-395 validés, dont le nom « Un seul lecteur »).

## Pièges
- **Avant la prod** : son `.env` doit avoir `IA_MODEL` (sinon gpt-oss chez Groq) et la clé Mistral (vocaux sur
  Voxtral par défaut). `.env.dev` et `.env.test` mis à jour le 31/12.
- Les services d'écriture relisent la phrase par mots-clés : ne pas la leur passer.
- `llm.passerelle` permis au seul `moteur.py`.
- Réingérer l'aide après la livraison (les fiches ont changé).

## Prochaine étape
Recette close (porteur). Préparer la fusion dans `dev`, puis rédiger US-397. Ordre : `docs/PLAN_D_ORGANISATION.md` (validé le 01/01).
Serveur de dev : `.env` à renommer en `IA_…` AVANT la fusion (sinon KeyError au démarrage) ; récupérer 2d8c72d.

## À lire pour reprendre
- `backlog/US-396_telegram-texte-voix-un-lecteur.md`
- `app/bot/lecteur.py`, `app/services/operations/moteur.py`
- `docs/domaines/commandes-bot.md`, section « Le lecteur unique de Telegram »
