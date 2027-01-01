# video-test

maj : 25/12/2026 · branche : epic-22-bilan-de-saison · US : aucune

## Objectif
Séquence muette de 29,8 s montrant l'application sur deux iPhone en 3D, au niveau de réalisme de la vidéo du dossier
`videos/Mouvement iphone/exemple/`. Fini quand le porteur valide le MP4.

## État
- Fait : version 3 rendue le 25/12, `film/renders/mouvement-iphone.mp4` (1080p, 60 i/s, sans son). Contrôle HyperFrames sans
  erreur ; aucune image noire ou figée, aucun à-coup mesuré hors des quatre coupes (8,8 ; 13,8 ; 18,8 ; 24,3 s).
- Avis du porteur (25/12) : « pas mal le rendu », mais fond blanc trop neutre ; voix et son plus tard.
- En cours : trois fonds essayés sur images fixes (`essais-fonds/`), film inchangé tant que le choix n'est pas fait.
- Rien de commité. Captures et rendus sont ignorés par git ; ils se refont avec `outils/`.

## Décisions
- 24/12 (porteur) : ni son ni musique ; plan, cultures qui défilent, saison, comparaison sur 4 saisons.
- 25/12 (porteur) : version 2 refusée sur les mouvements et la finition. Attendu : tranche et épaisseur visibles, métal
  réaliste, reflet d'écran très doux et mobile, téléphones montrés en entier, amplitude de la référence.
- 25/12 (porteur) : introduction d'accroche (produit, semer / planter / récolter, compagnon) ; fin avec Telegram et
  « Connecteur MCP 100 % compatible », logos OpenAI, Anthropic, Mistral ; Gemini et DeepSeek retirés.
- 25/12 (Claude) : iPhone modélisé à la main (`assets/lib/iphone.js`), le modèle du registre ayant des flancs arrondis et mats.
- 24/12 (Claude) : captures de la vraie application, base jetable, potager fictif « Les Tilleuls ».

## À décider (porteur)
- Le fond : 1 feuillage clair (conseillé), 2 feuillage profond, 3 une couleur par plan.
- « 100 % compatible » : la recette sur Claude, ChatGPT et Le Chat (US-296) n'est pas cochée comme faite.

## Pièges
- `semer_potager_demo.py` refuse toute base autre que SQLite ; importer le référentiel APRÈS, sinon calendriers vides.
- Temps liés : `SAISONS` (`telephones.html`) et `ARRIVEES` (`texte-comparer.html`, moins le début du plan, 18,8 s).
- Courbe animée par `strokeDashoffset` : décalée de l'aire. Remplacée par un volet commun, ne pas y revenir.
- Défaut de l'application trouvé en passant : le plan additionne les rangs d'une variété remise dans la même parcelle d'une
  année sur l'autre (`repartition_rangs.py`, `_rangs_declares_a_installation` ignore les fins de culture). Contourné par une
  rotation des parcelles ; session séparée proposée, lancement non connu.
- Ombre entre téléphones : le mode VSM la fait disparaître, la grille d'origine ondule ; garder la pénombre en spirale.
- L'application coupe « connaît votre potager et la météo » dans l'en-tête de Gaston à 402 px de large ; resserré dans la
  capture seulement, défaut non corrigé dans l'application.

## Prochaine étape
Fond choisi : reprendre `essais-fonds/fond-essai.html` dans `film/compositions/`, retirer `#fond` d'`index.html`, foncer les textes
(1 et 3), écarter les feuilles des textes (1), logo et icône MCP clairs et ombre au sol à refaire (2) ; rendre tout le film.

## À lire pour reprendre
- `videos/Mouvement iphone/LISEZ-MOI.md` (modifier, rendre, refaire les captures)
- Bloc RÉGLAGES en tête de `film/compositions/telephones.html` (mouvements, lumière, défilement)
